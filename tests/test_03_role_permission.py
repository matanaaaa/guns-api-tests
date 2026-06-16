import pytest

from utils.api_client import ApiClient, load_config


LOGIN_API = "/api/loginApi"
ROLE_LIST_API = "/api/sysRole/list"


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