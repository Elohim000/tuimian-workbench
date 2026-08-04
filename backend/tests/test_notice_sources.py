from app import db


def test_source_sync_replaces_only_stale_rows_from_included_provider(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db, "DATABASE_PATH", tmp_path / "test.db")
    db.init_db()

    with db.connect() as connection:
        connection.execute("delete from notices")
        for key, provider in (
            ("favorite-old", "github"),
            ("application-old", "github"),
            ("unused-old", "github"),
            ("stale-xingke", "xingke"),
        ):
            connection.execute(
                """insert into notices
                (source_key, discipline, school, title, source_provider, synced_at)
                values (?, '理工类', '测试大学', ?, ?, '2026-01-01T00:00:00')""",
                (key, key, provider),
            )
        favorite_id = connection.execute(
            "select id from notices where source_key = 'favorite-old'"
        ).fetchone()[0]
        application_id = connection.execute(
            "select id from notices where source_key = 'application-old'"
        ).fetchone()[0]
        connection.execute(
            "insert into notice_favorites(notice_id, created_at) values (?, ?)",
            (favorite_id, db.now_text()),
        )
        connection.execute(
            """insert into applications
            (notice_id, school, title, status, created_at, updated_at)
            values (?, '测试大学', '已加入的旧通知', '待了解', ?, ?)""",
            (application_id, db.now_text(), db.now_text()),
        )

    incoming = {
        "source_key": "current-xingke",
        "discipline": "理工类",
        "deadline": "2026-09-01",
        "deadline_text": "2026-09-01",
        "school": "新大学",
        "title": "新通知",
        "source_url": "https://example.edu/new",
        "source_provider": "xingke",
        "is_expired": 0,
        "synced_at": "2026-08-01T12:00:00",
    }
    db.upsert_notices([incoming])

    with db.connect() as connection:
        keys = {
            row[0]
            for row in connection.execute("select source_key from notices").fetchall()
        }
    assert keys == {"favorite-old", "application-old", "unused-old", "current-xingke"}


def test_combined_sync_can_clean_both_providers_without_touching_workflow_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db, "DATABASE_PATH", tmp_path / "test.db")
    db.init_db()
    with db.connect() as connection:
        connection.execute("delete from notices")
        for key, provider in (("old-github", "github"), ("old-xingke", "xingke")):
            connection.execute(
                """insert into notices
                (source_key, discipline, school, title, source_provider, synced_at)
                values (?, '理工类', '测试大学', ?, ?, '2026-01-01T00:00:00')""",
                (key, key, provider),
            )
    incoming = [
        {
            "source_key": "new-github",
            "discipline": "理工类",
            "deadline": "2026-09-01",
            "deadline_text": "2026-09-01",
            "school": "新大学",
            "title": "新 GitHub 通知",
            "source_url": "https://example.edu/github",
            "source_provider": "github",
            "is_expired": 0,
            "synced_at": "2026-08-01T12:00:00",
        },
        {
            "source_key": "new-xingke",
            "discipline": "理工类",
            "deadline": "2026-09-02",
            "deadline_text": "2026-09-02",
            "school": "新大学",
            "title": "新星刻通知",
            "source_url": "https://example.edu/xingke",
            "source_provider": "xingke",
            "is_expired": 0,
            "synced_at": "2026-08-01T12:00:00",
        },
    ]
    db.upsert_notices(incoming, cleanup_providers={"github", "xingke"})
    with db.connect() as connection:
        keys = {row[0] for row in connection.execute("select source_key from notices").fetchall()}
    assert keys == {"new-github", "new-xingke"}
