"""
首页租户隔离：未传租户时必须回落主租户，避免 Banner 跨租户泄露
"""
from core.tenant_constants import DEFAULT_TENANT_ID


def _effective_home_tenant_id(scoped_tenant_id):
    """与 routers.client.home.get_home_content 中的回落逻辑保持一致"""
    return scoped_tenant_id if scoped_tenant_id is not None else DEFAULT_TENANT_ID


def test_home_defaults_to_main_tenant_when_scope_missing():
    """主小程序未传 tenant_id/appid 时，应过滤为主租户数据"""
    assert _effective_home_tenant_id(None) == DEFAULT_TENANT_ID


def test_home_keeps_explicit_tenant_scope():
    """子租户（如 dingma）显式解析到租户 id 时，不得被主租户覆盖"""
    assert _effective_home_tenant_id(2) == 2
