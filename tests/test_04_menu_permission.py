import pytest

from utils.api_client import ApiClient, load_config


LOGIN_API = "/api/loginApi"
MENU_GROUP_API = "/api/sysMenu/getAppMenuGroupDetail"
MENU_DETAIL_API = "/api/sysMenu/detail"
MENU_OPTIONS_PAGE_API = "/api/sysMenuOptions/page"
RESOURCE_PAGE_API = "/api/resource/pageList"


@pytest.fixture(scope="module")
def client():
    return ApiClient()


@pytest.fixture(scope="module")
def normal_client(config):
    """登录普通用户账号，并设置 token。"""
    normal_user = config.get("normal_user")

    if not normal_user:
        pytest.skip("未配置 normal_user，跳过普通用户无权限测试")

    normal_client = ApiClient()

    payload = build_login_payload(
        normal_user["username"],
        normal_user["password"]
    )

    resp = normal_client.post(LOGIN_API, json=payload)

    print("normal_user_login_status_code:", resp.status_code)
    print("normal_user_login_response_text:", resp.text)

    assert resp.status_code == 200

    body = resp.json()
    assert body["success"] is True
    assert body["code"] == "00000"
    assert body["data"]["token"]

    normal_client.set_token(body["data"]["token"])
    return normal_client


@pytest.fixture(scope="module")
def config():
    return load_config()


def build_login_payload(account: str, password: str):
    return {
        "account": account,
        "password": password,
        "verKey": "",
        "verCode": "",
        "dragVerKey": "",
        "dragVerCode": "",
        "rememberMe": False
    }


@pytest.fixture(scope="module")
def admin_client(client, config):
    """登录管理员账号，并设置 authorization token。"""
    payload = build_login_payload(
        config["admin"]["username"],
        config["admin"]["password"]
    )

    resp = client.post(LOGIN_API, json=payload)
    assert resp.status_code == 200

    body = resp.json()
    assert body["success"] is True
    assert body["code"] == "00000"
    assert body["data"]["token"]

    client.set_token(body["data"]["token"])
    return client


def assert_success_response(body: dict):
    assert body["success"] is True
    assert body["code"] == "00000"
    assert body["message"] == "请求成功"


def assert_menu_node_structure(menu: dict):
    """校验菜单节点字段结构。"""
    assert "menuId" in menu
    assert "menuParentId" in menu
    assert "menuName" in menu
    assert "menuType" in menu
    assert "children" in menu
    assert "nodeId" in menu
    assert "nodeParentId" in menu

    assert menu["menuId"]
    assert menu["menuName"]
    assert isinstance(menu["menuType"], int)
    assert isinstance(menu["children"], list)


def flatten_menus(menu_list):
    """递归展开菜单树，兼容 menuList=None 的情况。"""
    result = []

    if not menu_list:
        return result

    for menu in menu_list:
        result.append(menu)
        children = menu.get("children") or []
        result.extend(flatten_menus(children))

    return result

def find_menu_by_name(admin_client, menu_name: str):
    """从后台菜单树中按名称查找菜单节点。"""
    resp = admin_client.get(MENU_GROUP_API, params={"searchText": ""})

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    for app in body["data"]:
        all_menus = flatten_menus(app.get("menuList") or [])
        for menu in all_menus:
            if menu.get("menuName") == menu_name:
                return menu

    return None

@pytest.mark.smoke
@pytest.mark.menu
def test_query_menu_group_success(admin_client):
    """
    用例：管理员查询应用菜单树成功。
    目的：验证菜单管理接口可正常返回应用和菜单树结构。
    """
    params = {
        "searchText": ""
    }

    resp = admin_client.get(MENU_GROUP_API, params=params)

    print("status_code:", resp.status_code)
    print("response_text:", resp.text)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    app_list = body["data"]

    assert isinstance(app_list, list)
    assert len(app_list) >= 1

    for app in app_list:
        assert "appId" in app
        assert "appName" in app
        assert "menuList" in app
        assert "openMenuIdList" in app

        assert app["appId"]
        assert app["appName"]
        assert isinstance(app["menuList"], list)
        assert isinstance(app["openMenuIdList"], list)


@pytest.mark.menu
def test_menu_group_contains_backend_app(admin_client):
    """
    用例：菜单应用列表中包含后台管理应用。
    目的：验证后台管理应用菜单数据存在。
    """
    resp = admin_client.get(MENU_GROUP_API, params={"searchText": ""})

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    app_names = [app["appName"] for app in body["data"]]

    assert "后台管理" in app_names


@pytest.mark.menu
def test_backend_menu_contains_core_modules(admin_client):
    """
    用例：后台管理菜单中包含核心模块。
    目的：验证组织架构、权限控制、后台配置等核心菜单存在。
    """
    resp = admin_client.get(MENU_GROUP_API, params={"searchText": ""})

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    backend_app = None
    for app in body["data"]:
        if app["appName"] == "后台管理":
            backend_app = app
            break

    assert backend_app is not None

    all_menus = flatten_menus(backend_app["menuList"])
    menu_names = [menu["menuName"] for menu in all_menus]

    assert "组织架构" in menu_names
    assert "权限控制" in menu_names
    assert "后台配置" in menu_names
    assert "人员" in menu_names
    assert "角色" in menu_names
    assert "菜单" in menu_names
    assert "资源" in menu_names


@pytest.mark.menu
def test_menu_node_field_structure(admin_client):
    """
    用例：校验菜单树节点字段结构。
    目的：验证菜单树返回字段完整，支持前端渲染和权限控制。
    """
    resp = admin_client.get(MENU_GROUP_API, params={"searchText": ""})

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    for app in body["data"]:
        for menu in app["menuList"]:
            assert_menu_node_structure(menu)

            for child in menu.get("children", []):
                assert_menu_node_structure(child)


@pytest.mark.menu
def test_query_menu_group_with_search_text(admin_client):
    """
    用例：按关键字查询菜单。
    目的：验证 searchText 查询条件可用。
    """
    params = {
        "searchText": "角色"
    }

    resp = admin_client.get(MENU_GROUP_API, params=params)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    app_list = body["data"]
    assert isinstance(app_list, list)

    all_menu_names = []

    for app in app_list:
        all_menus = flatten_menus(app.get("menuList") or [])
        all_menu_names.extend([menu["menuName"] for menu in all_menus])

    assert any("角色" in name for name in all_menu_names)


@pytest.mark.menu
def test_query_menu_group_without_token_should_fail():
    """
    用例：未携带 token 查询菜单树失败。
    目的：验证菜单接口需要登录认证。
    """
    no_token_client = ApiClient()
    no_token_client.clear_token()

    resp = no_token_client.get(MENU_GROUP_API, params={"searchText": ""})

    print("status_code:", resp.status_code)
    print("response_text:", resp.text)

    body = resp.json()

    assert body["success"] is False
    assert body["code"] != "00000"


@pytest.mark.menu
def test_menu_detail_success(admin_client):
    """
    用例：查看菜单详情成功。
    目的：验证可从菜单树中提取 menuId，并通过详情接口查询菜单完整信息。
    """
    menu = find_menu_by_name(admin_client, "角色")

    assert menu is not None
    assert menu.get("menuId")

    menu_id = menu["menuId"]

    resp = admin_client.get(MENU_DETAIL_API, params={
        "menuId": menu_id
    })

    print("detail_status_code:", resp.status_code)
    print("detail_response_text:", resp.text)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    data = body["data"]

    assert data is not None
    assert "menuName" in data
    assert data["menuName"] == "角色"


@pytest.mark.menu
def test_query_menu_options_page_success(admin_client):
    """
    用例：查询菜单功能分页成功。
    目的：验证菜单功能点/按钮权限配置接口可正常返回分页结构。
    """
    resp = admin_client.get(MENU_OPTIONS_PAGE_API, params={
        "pageNo": 1,
        "pageSize": 20
    })

    print("menu_options_status_code:", resp.status_code)
    print("menu_options_response_text:", resp.text)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    data = body["data"]

    assert data is not None
    assert "pageNo" in data
    assert "pageSize" in data
    assert "totalPage" in data
    assert "totalRows" in data
    assert "rows" in data
    assert isinstance(data["rows"], list)

@pytest.mark.menu
def test_query_menu_group_without_auth_menu_permission_should_fail(normal_client):
    """
    用例：普通用户无 AUTH_MENU 权限访问菜单管理失败。
    目的：验证菜单管理接口不仅要求登录，还要求具备 AUTH_MENU 权限码。
    """
    resp = normal_client.get(MENU_GROUP_API, params={
        "searchText": ""
    })

    print("no_permission_status_code:", resp.status_code)
    print("no_permission_response_text:", resp.text)

    body = resp.json()

    assert body["success"] is False
    assert body["code"] != "00000"

    if body.get("code") == "B0309":
        assert "权限校验失败" in body.get("message", "")