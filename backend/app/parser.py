import hashlib
import html
import re
from collections.abc import Mapping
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


def parse_notice_markdown(
    markdown: str,
    discipline: str,
    synced_at: str | None = None,
    source_provider: str = "github",
) -> list[dict]:
    timestamp = synced_at or datetime.now().isoformat(timespec="seconds")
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
                "source_provider": source_provider,
                "is_expired": int(expired),
                "synced_at": timestamp,
            }
        )
    return notices


XINGKE_TAG_DISCIPLINES = {
    "医学": "医农类",
    "经管": "经管类",
    "文学": "文法类",
    "法学": "文法类",
    "设计": "文法类",
    "体育": "文法类",
}

MEDICINE_AGRICULTURE_KEYWORDS = (
    "医学", "医院", "临床", "口腔", "护理", "药学", "中药", "公共卫生", "兽医",
    "农学", "农业", "作物", "园艺", "植物保护", "林学", "畜牧", "水产",
)
ECONOMICS_MANAGEMENT_KEYWORDS = (
    "经济", "金融", "会计", "工商管理", "管理学", "管理科学", "公共管理", "旅游管理",
    "审计", "财政", "税务", "保险", "国际商务", "资产评估",
)
HUMANITIES_LAW_KEYWORDS = (
    "文学", "语言", "外国语", "新闻", "传播", "法学", "法律", "哲学", "历史",
    "教育学", "社会学", "政治学", "马克思", "艺术", "设计", "音乐", "体育",
)


def clean_notice_text(value) -> str:
    text = html.unescape(str(value or ""))
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def classify_xingke_discipline(item: Mapping) -> str:
    category_tag = clean_notice_text(item.get("category_tag"))
    if category_tag in XINGKE_TAG_DISCIPLINES:
        return XINGKE_TAG_DISCIPLINES[category_tag]
    if category_tag and category_tag not in {"其它", "院校信息"}:
        return "理工类"

    disciplines = item.get("disciplines")
    if isinstance(disciplines, list):
        discipline_text = " ".join(clean_notice_text(value) for value in disciplines)
    else:
        discipline_text = clean_notice_text(disciplines)
    searchable = " ".join(
        [
            discipline_text,
            clean_notice_text(item.get("subject")),
            clean_notice_text(item.get("major")),
            clean_notice_text(item.get("department")),
            clean_notice_text(item.get("title")),
        ]
    )
    if any(keyword in searchable for keyword in MEDICINE_AGRICULTURE_KEYWORDS):
        return "医农类"
    if any(keyword in searchable for keyword in ECONOMICS_MANAGEMENT_KEYWORDS):
        return "经管类"
    if any(keyword in searchable for keyword in HUMANITIES_LAW_KEYWORDS):
        return "文法类"
    return "理工类"


def parse_xingke_payload(payload, synced_at: str | None = None) -> list[dict]:
    """Convert Xingke's public JSON payload into the local notice schema."""
    raw_items = payload.get("items") if isinstance(payload, Mapping) else payload
    if not isinstance(raw_items, list):
        raise ValueError("星刻保研网数据格式已变化")

    timestamp = synced_at or datetime.now().isoformat(timespec="seconds")
    notices: list[dict] = []
    seen: set[str] = set()
    for item in raw_items:
        if not isinstance(item, Mapping):
            continue
        school = clean_notice_text(item.get("school"))
        title = clean_notice_text(item.get("title"))
        if not school or not title:
            continue

        discipline = classify_xingke_discipline(item)
        candidate_url = clean_notice_text(item.get("url"))
        source_url = candidate_url if urlparse(candidate_url).scheme in {"http", "https"} else ""
        deadline_raw = clean_notice_text(item.get("signup_end") or item.get("signup_end_text"))
        deadline, normalized_text, expired = normalize_deadline(deadline_raw)
        deadline_text = clean_notice_text(item.get("signup_end_text")) or normalized_text
        key = source_key(discipline, school, title, source_url)
        if key in seen:
            continue
        seen.add(key)
        notices.append(
            {
                "source_key": key,
                "discipline": discipline,
                "deadline": deadline,
                "deadline_text": deadline_text,
                "school": school,
                "title": title,
                # Use the original publisher URL, never Xingke's detail/ad page.
                "source_url": source_url,
                "source_provider": "xingke",
                "is_expired": int(expired),
                "synced_at": timestamp,
            }
        )
    return notices


def _normalized_identity_text(value: str | None) -> str:
    return re.sub(r"[^\w\u4e00-\u9fff]+", "", str(value or "").casefold())


def canonical_notice_identity(notice: Mapping) -> tuple[str, ...]:
    """Build a stable cross-provider identity for exact de-duplication."""
    source_url = clean_notice_text(notice.get("source_url"))
    if source_url:
        parsed = urlparse(source_url)
        host = parsed.netloc.casefold().removeprefix("www.")
        path = parsed.path.rstrip("/") or "/"
        if host and path:
            return ("url", parsed.scheme.casefold(), host, path)
    return (
        "fields",
        _normalized_identity_text(notice.get("school")),
        _normalized_identity_text(notice.get("title")),
        str(notice.get("deadline") or ""),
    )


def merge_notice_sources(notices: list[dict]) -> list[dict]:
    """Merge providers while preferring Xingke when the same notice overlaps.

    Records from one provider are kept as-is because one publisher may expose
    multiple category-specific notices under the same URL. Only cross-provider
    overlap is removed.
    """
    priority = {"xingke": 0, "github": 1}
    groups: dict[tuple[str, ...], list[dict]] = {}
    for notice in notices:
        groups.setdefault(canonical_notice_identity(notice), []).append(notice)

    merged: list[dict] = []
    for group in groups.values():
        providers = {notice.get("source_provider") for notice in group}
        if len(providers) <= 1:
            merged.extend(group)
            continue
        preferred = min(providers, key=lambda provider: priority.get(provider, 99))
        merged.extend(notice for notice in group if notice.get("source_provider") == preferred)
    return merged
