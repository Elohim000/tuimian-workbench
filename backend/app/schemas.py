import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .config import APPLICATION_STATUSES, MATERIAL_STATUSES


class ApplicationCreate(BaseModel):
    notice_id: int | None = None
    school: str = Field(min_length=1, max_length=120)
    title: str = Field(min_length=1, max_length=500)
    deadline: str | None = None
    status: str = "待了解"
    note: str = Field(default="", max_length=2000)
    source_url: str = ""


class ApplicationUpdate(BaseModel):
    school: str | None = Field(default=None, min_length=1, max_length=120)
    title: str | None = Field(default=None, min_length=1, max_length=500)
    deadline: str | None = None
    status: str | None = None
    note: str | None = Field(default=None, max_length=2000)
    source_url: str | None = Field(default=None, max_length=2000)


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = ""
    phone: str = ""
    email: str = ""
    university: str = ""
    college: str = ""
    major: str = ""
    grade: str = ""
    graduation_year: str = ""
    gpa: str = ""
    gpa_scale: str = ""
    rank: str = ""
    cohort_size: str = ""
    cet4: str = ""
    cet6: str = ""
    ielts: str = ""
    toefl: str = ""
    target_major: str = ""
    target_direction: str = ""
    target_region: str = ""
    research: str = ""
    competitions: str = ""
    honors: str = ""

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        text = value.strip()
        if text and not re.fullmatch(r"1[3-9]\d{9}", text):
            raise ValueError("手机号格式不正确")
        return text

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        text = value.strip()
        if text and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", text):
            raise ValueError("邮箱格式不正确")
        return text


class MaterialCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    status: str = "未准备"
    note: str = Field(default="", max_length=1000)


class MaterialUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    status: str | None = None
    note: str | None = Field(default=None, max_length=1000)


def ensure_application_status(status: str) -> str:
    if status not in APPLICATION_STATUSES:
        raise ValueError(f"无效申请状态：{status}")
    return status


def ensure_material_status(status: str) -> str:
    if status not in MATERIAL_STATUSES:
        raise ValueError(f"无效材料状态：{status}")
    return status
