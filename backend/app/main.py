import hashlib
import math
import os
import re
import sqlite3
import subprocess
import uuid
from contextlib import asynccontextmanager
from datetime import date, timedelta
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import (
    ALLOWED_UPLOAD_EXTENSIONS,
    APPLICATION_STATUSES,
    BACKUP_DIR,
    DATA_DIR,
    DATABASE_PATH,
    FRONTEND_DIST,
    MATERIAL_STATUSES,
    MAX_UPLOAD_BYTES,
    UPLOAD_DIR,
)
from .backup_service import (
    create_backup,
    list_backups,
    restore_backup,
    safe_backup_path,
    storage_info,
)
from .db import connect, init_db, latest_sync, now_text, rows
from .schemas import (
    ApplicationCreate,
    ApplicationUpdate,
    MaterialCreate,
    MaterialUpdate,
    ProfileUpdate,
    ensure_application_status,
    ensure_material_status,
)
from .sync_service import sync_all_sources


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="推免申请工作台 API", version="1.3.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def validate_date_text(value: str | None) -> str | None:
    if value in {None, ""}:
        return None
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError as exc:
        raise HTTPException(422, "日期必须使用 YYYY-MM-DD 格式") from exc


def safe_upload_path(stored_name: str) -> Path:
    base = UPLOAD_DIR.resolve()
    candidate = (UPLOAD_DIR / stored_name).resolve()
    if candidate.parent != base:
        raise HTTPException(400, "文件路径不安全")
    return candidate


WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{index}" for index in range(1, 10)),
    *(f"LPT{index}" for index in range(1, 10)),
}


def readable_stored_name(original_name: str) -> str:
    extension = Path(original_name).suffix.lower()
    stem = Path(original_name).stem
    stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", stem).strip(" .") or "文件"
    if stem.upper() in WINDOWS_RESERVED_NAMES:
        stem = f"_{stem}"
    stem = stem[: max(1, 120 - len(extension))].rstrip(" .") or "文件"

    with connect() as conn:
        used_names = {row["stored_name"] for row in conn.execute("select stored_name from material_files")}

    candidate = f"{stem}{extension}"
    index = 2
    while candidate in used_names or safe_upload_path(candidate).exists():
        suffix = f" ({index})"
        available = max(1, 120 - len(extension) - len(suffix))
        candidate = f"{stem[:available].rstrip(' .')}{suffix}{extension}"
        index += 1
    return candidate


def material_file_or_404(file_id: int) -> tuple[dict, Path]:
    with connect() as conn:
        row = conn.execute("select * from material_files where id = ?", (file_id,)).fetchone()
    if not row:
        raise HTTPException(404, "文件版本不存在")
    item = dict(row)
    path = safe_upload_path(item["stored_name"])
    if not path.is_file():
        raise HTTPException(404, "文件可能已被移动或删除")
    return item, path


def ensure_local_request(request: Request) -> None:
    host = request.client.host if request.client else ""
    if host not in {"127.0.0.1", "::1", "localhost", "testclient"}:
        raise HTTPException(403, "打开和定位文件仅支持本机访问")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/notices")
def list_notices(
    q: str = "",
    discipline: str = "全部",
    deadline_status: str = "报名中",
    favorite_only: bool = False,
    sort: str = Query("deadline_asc", pattern="^(deadline_asc|deadline_desc|synced_desc)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=10, le=100),
):
    today = date.today().isoformat()
    clauses: list[str] = []
    params: list = []
    if q.strip():
        clauses.append("(n.school like ? or n.title like ?)")
        keyword = f"%{q.strip()}%"
        params.extend([keyword, keyword])
    if discipline != "全部":
        clauses.append("n.discipline = ?")
        params.append(discipline)
    if deadline_status == "报名中":
        clauses.append("n.deadline is not null and n.deadline >= ? and n.is_expired = 0")
        params.append(today)
    elif deadline_status == "待确认":
        clauses.append("n.deadline is null")
    elif deadline_status == "已截止":
        clauses.append("(n.deadline < ? or n.is_expired = 1)")
        params.append(today)
    if favorite_only:
        clauses.append("f.notice_id is not null")
    where = f"where {' and '.join(clauses)}" if clauses else ""
    joins = "left join notice_favorites f on f.notice_id = n.id left join applications a on a.notice_id = n.id"
    order_by = {
        "deadline_asc": "case when n.deadline is null then 1 else 0 end, n.deadline asc, n.id desc",
        "deadline_desc": "case when n.deadline is null then 1 else 0 end, n.deadline desc, n.id desc",
        "synced_desc": "n.synced_at desc, n.id desc",
    }[sort]
    offset = (page - 1) * page_size
    sql = f"""
        select n.*, case when f.notice_id is null then 0 else 1 end as is_favorite,
               case when a.id is null then 0 else 1 end as is_applied
        from notices n {joins} {where}
        order by {order_by}
        limit ? offset ?
    """
    with connect() as conn:
        total = conn.execute(f"select count(*) from notices n left join notice_favorites f on f.notice_id = n.id {where}", params).fetchone()[0]
        data = rows(conn.execute(sql, [*params, page_size, offset]).fetchall())
    return {
        "items": data,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


@app.post("/api/notices/{notice_id}/favorite", status_code=201)
def favorite_notice(notice_id: int):
    with connect() as conn:
        if not conn.execute("select id from notices where id = ?", (notice_id,)).fetchone():
            raise HTTPException(404, "通知不存在")
        conn.execute(
            "insert or ignore into notice_favorites(notice_id, created_at) values (?, ?)",
            (notice_id, now_text()),
        )
    return {"notice_id": notice_id, "is_favorite": True}


@app.delete("/api/notices/{notice_id}/favorite", status_code=204)
def unfavorite_notice(notice_id: int):
    with connect() as conn:
        conn.execute("delete from notice_favorites where notice_id = ?", (notice_id,))


@app.post("/api/notices/sync")
async def sync_notices():
    try:
        return await sync_all_sources()
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc


@app.get("/api/sync/status")
def sync_status():
    return latest_sync() or {"status": "never", "message": "尚未同步"}


@app.get("/api/applications")
def list_applications(status: str = "全部"):
    with connect() as conn:
        if status == "全部":
            data = rows(conn.execute("select * from applications order by deadline is null, deadline asc, updated_at desc").fetchall())
        else:
            data = rows(conn.execute("select * from applications where status = ? order by deadline is null, deadline asc", (status,)).fetchall())
    return {"items": data, "statuses": APPLICATION_STATUSES}


@app.post("/api/applications", status_code=201)
def create_application(payload: ApplicationCreate):
    try:
        ensure_application_status(payload.status)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    deadline = validate_date_text(payload.deadline)
    with connect() as conn:
        try:
            cursor = conn.execute(
                """insert into applications
                (notice_id, school, title, deadline, status, note, source_url, deadline_overridden, created_at, updated_at)
                values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    payload.notice_id,
                    payload.school.strip(),
                    payload.title.strip(),
                    deadline,
                    payload.status,
                    payload.note.strip(),
                    payload.source_url,
                    int(payload.notice_id is None),
                    now_text(),
                    now_text(),
                ),
            )
        except Exception as exc:
            if "UNIQUE constraint failed" in str(exc):
                raise HTTPException(409, "该通知已在我的申请中") from exc
            raise
        row = conn.execute("select * from applications where id = ?", (cursor.lastrowid,)).fetchone()
        return dict(row)


@app.patch("/api/applications/{application_id}")
def update_application(application_id: int, payload: ApplicationUpdate):
    values = payload.model_dump(exclude_unset=True)
    if "status" in values:
        try:
            ensure_application_status(values["status"])
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
    if "deadline" in values:
        values["deadline"] = validate_date_text(values["deadline"])
        values["deadline_overridden"] = 1
    allowed = {"school", "title", "deadline", "status", "note", "source_url", "deadline_overridden"}
    values = {key: value.strip() if isinstance(value, str) else value for key, value in values.items() if key in allowed}
    values["updated_at"] = now_text()
    assignments = ", ".join(f"{key} = ?" for key in values)
    with connect() as conn:
        current = conn.execute("select id from applications where id = ?", (application_id,)).fetchone()
        if not current:
            raise HTTPException(404, "申请记录不存在")
        conn.execute(f"update applications set {assignments} where id = ?", (*values.values(), application_id))
        return dict(conn.execute("select * from applications where id = ?", (application_id,)).fetchone())


@app.delete("/api/applications/{application_id}", status_code=204)
def delete_application(application_id: int):
    with connect() as conn:
        cursor = conn.execute("delete from applications where id = ?", (application_id,))
        if cursor.rowcount == 0:
            raise HTTPException(404, "申请记录不存在")


@app.get("/api/profile")
def get_profile():
    with connect() as conn:
        return dict(conn.execute("select * from profile where id = 1").fetchone())


@app.put("/api/profile")
def save_profile(payload: ProfileUpdate):
    values = {key: value.strip() for key, value in payload.model_dump().items()}
    values["updated_at"] = now_text()
    assignments = ", ".join(f"{key} = ?" for key in values)
    with connect() as conn:
        conn.execute(f"update profile set {assignments} where id = 1", tuple(values.values()))
        return dict(conn.execute("select * from profile where id = 1").fetchone())


@app.get("/api/materials")
def list_materials():
    with connect() as conn:
        data = rows(conn.execute("select * from materials order by case status when '需更新' then 0 when '准备中' then 1 when '未准备' then 2 else 3 end, id").fetchall())
        for material in data:
            material["files"] = rows(
                conn.execute(
                    "select * from material_files where material_id = ? order by is_current desc, uploaded_at desc, id desc",
                    (material["id"],),
                ).fetchall()
            )
    return {"items": data, "statuses": MATERIAL_STATUSES}


@app.post("/api/materials", status_code=201)
def create_material(payload: MaterialCreate):
    try:
        ensure_material_status(payload.status)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    with connect() as conn:
        try:
            cursor = conn.execute(
                "insert into materials(name, status, note, updated_at) values (?, ?, ?, ?)",
                (payload.name.strip(), payload.status, payload.note.strip(), now_text()),
            )
        except Exception as exc:
            if "UNIQUE constraint failed" in str(exc):
                raise HTTPException(409, "材料名称已存在") from exc
            raise
        return dict(conn.execute("select * from materials where id = ?", (cursor.lastrowid,)).fetchone())


@app.patch("/api/materials/{material_id}")
def update_material(material_id: int, payload: MaterialUpdate):
    values = payload.model_dump(exclude_unset=True)
    if "status" in values:
        try:
            ensure_material_status(values["status"])
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
    values = {key: value.strip() if isinstance(value, str) else value for key, value in values.items()}
    values["updated_at"] = now_text()
    assignments = ", ".join(f"{key} = ?" for key in values)
    with connect() as conn:
        current = conn.execute("select id from materials where id = ?", (material_id,)).fetchone()
        if not current:
            raise HTTPException(404, "材料不存在")
        conn.execute(f"update materials set {assignments} where id = ?", (*values.values(), material_id))
        return dict(conn.execute("select * from materials where id = ?", (material_id,)).fetchone())


@app.delete("/api/materials/{material_id}", status_code=204)
def delete_material(material_id: int):
    with connect() as conn:
        file_rows = conn.execute("select stored_name from material_files where material_id = ?", (material_id,)).fetchall()
        for file_row in file_rows:
            path = safe_upload_path(file_row["stored_name"])
            if path.exists():
                try:
                    path.unlink()
                except OSError as exc:
                    raise HTTPException(409, f"无法删除本地文件：{path.name}") from exc
        cursor = conn.execute("delete from materials where id = ?", (material_id,))
        if cursor.rowcount == 0:
            raise HTTPException(404, "材料不存在")


@app.post("/api/materials/{material_id}/files", status_code=201)
async def upload_material_file(material_id: int, file: UploadFile = File(...)):
    original_name = Path(file.filename or "").name.strip()
    extension = Path(original_name).suffix.lower()
    if not original_name or extension not in ALLOWED_UPLOAD_EXTENSIONS:
        allowed = "、".join(sorted(ext.lstrip(".").upper() for ext in ALLOWED_UPLOAD_EXTENSIONS))
        raise HTTPException(415, f"不支持该文件类型，可上传：{allowed}")

    with connect() as conn:
        if not conn.execute("select id from materials where id = ?", (material_id,)).fetchone():
            raise HTTPException(404, "材料不存在")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_name = readable_stored_name(original_name)
    target = safe_upload_path(stored_name)
    temporary = target.with_name(f".{target.name}.{uuid.uuid4().hex}.part")
    digest = hashlib.sha256()
    size = 0
    try:
        with temporary.open("wb") as handle:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise HTTPException(413, "单个文件不能超过 20 MB")
                digest.update(chunk)
                handle.write(chunk)
        sha256 = digest.hexdigest()
        with connect() as conn:
            duplicate = conn.execute(
                "select id from material_files where material_id = ? and sha256 = ?",
                (material_id, sha256),
            ).fetchone()
            if duplicate:
                raise HTTPException(409, "相同文件已经上传，无需重复添加")
        temporary.replace(target)
        with connect() as conn:
            conn.execute("update material_files set is_current = 0 where material_id = ?", (material_id,))
            cursor = conn.execute(
                """insert into material_files
                (material_id, original_name, stored_name, extension, mime_type, size_bytes, sha256, is_current, uploaded_at)
                values (?, ?, ?, ?, ?, ?, ?, 1, ?)""",
                (
                    material_id,
                    original_name,
                    stored_name,
                    extension,
                    file.content_type or "application/octet-stream",
                    size,
                    sha256,
                    now_text(),
                ),
            )
            conn.execute("update materials set status = '已完成', updated_at = ? where id = ?", (now_text(), material_id))
            return dict(conn.execute("select * from material_files where id = ?", (cursor.lastrowid,)).fetchone())
    except Exception:
        for path in (temporary, target):
            if path.exists():
                path.unlink(missing_ok=True)
        raise
    finally:
        await file.close()


@app.get("/api/material-files/{file_id}/download")
def download_material_file(file_id: int):
    item, path = material_file_or_404(file_id)
    return FileResponse(path, media_type=item["mime_type"], filename=item["original_name"])


@app.get("/api/material-files/{file_id}/content")
def view_material_file(file_id: int):
    item, path = material_file_or_404(file_id)
    return FileResponse(
        path,
        media_type=item["mime_type"],
        filename=item["original_name"],
        content_disposition_type="inline",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


@app.post("/api/material-files/{file_id}/open")
def open_material_file(file_id: int, request: Request):
    ensure_local_request(request)
    _, path = material_file_or_404(file_id)
    opener = getattr(os, "startfile", None)
    if opener is None:
        raise HTTPException(501, "当前系统不支持直接打开文件")
    try:
        opener(str(path))
    except OSError as exc:
        raise HTTPException(500, "无法使用系统默认程序打开文件") from exc
    return {"status": "opened"}


@app.post("/api/material-files/{file_id}/reveal")
def reveal_material_file(file_id: int, request: Request):
    ensure_local_request(request)
    _, path = material_file_or_404(file_id)
    if os.name != "nt":
        raise HTTPException(501, "文件定位功能当前仅支持 Windows")
    try:
        subprocess.Popen(["explorer.exe", "/select,", str(path)], shell=False)
    except OSError as exc:
        raise HTTPException(500, "无法打开 Windows 资源管理器") from exc
    return {"status": "revealed"}


@app.post("/api/material-files/{file_id}/current")
def set_current_material_file(file_id: int):
    with connect() as conn:
        row = conn.execute("select material_id from material_files where id = ?", (file_id,)).fetchone()
        if not row:
            raise HTTPException(404, "文件版本不存在")
        conn.execute("update material_files set is_current = 0 where material_id = ?", (row["material_id"],))
        conn.execute("update material_files set is_current = 1 where id = ?", (file_id,))
        return dict(conn.execute("select * from material_files where id = ?", (file_id,)).fetchone())


@app.delete("/api/material-files/{file_id}", status_code=204)
def delete_material_file(file_id: int):
    item, path = material_file_or_404(file_id)
    try:
        path.unlink()
    except OSError as exc:
        raise HTTPException(409, "无法删除本地文件，请确认文件未被占用") from exc
    with connect() as conn:
        conn.execute("delete from material_files where id = ?", (file_id,))
        if item["is_current"]:
            replacement = conn.execute(
                "select id from material_files where material_id = ? order by uploaded_at desc, id desc limit 1",
                (item["material_id"],),
            ).fetchone()
            if replacement:
                conn.execute("update material_files set is_current = 1 where id = ?", (replacement["id"],))
            else:
                conn.execute(
                    "update materials set status = '未准备', updated_at = ? where id = ?",
                    (now_text(), item["material_id"]),
                )


@app.get("/api/dashboard")
def dashboard():
    today = date.today()
    today_text = today.isoformat()
    three_days = (today + timedelta(days=3)).isoformat()
    week_later = (today + timedelta(days=7)).isoformat()
    finished = "('通过','未通过','已放弃')"
    with connect() as conn:
        metrics = {
            "notices": conn.execute("select count(*) from notices").fetchone()[0],
            "open_notices": conn.execute("select count(*) from notices where deadline >= ? and is_expired = 0", (today.isoformat(),)).fetchone()[0],
            "applications": conn.execute("select count(*) from applications").fetchone()[0],
            "urgent": conn.execute(f"select count(*) from applications where deadline between ? and ? and status not in {finished}", (today_text, week_later)).fetchone()[0],
            "favorites": conn.execute("select count(*) from notice_favorites").fetchone()[0],
            "materials_done": conn.execute("select count(*) from materials where status = '已完成'").fetchone()[0],
            "materials_total": conn.execute("select count(*) from materials").fetchone()[0],
        }
        urgent = rows(conn.execute(f"select * from applications where deadline between ? and ? and status not in {finished} order by deadline limit 6", (today_text, week_later)).fetchall())
        breakdown = rows(conn.execute("select status as name, count(*) as count from applications group by status order by count desc").fetchall())
        action_queries = {
            "today": (f"select * from applications where deadline = ? and status not in {finished} order by updated_at desc", (today_text,)),
            "three_days": (f"select * from applications where deadline > ? and deadline <= ? and status not in {finished} order by deadline", (today_text, three_days)),
            "seven_days": (f"select * from applications where deadline > ? and deadline <= ? and status not in {finished} order by deadline", (three_days, week_later)),
            "unknown": (f"select * from applications where deadline is null and status not in {finished} order by updated_at desc", ()),
            "overdue": (f"select * from applications where deadline < ? and status not in {finished} order by deadline desc", (today_text,)),
        }
        actions = {key: rows(conn.execute(sql, values).fetchall()) for key, (sql, values) in action_queries.items()}
    return {
        "metrics": metrics,
        "urgent": urgent,
        "breakdown": breakdown,
        "actions": actions,
        "action_count": sum(len(items) for items in actions.values()),
        "sync": latest_sync(),
    }


@app.get("/api/system/storage")
def get_storage():
    return storage_info()


@app.post("/api/system/data-directory/open")
def open_data_directory(request: Request):
    ensure_local_request(request)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    opener = getattr(os, "startfile", None)
    if opener is None:
        raise HTTPException(501, "当前系统不支持打开数据目录")
    opener(str(DATA_DIR))
    return {"status": "opened"}


@app.get("/api/backups")
def get_backups():
    return {"items": list_backups()}


@app.post("/api/backups", status_code=201)
def make_backup():
    try:
        return create_backup()
    except (OSError, sqlite3.Error) as exc:
        raise HTTPException(500, f"创建备份失败：{exc}") from exc


@app.post("/api/backups/restore")
async def restore_uploaded_backup(file: UploadFile = File(...)):
    if Path(file.filename or "").suffix.lower() != ".zip":
        raise HTTPException(415, "请选择 ZIP 备份文件")
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    temporary = BACKUP_DIR / f".upload-{uuid.uuid4().hex}.zip"
    size = 0
    try:
        with temporary.open("wb") as handle:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > 1024 * 1024 * 1024:
                    raise HTTPException(413, "备份文件不能超过 1 GB")
                handle.write(chunk)
        return restore_backup(temporary)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    finally:
        temporary.unlink(missing_ok=True)
        await file.close()


@app.post("/api/backups/{name}/restore")
def restore_existing_backup(name: str):
    try:
        path = safe_backup_path(name)
        if not path.is_file():
            raise HTTPException(404, "备份不存在")
        return restore_backup(path)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.get("/api/backups/{name}/download")
def download_backup(name: str):
    try:
        path = safe_backup_path(name)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if not path.is_file():
        raise HTTPException(404, "备份不存在")
    return FileResponse(path, media_type="application/zip", filename=path.name)


@app.post("/api/backups/{name}/reveal")
def reveal_backup(name: str, request: Request):
    ensure_local_request(request)
    try:
        path = safe_backup_path(name)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if not path.is_file():
        raise HTTPException(404, "备份不存在")
    if os.name != "nt":
        raise HTTPException(501, "文件定位功能当前仅支持 Windows")
    subprocess.Popen(["explorer.exe", "/select,", str(path)], shell=False)
    return {"status": "revealed"}


@app.delete("/api/backups/{name}", status_code=204)
def delete_backup(name: str):
    try:
        path = safe_backup_path(name)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if not path.is_file():
        raise HTTPException(404, "备份不存在")
    try:
        path.unlink()
    except OSError as exc:
        raise HTTPException(409, "备份文件正被占用，无法删除") from exc


if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        candidate = FRONTEND_DIST / path
        if path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
