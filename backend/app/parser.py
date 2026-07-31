import hashlib
import re
from datetime import date, datetime
from urllib.parse import urlparse

LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)")
DATE_RE = re.compile(r"(20\d{2})[-/.年](\d{1,2})[-/.月](\d{1,2})")


def source_key(discipline: str, school: str, title: str, source_url: str) -> str:
    raw = "|".join([discipline, school, title, source_url])
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


UNKNOWN_DEADLINES = {"", "nan", "none", "null", "undefined", "invalid date", "暂无", "待确认", "未确认"}


def normalize_deadline(raw: str | None) -> tuple[str | None, str, bool]:
    text = str(raw or "").strip()
    struck = "~~" in text
    clean = text.replace("~~", "").strip()
    if clean.lower() in UNKNOWN_DEADLINES:
        return None, "未确认", struck
    match = DATE_RE.search(clean)
    if not match:
        return None, "未确认", struck
    try:
        value = date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None, "未确认", struck
    return value.isoformat(), clean, struck or value < date.today()


def parse_notice_markdown(markdown: str, discipline: str) -> list[dict]:
    notices: list[dict] = []
    for line in markdown.splitlines():
        stripped = line.strip()
        if stripped.count("|") < 2:
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if len(cells) != 3:
            continue
        deadline_raw, school, notice_cell = cells
        if deadline_raw in {"截止时间", "截止日期"} or set(deadline_raw) <= {"-", ":", " "}:
            continue
        match = LINK_RE.search(notice_cell)
        if match:
            title, url = match.group(1).strip(), match.group(2).strip()
        else:
            title, url = re.sub(r"[*_~]", "", notice_cell).strip(), ""
        school = re.sub(r"[*_~]", "", school).strip()
        if not school or not title:
            continue
        deadline, deadline_text, expired = normalize_deadline(deadline_raw)
        valid_url = url if urlparse(url).scheme in {"http", "https"} else ""
        notices.append(
            {
                "source_key": source_key(discipline, school, title, valid_url),
                "discipline": discipline,
                "deadline": deadline,
                "deadline_text": deadline_text,
                "school": school,
                "title": title,
                "source_url": valid_url,
                "is_expired": int(expired),
                "synced_at": datetime.now().isoformat(timespec="seconds"),
            }
        )
    return notices
