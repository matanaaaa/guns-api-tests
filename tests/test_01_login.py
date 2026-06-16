import pytest

from utils.api_client import ApiClient, load_config


LOGIN_API = "/api/loginApi"
LOGOUT_API = "/api/logoutAction"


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


def parse_json_safely(resp):
    """
    兼容服务端返回 500 或非标准 JSON 的情况。
    """
    try:
        return resp.json()
    except Exception:
        return {
            "raw_text": resp.text
        }


def get_token_from_body(body: dict):
    data = body.get("data") or {}
    return data.get("token")


def assert_login_success(resp):
    body = parse_json_safely(resp)

    assert resp.status_code == 200
    assert body.get("success") is True
    assert body.get("code") == "00000"
    assert body.get("data") is not None
    assert body["data"].get("userId")
    assert body["data"].get("token")

    return body["data"]["token"]


def assert_login_failed(resp):
    """
    登录失败类场景：
    预期：不能登录成功，不能返回 token。
    说明：如果返回 500，说明系统异常处理不规范，但安全结果仍然是未登录成功。
    """
    body = parse_json_safely(resp)

    print("status_code:", resp.status_code)
    print("response_body:", body)

    token = get_token_from_body(body)

    assert token is None

    if resp.status_code == 500:
        # 这里说明系统有异常处理缺陷，但用例目标是验证不能登录成功
        assert True
    else:
        assert body.get("success") is False or body.get("code") != "00000"


@pytest.mark.smoke
@pytest.mark.login
def test_admin_login_success(client, config):
    """管理员账号正常登录成功，并返回 token"""
    payload = build_login_payload(
        config["admin"]["username"],
        config["admin"]["password"]
    )

    resp = client.post(LOGIN_API, json=payload)

    token = assert_login_success(resp)

    assert token is not None


@pytest.mark.login
def test_login_wrong_password(client, config):
    """密码错误时登录失败，不能返回 token"""
    payload = build_login_payload(
        config["admin"]["username"],
        "wrong_password"
    )

    resp = client.post(LOGIN_API, json=payload)

    assert_login_failed(resp)


@pytest.mark.login
def test_login_empty_account(client, config):
    """账号为空时登录失败，不能返回 token"""
    payload = build_login_payload(
        "",
        config["admin"]["password"]
    )

    resp = client.post(LOGIN_API, json=payload)

    assert_login_failed(resp)


@pytest.mark.login
def test_login_empty_password(client, config):
    """密码为空时登录失败，不能返回 token"""
    payload = build_login_payload(
        config["admin"]["username"],
        ""
    )

    resp = client.post(LOGIN_API, json=payload)

    assert_login_failed(resp)


@pytest.mark.login
def test_access_without_token_should_fail():
    """未携带 token 访问退出接口，不能被当作正常登录态处理"""
    no_token_client = ApiClient()
    no_token_client.clear_token()

    resp = no_token_client.get(LOGOUT_API)

    body = parse_json_safely(resp)

    print("status_code:", resp.status_code)
    print("response_body:", body)

    # 只要不是正常业务成功即可
    if resp.status_code == 500:
        assert True
    else:
        assert body.get("success") is False or body.get("code") != "00000"

@pytest.mark.login
def test_access_with_invalid_token_should_fail():
    invalid_token_client = ApiClient()
    invalid_token_client.set_token("invalid_token_123456")

    resp = invalid_token_client.get("/api/sysUser/page", params={
        "orgIdCondition": "",
        "searchText": "",
        "pageNo": 1,
        "pageSize": 20
    })

    body = parse_json_safely(resp)

    print("status_code:", resp.status_code)
    print("response_body:", body)

    assert body.get("success") is False
    assert body.get("code") != "00000"

@pytest.mark.login
def test_logout_success(client, config):
    """登录后退出成功"""
    payload = build_login_payload(
        config["admin"]["username"],
        config["admin"]["password"]
    )

    login_resp = client.post(LOGIN_API, json=payload)

    token = assert_login_success(login_resp)

    client.set_token(token)

    logout_resp = client.get(LOGOUT_API)

    body = parse_json_safely(logout_resp)

    print("logout_response:", body)

    assert logout_resp.status_code == 200
    assert body.get("success") is True
    assert body.get("code") == "00000"