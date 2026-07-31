from datetime import date, timedelta

from app.parser import normalize_deadline, parse_notice_markdown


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
