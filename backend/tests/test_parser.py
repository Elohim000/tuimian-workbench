from datetime import date, timedelta

from app.parser import classify_xingke_discipline, normalize_deadline, parse_notice_markdown, parse_xingke_payload


def test_parse_three_column_markdown_with_and_without_outer_pipes():
    markdown = """
截止时间 | 学校名称 | 通知
--- | --- | ---
2026-08-21 | 清华大学 | [清华大学自动化系夏令营通知](https://example.com/thu)
| 暂无 | 浙江大学 | [浙江大学控制学院预推免通知](https://example.com/zju) |
"""
    result = parse_notice_markdown(markdown, "理工类")
    assert len(result) == 2
    assert result[0]["school"] == "清华大学"
    assert result[0]["deadline"] == "2026-08-21"
    assert result[0]["source_url"] == "https://example.com/thu"
    assert result[1]["deadline"] is None


def test_strikethrough_deadline_is_expired():
    value, text, expired = normalize_deadline("~~2026-07-01~~")
    assert value == "2026-07-01"
    assert expired is True


def test_future_deadline_is_open():
    future = (date.today() + timedelta(days=7)).isoformat()
    value, _, expired = normalize_deadline(future)
    assert value == future
    assert expired is False


def test_unknown_and_invalid_deadlines_are_normalized():
    for raw in [None, "", "  ", "NaN", "nan", "None", "null", "未确认", "2026-02-30", "不是日期"]:
        value, text, expired = normalize_deadline(raw)
        assert value is None
        assert text == "未确认"
        assert expired is False


def test_parse_xingke_payload_uses_original_url_and_maps_disciplines():
    payload = {
        "items": [
            {
                "id": 101,
                "school": "上海交通大学",
                "department": "医学院附属医院",
                "title": " 2027 年优秀本科生研习营报名通知 ",
                "category_tag": "医学",
                "signup_end": "2026-08-21",
                "signup_end_text": "2026年8月21日 12:00",
                "url": "https://hospital.example.edu/notice/101",
                "disciplines": [],
            },
            {
                "id": 102,
                "school": "测试大学",
                "department": "商学院",
                "title": "金融硕士预推免通知",
                "category_tag": "其它",
                "signup_end": "",
                "url": "javascript:alert(1)",
                "disciplines": ["金融"],
            },
        ]
    }

    result = parse_xingke_payload(payload, synced_at="2026-08-01T10:00:00")

    assert len(result) == 2
    assert result[0]["discipline"] == "医农类"
    assert result[0]["deadline"] == "2026-08-21"
    assert result[0]["deadline_text"] == "2026年8月21日 12:00"
    assert result[0]["source_url"] == "https://hospital.example.edu/notice/101"
    assert result[0]["source_provider"] == "xingke"
    assert result[0]["synced_at"] == "2026-08-01T10:00:00"
    assert result[1]["discipline"] == "经管类"
    assert result[1]["source_url"] == ""


def test_xingke_payload_validation_and_tag_fallbacks():
    assert classify_xingke_discipline({"category_tag": "计算机电子"}) == "理工类"
    assert classify_xingke_discipline({"category_tag": "法学"}) == "文法类"
    assert classify_xingke_discipline({"category_tag": "其它", "major": "农学"}) == "医农类"
    try:
        parse_xingke_payload({"unexpected": []})
    except ValueError as exc:
        assert "格式已变化" in str(exc)
    else:
        raise AssertionError("invalid payload should fail")
