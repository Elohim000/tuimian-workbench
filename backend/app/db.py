import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta

from .config import DATA_DIR, DATABASE_PATH
from .parser import source_key
from .snapshot import DEFAULT_MATERIALS, SNAPSHOT_NOTICES


def now_text() -> str:
    return datetime.now().isoformat(timespec="seconds")


@contextmanager
def connect():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("pragma foreign_keys = on")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def rows(rows) -> list[dict]:
    return [dict(row) for row in rows]


def init_db() -> None:
    (DATA_DIR / "uploads").mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "backups").mkdir(parents=True, exist_ok=True)
    with connect() as conn:
        conn.executescript(
            """
            create table if not exists notices (
                id integer primary key autoincrement,
                source_key text not null unique,
                discipline text not null,
                deadline text,
                deadline_text text not null default '暂无',
                school text not null,
                title text not null,
                source_url text not null default '',
                source_provider text not null default 'legacy',
                is_expired integer not null default 0,
                is_demo integer not null default 0,
                synced_at text not null
            );
            create index if not exists idx_notices_deadline on notices(deadline);
            create index if not exists idx_notices_discipline on notices(discipline);

            create table if not exists applications (
                id integer primary key autoincrement,
                notice_id integer references notices(id) on delete set null,
                school text not null,
                title text not null,
                deadline text,
                status text not null default '待了解',
                note text not null default '',
                source_url text not null default '',
                deadline_overridden integer not null default 0,
                created_at text not null,
                updated_at text not null
            );
            create unique index if not exists idx_app_notice_unique
                on applications(notice_id) where notice_id is not null;

            create table if not exists notice_favorites (
                id integer primary key autoincrement,
                notice_id integer not null unique references notices(id) on delete cascade,
                created_at text not null
            );

            create table if not exists profile (
                id integer primary key check(id = 1),
                name text not null default '',
                phone text not null default '',
                email text not null default '',
                university text not null default '',
                college text not null default '',
                major text not null default '',
                grade text not null default '',
                graduation_year text not null default '',
                gpa text not null default '',
                gpa_scale text not null default '',
                rank text not null default '',
                cohort_size text not null default '',
                cet4 text not null default '',
                cet6 text not null default '',
                ielts text not null default '',
                toefl text not null default '',
                target_major text not null default '',
                target_direction text not null default '',
                target_region text not null default '',
                research text not null default '',
                competitions text not null default '',
                honors text not null default '',
                updated_at text not null
            );

            create table if not exists materials (
                id integer primary key autoincrement,
                name text not null unique,
                status text not null default '未准备',
                note text not null default '',
                updated_at text not null
            );

            create table if not exists material_files (
                id integer primary key autoincrement,
                material_id integer not null references materials(id) on delete cascade,
                original_name text not null,
                stored_name text not null unique,
                extension text not null,
                mime_type text not null default 'application/octet-stream',
                size_bytes integer not null,
                sha256 text not null,
                is_current integer not null default 0,
                uploaded_at text not null
            );
            create index if not exists idx_material_files_material on material_files(material_id, is_current, uploaded_at);

            create table if not exists sync_logs (
                id integer primary key autoincrement,
                status text not null,
                source text not null,
                item_count integer not null default 0,
                message text not null default '',
                created_at text not null
            );
            """
        )
        notice_columns = {row[1] for row in conn.execute("pragma table_info(notices)").fetchall()}
        if "is_demo" not in notice_columns:
            conn.execute("alter table notices add column is_demo integer not null default 0")
        if "source_provider" not in notice_columns:
            conn.execute("alter table notices add column source_provider text not null default 'legacy'")
            conn.execute("update notices set source_provider = case when is_demo = 1 then 'snapshot' else 'github' end")
        profile_columns = {row[1] for row in conn.execute("pragma table_info(profile)").fetchall()}
        if "phone" not in profile_columns:
            conn.execute("alter table profile add column phone text not null default ''")
        if "email" not in profile_columns:
            conn.execute("alter table profile add column email text not null default ''")
        conn.execute("insert or ignore into profile(id, updated_at) values (1, ?)", (now_text(),))
        for name in DEFAULT_MATERIALS:
            conn.execute(
                "insert or ignore into materials(name, status, note, updated_at) values (?, '未准备', '', ?)",
                (name, now_text()),
            )
        count = conn.execute("select count(*) from notices").fetchone()[0]
        if count == 0:
            seed_snapshot(conn)
        else:
            for item in SNAPSHOT_NOTICES:
                key = source_key(item["discipline"], item["school"], item["title"], item["source_url"])
                conn.execute(
                    "update notices set is_demo = 1, source_provider = 'snapshot' where source_key = ?",
                    (key,),
                )


def seed_snapshot(conn: sqlite3.Connection) -> None:
    current = date.today()
    for index, item in enumerate(SNAPSHOT_NOTICES):
        seeded = dict(item)
        if index < 5:
            seeded["deadline"] = (current + timedelta(days=[2, 5, 9, 15, 24][index])).isoformat()
            seeded["deadline_text"] = seeded["deadline"]
        seeded["source_key"] = source_key(
            seeded["discipline"], seeded["school"], seeded["title"], seeded["source_url"]
        )
        seeded["is_expired"] = 0
        seeded["is_demo"] = 1
        seeded["source_provider"] = "snapshot"
        seeded["synced_at"] = now_text()
        conn.execute(
            """insert or ignore into notices
            (source_key, discipline, deadline, deadline_text, school, title, source_url, source_provider, is_expired, is_demo, synced_at)
            values (:source_key, :discipline, :deadline, :deadline_text, :school, :title, :source_url, :source_provider, :is_expired, :is_demo, :synced_at)""",
            seeded,
        )
    conn.execute(
        "insert into sync_logs(status, source, item_count, message, created_at) values ('demo', 'snapshot', ?, ?, ?)",
        (len(SNAPSHOT_NOTICES), "首次启动使用内置演示快照", now_text()),
    )


def upsert_notices(notices: list[dict], cleanup_providers: set[str] | None = None) -> int:
    with connect() as conn:
        conn.execute("delete from notices where is_demo = 1")
        for notice in notices:
            notice["is_demo"] = 0
            notice.setdefault("source_provider", "unknown")
            conn.execute(
                """
                insert into notices
                (source_key, discipline, deadline, deadline_text, school, title, source_url, source_provider, is_expired, is_demo, synced_at)
                values (:source_key, :discipline, :deadline, :deadline_text, :school, :title, :source_url, :source_provider, :is_expired, :is_demo, :synced_at)
                on conflict(source_key) do update set
                    discipline=excluded.discipline,
                    deadline=excluded.deadline,
                    deadline_text=excluded.deadline_text,
                    school=excluded.school,
                    title=excluded.title,
                    source_url=excluded.source_url,
                    source_provider=excluded.source_provider,
                    is_expired=excluded.is_expired,
                    is_demo=excluded.is_demo,
                    synced_at=excluded.synced_at
                """,
                notice,
            )
        # Clean only providers successfully included in this sync. This keeps
        # the two-source merge resilient when one upstream feed is unavailable.
        sync_times_by_provider: dict[str, set[str]] = {}
        for notice in notices:
            sync_times_by_provider.setdefault(notice["source_provider"], set()).add(notice["synced_at"])
        cleanup_providers = set(sync_times_by_provider) if cleanup_providers is None else cleanup_providers
        protected = """
            and not exists (select 1 from notice_favorites f where f.notice_id = notices.id)
            and not exists (select 1 from applications a where a.notice_id = notices.id)
        """
        for provider, sync_times in sync_times_by_provider.items():
            if provider not in cleanup_providers or len(sync_times) != 1:
                continue
            conn.execute(
                f"delete from notices where source_provider = ? and synced_at <> ? {protected}",
                (provider, next(iter(sync_times))),
            )
        return len(notices)


def log_sync(status: str, source: str, count: int, message: str) -> None:
    with connect() as conn:
        conn.execute(
            "insert into sync_logs(status, source, item_count, message, created_at) values (?, ?, ?, ?, ?)",
            (status, source, count, message, now_text()),
        )


def latest_sync() -> dict | None:
    with connect() as conn:
        row = conn.execute("select * from sync_logs order by id desc limit 1").fetchone()
        return dict(row) if row else None
