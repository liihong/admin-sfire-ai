"""
热点榜单字段适配单元测试
覆盖 Coze 最新输出：list[{hot_content, hot_type, hot_value}]
"""
from routers.client.coze import (
    _extract_hotspot_list_from_coze_response,
    _validate_and_normalize_item,
)


def test_extract_list_from_new_coze_output():
    """最新工作流输出变量名为 list"""
    payload = {
        "list": [
            {
                "hot_content": "把童年搬进森林深处",
                "hot_type": "热",
                "hot_value": 12105474,
            }
        ]
    }
    raw = _extract_hotspot_list_from_coze_response(payload)
    assert len(raw) == 1
    assert raw[0]["hot_content"] == "把童年搬进森林深处"


def test_normalize_new_fields():
    """新字段映射为对外统一格式 title/hot/hot_type"""
    item = {
        "hot_content": "把童年搬进森林深处",
        "hot_type": "热",
        "hot_value": 12105474,
    }
    normalized = _validate_and_normalize_item(item, index=0)
    assert normalized is not None
    assert normalized["title"] == "把童年搬进森林深处"
    assert normalized["hot"] == "12105474"
    assert normalized["hot_type"] == "热"
    assert normalized["id"]  # 无 id 时自动生成


def test_normalize_legacy_fields_still_works():
    """旧字段 title/hot 仍可解析"""
    item = {
        "title": "旧版热点标题",
        "hot": "9999",
        "id": "abc-1",
        "url": "https://example.com",
    }
    normalized = _validate_and_normalize_item(item)
    assert normalized is not None
    assert normalized["title"] == "旧版热点标题"
    assert normalized["hot"] == "9999"
    assert normalized["id"] == "abc-1"
    assert normalized["url"] == "https://example.com"


def test_extract_from_json_string():
    """content 可能是 JSON 字符串"""
    payload = '{"list":[{"hot_content":"测试","hot_type":"热","hot_value":100}]}'
    raw = _extract_hotspot_list_from_coze_response(payload)
    assert len(raw) == 1
    assert raw[0]["hot_value"] == 100
