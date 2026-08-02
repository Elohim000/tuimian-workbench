import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BASE_DIR.parent


def runtime_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return BASE_DIR


def bundled_root() -> Path:
    bundle = getattr(sys, "_MEIPASS", None)
    return Path(bundle) if bundle else PROJECT_DIR


DATA_DIR = Path(os.environ.get("TUIMIAN_DATA_DIR", runtime_root() / "data")).resolve()
DATABASE_PATH = DATA_DIR / "baoyan.db"
UPLOAD_DIR = DATA_DIR / "uploads"
BACKUP_DIR = DATA_DIR / "backups"
FRONTEND_DIST = bundled_root() / ("frontend_dist" if getattr(sys, "frozen", False) else "frontend/dist")

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
ALLOWED_UPLOAD_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv",
    ".txt", ".md", ".png", ".jpg", ".jpeg", ".zip",
}

NOTICE_SOURCE_NAME = "星刻保研网"
NOTICE_SOURCE_ID = "xingke"
NOTICE_SOURCE_URL = "https://xingkebaoyan.com/data.json"
MAX_NOTICE_SOURCE_BYTES = 8 * 1024 * 1024

APPLICATION_STATUSES = ["待了解", "准备材料", "已报名", "已入营", "通过", "未通过", "已放弃"]
MATERIAL_STATUSES = ["未准备", "准备中", "已完成", "需更新"]
