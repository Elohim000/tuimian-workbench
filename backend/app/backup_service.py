import json
import os
import shutil
import sqlite3
import stat
import tempfile
import uuid
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath

from .config import BACKUP_DIR, DATA_DIR, DATABASE_PATH, UPLOAD_DIR

BACKUP_FORMAT_VERSION = 1
MAX_BACKUP_BYTES = 1024 * 1024 * 1024
MAX_BACKUP_FILES = 5000
REQUIRED_TABLES = {"notices", "applications", "profile", "materials", "material_files"}


def directory_size(path: Path) -> int:
    if not path.exists():
        return 0
    if path.is_file():
        return path.stat().st_size
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())


def storage_info() -> dict:
    return {
        "data_path": str(DATA_DIR.resolve()),
        "database_bytes": directory_size(DATABASE_PATH),
        "uploads_bytes": directory_size(UPLOAD_DIR),
        "backups_bytes": directory_size(BACKUP_DIR),
    }


def safe_backup_path(name: str) -> Path:
    if not name or Path(name).name != name or not name.lower().endswith(".zip"):
        raise ValueError("备份文件名不安全")
    base = BACKUP_DIR.resolve()
    candidate = (BACKUP_DIR / name).resolve()
    if candidate.parent != base:
        raise ValueError("备份文件路径不安全")
    return candidate


def unique_backup_path(prefix: str = "推免申请工作台-备份") -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
    candidate = BACKUP_DIR / f"{prefix}-{stamp}.zip"
    index = 2
    while candidate.exists():
        candidate = BACKUP_DIR / f"{prefix}-{stamp}-({index}).zip"
        index += 1
    return candidate


def create_backup(prefix: str = "推免申请工作台-备份") -> dict:
    target = unique_backup_path(prefix)
    temporary = target.with_suffix(f".tmp-{uuid.uuid4().hex}.zip")
    with tempfile.TemporaryDirectory(dir=DATA_DIR) as work:
        work_dir = Path(work)
        database_copy = work_dir / "baoyan.db"
        source = sqlite3.connect(DATABASE_PATH)
        destination = sqlite3.connect(database_copy)
        try:
            source.backup(destination)
        finally:
            destination.close()
            source.close()

        upload_files = [item for item in UPLOAD_DIR.rglob("*") if item.is_file()] if UPLOAD_DIR.exists() else []
        manifest = {
            "product": "推免申请工作台",
            "format_version": BACKUP_FORMAT_VERSION,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "app_version": "1.1.0",
            "database": "baoyan.db",
            "upload_file_count": len(upload_files),
            "upload_bytes": sum(item.stat().st_size for item in upload_files),
        }
        try:
            with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.write(database_copy, "baoyan.db")
                archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
                for item in upload_files:
                    archive.write(item, (Path("uploads") / item.relative_to(UPLOAD_DIR)).as_posix())
            temporary.replace(target)
        except Exception:
            temporary.unlink(missing_ok=True)
            raise
    return backup_metadata(target)


def backup_metadata(path: Path) -> dict:
    return {
        "name": path.name,
        "size_bytes": path.stat().st_size,
        "created_at": datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds"),
    }


def list_backups() -> list[dict]:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    return [backup_metadata(path) for path in sorted(BACKUP_DIR.glob("*.zip"), key=lambda item: item.stat().st_mtime, reverse=True)]


def validate_archive(archive_path: Path, extract_dir: Path) -> dict:
    total_size = 0
    with zipfile.ZipFile(archive_path) as archive:
        infos = archive.infolist()
        if len(infos) > MAX_BACKUP_FILES:
            raise ValueError("备份内文件数量过多")
        names = {info.filename for info in infos}
        if not {"manifest.json", "baoyan.db"}.issubset(names):
            raise ValueError("不是有效的推免申请工作台备份")
        for info in infos:
            path = PurePosixPath(info.filename)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError("备份包含不安全路径")
            if stat.S_ISLNK(info.external_attr >> 16):
                raise ValueError("备份不能包含符号链接")
            total_size += info.file_size
            if total_size > MAX_BACKUP_BYTES:
                raise ValueError("备份解压后不能超过 1 GB")
        archive.extractall(extract_dir)

    try:
        manifest = json.loads((extract_dir / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("备份清单损坏") from exc
    if manifest.get("product") != "推免申请工作台" or manifest.get("format_version") != BACKUP_FORMAT_VERSION:
        raise ValueError("备份版本或产品标识不兼容")

    try:
        conn = sqlite3.connect(extract_dir / "baoyan.db")
        tables = {row[0] for row in conn.execute("select name from sqlite_master where type='table'").fetchall()}
        integrity = conn.execute("pragma integrity_check").fetchone()[0]
    except sqlite3.DatabaseError as exc:
        raise ValueError("备份数据库损坏") from exc
    finally:
        if "conn" in locals():
            conn.close()
    if not REQUIRED_TABLES.issubset(tables) or integrity != "ok":
        raise ValueError("备份数据库结构不完整")
    return manifest


def restore_backup(archive_path: Path) -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DATA_DIR) as work:
        extract_dir = Path(work) / "restore"
        extract_dir.mkdir()
        manifest = validate_archive(archive_path, extract_dir)
        safety_backup = create_backup("恢复前自动备份")

        token = uuid.uuid4().hex
        staged_db = DATA_DIR / f".restore-db-{token}"
        staged_uploads = DATA_DIR / f".restore-uploads-{token}"
        old_db = DATA_DIR / f".previous-db-{token}"
        old_uploads = DATA_DIR / f".previous-uploads-{token}"
        shutil.copy2(extract_dir / "baoyan.db", staged_db)
        source_uploads = extract_dir / "uploads"
        if source_uploads.exists():
            shutil.copytree(source_uploads, staged_uploads)
        else:
            staged_uploads.mkdir()

        moved_db = False
        moved_uploads = False
        try:
            if DATABASE_PATH.exists():
                os.replace(DATABASE_PATH, old_db)
                moved_db = True
            if UPLOAD_DIR.exists():
                os.replace(UPLOAD_DIR, old_uploads)
                moved_uploads = True
            os.replace(staged_db, DATABASE_PATH)
            os.replace(staged_uploads, UPLOAD_DIR)
        except Exception:
            DATABASE_PATH.unlink(missing_ok=True)
            if UPLOAD_DIR.exists():
                shutil.rmtree(UPLOAD_DIR, ignore_errors=True)
            if moved_db and old_db.exists():
                os.replace(old_db, DATABASE_PATH)
            if moved_uploads and old_uploads.exists():
                os.replace(old_uploads, UPLOAD_DIR)
            raise
        finally:
            staged_db.unlink(missing_ok=True)
            if staged_uploads.exists():
                shutil.rmtree(staged_uploads, ignore_errors=True)

        old_db.unlink(missing_ok=True)
        if old_uploads.exists():
            shutil.rmtree(old_uploads)
        return {"status": "restored", "manifest": manifest, "safety_backup": safety_backup}
