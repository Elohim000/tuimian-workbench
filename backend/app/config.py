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

# Keep the original four Markdown feeds as a second, independent source. The
# sync service merges both providers so a temporary failure in one feed does
# not discard notices already collected from the other provider.
GITHUB_SOURCE_NAME = "GitHub awesome-summer-camp-2026"
GITHUB_SOURCE_ID = "github"
GITHUB_SOURCES = {
    "理工类": "https://raw.githubusercontent.com/shenyanpai/awesome-summer-camp-2026/main/README-%E7%90%86%E5%B7%A5%E7%B1%BB-%E6%88%AA%E6%AD%A2%E6%97%A5%E6%9C%9F.md",
    "经管类": "https://raw.githubusercontent.com/shenyanpai/awesome-summer-camp-2026/main/README-%E7%BB%8F%E7%AE%A1%E7%B1%BB-%E6%88%AA%E6%AD%A2%E6%97%A5%E6%9C%9F.md",
    "文法类": "https://raw.githubusercontent.com/shenyanpai/awesome-summer-camp-2026/main/README-%E6%96%87%E6%B3%95%E7%B1%BB-%E6%88%AA%E6%AD%A2%E6%97%A5%E6%9C%9F.md",
    "医农类": "https://raw.githubusercontent.com/shenyanpai/awesome-summer-camp-2026/main/README-%E5%8C%BB%E5%86%9C%E7%B1%BB-%E6%88%AA%E6%AD%A2%E6%97%A5%E6%9C%9F.md",
}

APPLICATION_STATUSES = ["待了解", "准备材料", "已报名", "已入营", "通过", "未通过", "已放弃"]
MATERIAL_STATUSES = ["未准备", "准备中", "已完成", "需更新"]
