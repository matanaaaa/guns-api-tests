import pytest
import time

from utils.api_client import ApiClient, load_config


LOGIN_API = "/api/loginApi"
ROLE_LIST_API = "/api/sysRole/list"
ROLE_PAGE_API = "/api/sysRole/page"
ROLE_ADD_API = "/api/sysRole/add"
ROLE_DETAIL_API = "/api/sysRole/detail"
ROLE_EDIT_API = "/api/sysRole/edit"
ROLE_DELETE_API = "/api/sysRole/delete"


@pytest.fixture(scope="module")
def client():
    return ApiClient()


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
    """
    登录管理员账号，并设置 authorization token。
    """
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


def assert_role_field_structure(role: dict):
    """
    校验角色对象字段结构。
    """
    assert "roleId" in role
    assert "roleName" in role
    assert "roleType" in role

    assert role["roleId"]
    assert role["roleName"]
    assert isinstance(role["roleType"], int)


def assert_role_page_structure(body: dict):
    """校验角色分页接口基础结构。"""
    assert_success_response(body)

    data = body["data"]
    assert data is not None

    assert "pageNo" in data
    assert "pageSize" in data
    assert "totalPage" in data
    assert "totalRows" in data
    assert "rows" in data

    assert isinstance(data["rows"], list)


def build_add_role_payload(role_name: str, role_code: str):
    """
    构造新增角色请求体。
    如果接口提示字段缺失，再根据 SysRoleRequest 补字段。
    """
    return {
        "roleName": role_name,
        "roleCode": role_code,
        "roleType": 1,
        "roleSort": 100,
        "statusFlag": 1
    }


def create_test_role(admin_client, role_prefix="test_role"):
    """创建测试角色，并通过分页查询拿到 roleId。"""
    timestamp = int(time.time())
    role_name = f"{role_prefix}_{timestamp}"
    role_code = f"{role_prefix}_{timestamp}"

    payload = build_add_role_payload(role_name, role_code)

    resp = admin_client.post(ROLE_ADD_API, json=payload)

    print("add_role_status_code:", resp.status_code)
    print("add_role_response_text:", resp.text)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    page_resp = admin_client.get(ROLE_PAGE_API, params={
        "searchText": role_name,
        "pageNo": 1,
        "pageSize": 20
    })

    assert page_resp.status_code == 200

    page_body = page_resp.json()
    assert_role_page_structure(page_body)

    rows = page_body["data"]["rows"]
    assert len(rows) >= 1

    for role in rows:
        if role.get("roleName") == role_name:
            return role_name, role_code, role["roleId"], role

    raise AssertionError(f"未在角色分页中查询到新增角色：{role_name}")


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


@pytest.mark.smoke
@pytest.mark.role
def test_query_role_list_success(admin_client):
    """
    用例：管理员查询角色列表成功。
    目的：验证角色列表接口可正常返回系统角色数据。
    """
    resp = admin_client.get(ROLE_LIST_API)

    print("status_code:", resp.status_code)
    print("response_text:", resp.text)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    roles = body["data"]
    assert isinstance(roles, list)
    assert len(roles) >= 1

    for role in roles:
        assert_role_field_structure(role)


@pytest.mark.role
def test_role_list_contains_admin_role(admin_client):
    """
    用例：角色列表中应包含后台管理员角色。
    目的：验证系统初始化角色数据正确。
    """
    resp = admin_client.get(ROLE_LIST_API)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    role_names = [role["roleName"] for role in body["data"]]

    assert "后台管理员" in role_names


@pytest.mark.role
def test_role_list_contains_normal_role(admin_client):
    """
    用例：角色列表中应包含普通人员角色。
    目的：验证基础业务角色存在。
    """
    resp = admin_client.get(ROLE_LIST_API)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    role_names = [role["roleName"] for role in body["data"]]

    assert "普通人员" in role_names


@pytest.mark.role
def test_query_role_list_without_token_should_fail():
    """
    用例：未携带 token 查询角色列表失败。
    目的：验证角色列表接口需要登录认证。
    """
    no_token_client = ApiClient()
    no_token_client.clear_token()

    resp = no_token_client.get(ROLE_LIST_API)

    print("status_code:", resp.status_code)
    print("response_text:", resp.text)

    body = resp.json()

    assert body["success"] is False
    assert body["code"] != "00000"


@pytest.mark.role
def test_query_role_page_success(admin_client):
    """
    用例：管理员查询角色分页成功。
    目的：验证角色分页接口可正常返回分页结构和角色数据。
    """
    resp = admin_client.get(ROLE_PAGE_API, params={
        "searchText": "",
        "pageNo": 1,
        "pageSize": 20
    })

    print("status_code:", resp.status_code)
    print("response_text:", resp.text)

    assert resp.status_code == 200

    body = resp.json()
    assert_role_page_structure(body)

    rows = body["data"]["rows"]
    assert len(rows) >= 1

    for role in rows:
        assert_role_field_structure(role)


@pytest.mark.role
def test_add_role_success(admin_client):
    """
    用例：新增角色成功。
    目的：验证管理员具备新增角色权限，且新增后角色列表可查询到。
    """
    role_name, role_code, role_id, role = create_test_role(admin_client, "test_add_role")

    assert role_id
    assert role["roleName"] == role_name


@pytest.mark.role
def test_role_detail_success(admin_client):
    """
    用例：查看角色详情成功。
    目的：验证新增角色后，可通过详情接口查询角色基础信息。
    """
    role_name, role_code, role_id, _ = create_test_role(admin_client, "test_role_detail")

    resp = admin_client.get(ROLE_DETAIL_API, params={
        "roleId": role_id
    })

    print("detail_status_code:", resp.status_code)
    print("detail_response_text:", resp.text)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    data = body["data"]
    assert data is not None
    assert data["roleId"] == role_id
    assert data["roleName"] == role_name


@pytest.mark.role
def test_edit_role_success(admin_client):
    """
    用例：编辑角色成功。
    目的：验证角色编辑接口可用，且编辑后详情数据更新。
    """
    role_name, role_code, role_id, _ = create_test_role(admin_client, "test_edit_role")

    new_role_name = f"{role_name}_edited"

    payload = build_add_role_payload(new_role_name, role_code)
    payload["roleId"] = role_id

    resp = admin_client.post(ROLE_EDIT_API, json=payload)

    print("edit_role_status_code:", resp.status_code)
    print("edit_role_response_text:", resp.text)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    detail_resp = admin_client.get(ROLE_DETAIL_API, params={
        "roleId": role_id
    })

    detail_body = detail_resp.json()
    assert_success_response(detail_body)

    assert detail_body["data"]["roleName"] == new_role_name


@pytest.mark.role
def test_add_role_without_add_role_permission_should_fail(normal_client):
    """
    用例：普通用户无 ADD_ROLE 权限新增角色失败。
    目的：验证系统针对角色新增接口进行了权限码校验。
    """
    timestamp = int(time.time())
    payload = build_add_role_payload(
        f"test_no_perm_role_{timestamp}",
        f"test_no_perm_role_{timestamp}"
    )

    resp = normal_client.post(ROLE_ADD_API, json=payload)

    print("no_permission_status_code:", resp.status_code)
    print("no_permission_response_text:", resp.text)

    body = resp.json()

    assert body["success"] is False
    assert body["code"] != "00000"

    # 如果系统返回明确权限码，可以加强断言
    if body.get("code") == "B0309":
        assert "权限校验失败" in body.get("message", "")