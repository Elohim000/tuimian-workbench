from datetime import date

from fastapi.testclient import TestClient

from app import db
from app import backup_service
import app.main as main_module
from app.main import app


def test_core_api_flow(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db, "DATABASE_PATH", tmp_path / "test.db")
    monkeypatch.setattr(main_module, "UPLOAD_DIR", tmp_path / "uploads")
    monkeypatch.setattr(main_module, "DATA_DIR", tmp_path)
    monkeypatch.setattr(main_module, "BACKUP_DIR", tmp_path / "backups")
    monkeypatch.setattr(backup_service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(backup_service, "DATABASE_PATH", tmp_path / "test.db")
    monkeypatch.setattr(backup_service, "UPLOAD_DIR", tmp_path / "uploads")
    monkeypatch.setattr(backup_service, "BACKUP_DIR", tmp_path / "backups")

    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200

        notices = client.get("/api/notices", params={"deadline_status": "全部"})
        assert notices.status_code == 200
        assert notices.json()["total"] >= 1
        assert notices.json()["page"] == 1
        assert notices.json()["page_size"] == 30
        assert notices.json()["total_pages"] >= 1
        notice_id = notices.json()["items"][0]["id"]

        favorite = client.post(f"/api/notices/{notice_id}/favorite")
        assert favorite.status_code == 201
        assert favorite.json()["is_favorite"] is True
        favorites = client.get("/api/notices", params={"deadline_status": "全部", "favorite_only": True})
        assert favorites.status_code == 200
        assert favorites.json()["total"] == 1
        assert favorites.json()["items"][0]["is_favorite"] == 1

        created = client.post(
            "/api/applications",
            json={"school": "测试大学", "title": "测试夏令营", "deadline": "2026-08-31"},
        )
        assert created.status_code == 201
        application_id = created.json()["id"]

        today_application = client.post(
            "/api/applications",
            json={"school": "今日大学", "title": "今日截止项目", "deadline": date.today().isoformat()},
        )
        assert today_application.status_code == 201

        updated = client.patch(
            f"/api/applications/{application_id}",
            json={"status": "准备材料", "note": "先准备成绩单"},
        )
        assert updated.status_code == 200
        assert updated.json()["status"] == "准备材料"

        profile = client.put(
            "/api/profile",
            json={
                "name": "测试同学",
                "phone": "13800138000",
                "email": "student@example.com",
                "university": "测试大学",
                "major": "自动化",
            },
        )
        assert profile.status_code == 200
        assert profile.json()["major"] == "自动化"
        assert profile.json()["phone"] == "13800138000"

        invalid_profile = client.put("/api/profile", json={"phone": "123", "email": "wrong"})
        assert invalid_profile.status_code == 422

        materials = client.get("/api/materials")
        assert materials.status_code == 200
        assert len(materials.json()["items"]) == 6
        material_id = materials.json()["items"][0]["id"]

        upload = client.post(
            f"/api/materials/{material_id}/files",
            files={"file": ("个人简历-v1.pdf", b"%PDF-1.4 test resume", "application/pdf")},
        )
        assert upload.status_code == 201
        file_id = upload.json()["id"]
        assert upload.json()["is_current"] == 1
        assert upload.json()["stored_name"] == "个人简历-v1.pdf"
        assert (tmp_path / "uploads" / "个人简历-v1.pdf").is_file()

        duplicate = client.post(
            f"/api/materials/{material_id}/files",
            files={"file": ("个人简历-copy.pdf", b"%PDF-1.4 test resume", "application/pdf")},
        )
        assert duplicate.status_code == 409

        invalid_file = client.post(
            f"/api/materials/{material_id}/files",
            files={"file": ("脚本.exe", b"unsafe", "application/octet-stream")},
        )
        assert invalid_file.status_code == 415

        text_material = client.post(
            "/api/materials",
            json={"name": "内部编辑测试材料", "status": "准备中", "note": ""},
        )
        assert text_material.status_code == 201
        text_material_id = text_material.json()["id"]
        text_upload = client.post(
            f"/api/materials/{text_material_id}/files",
            files={"file": ("个人陈述.md", "初稿内容".encode(), "text/markdown")},
        )
        assert text_upload.status_code == 201
        text_file_id = text_upload.json()["id"]
        inline_content = client.get(f"/api/material-files/{text_file_id}/content")
        assert inline_content.status_code == 200
        assert inline_content.content.decode() == "初稿内容"
        assert inline_content.headers["content-disposition"].startswith("inline")

        second_upload = client.post(
            f"/api/materials/{material_id}/files",
            files={"file": ("个人简历-v1.pdf", b"%PDF-1.4 updated resume", "application/pdf")},
        )
        assert second_upload.status_code == 201
        second_file_id = second_upload.json()["id"]
        assert second_upload.json()["stored_name"] == "个人简历-v1 (2).pdf"
        assert (tmp_path / "uploads" / "个人简历-v1 (2).pdf").is_file()

        material_after_upload = next(
            item for item in client.get("/api/materials").json()["items"] if item["id"] == material_id
        )
        assert material_after_upload["status"] == "已完成"
        assert len(material_after_upload["files"]) == 2
        assert material_after_upload["files"][0]["original_name"] == "个人简历-v1.pdf"
        assert material_after_upload["files"][0]["is_current"] == 1

        set_current = client.post(f"/api/material-files/{file_id}/current")
        assert set_current.status_code == 200
        assert set_current.json()["is_current"] == 1

        downloaded = client.get(f"/api/material-files/{file_id}/download")
        assert downloaded.status_code == 200
        assert downloaded.content == b"%PDF-1.4 test resume"

        deleted_file = client.delete(f"/api/material-files/{file_id}")
        assert deleted_file.status_code == 204
        material_after_first_delete = next(
            item for item in client.get("/api/materials").json()["items"] if item["id"] == material_id
        )
        assert material_after_first_delete["files"][0]["id"] == second_file_id
        assert material_after_first_delete["files"][0]["is_current"] == 1

        deleted_second_file = client.delete(f"/api/material-files/{second_file_id}")
        assert deleted_second_file.status_code == 204
        material_after_delete = next(
            item for item in client.get("/api/materials").json()["items"] if item["id"] == material_id
        )
        assert material_after_delete["status"] == "未准备"
        assert material_after_delete["files"] == []

        dashboard = client.get("/api/dashboard")
        assert dashboard.status_code == 200
        assert dashboard.json()["metrics"]["applications"] == 2
        assert dashboard.json()["metrics"]["favorites"] == 1
        assert len(dashboard.json()["actions"]["today"]) == 1

        backup = client.post("/api/backups")
        assert backup.status_code == 201
        backup_name = backup.json()["name"]
        assert (tmp_path / "backups" / backup_name).is_file()
        history = client.get("/api/backups")
        assert history.status_code == 200
        assert history.json()["items"][0]["name"] == backup_name

        client.put("/api/profile", json={"name": "被修改的名字"})
        restored = client.post(f"/api/backups/{backup_name}/restore")
        assert restored.status_code == 200
        assert client.get("/api/profile").json()["name"] == "测试同学"
