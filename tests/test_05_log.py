import pytest

from utils.api_client import ApiClient, load_config
from utils.db_client import DbClient

LOGIN_API = "/api/loginApi"
LOGIN_LOG_PAGE_API = "/api/loginLog/page"


@pytest.fixture(scope="module")
def client():
    return ApiClient()


@pytest.fixture(scope="module")
def config():
    return load_config()


@pytest.fixture(scope="module")
def db():
    db_client = DbClient()
    yield db_client
    db_client.close()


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


def assert_login_log_page_structure(body: dict):
    """校验登录日志分页结构。"""
    assert_success_response(body)

    data = body["data"]
    assert data is not None

    assert "pageNo" in data
    assert "pageSize" in data
    assert "totalPage" in data
    assert "totalRows" in data
    assert "rows" in data

    assert isinstance(data["pageNo"], int)
    assert isinstance(data["pageSize"], int)
    assert isinstance(data["totalPage"], int)
    assert isinstance(data["totalRows"], int)
    assert isinstance(data["rows"], list)


def assert_login_log_field_structure(log: dict):
    """校验单条登录日志字段结构。"""
    assert "llgId" in log
    assert "llgName" in log
    assert "llgSucceed" in log
    assert "llgMessage" in log
    assert "llgIpAddress" in log
    assert "account" in log
    assert "createTime" in log

    assert log["llgId"]
    assert log["llgName"] in ["登录日志", "退出日志"]
    assert log["llgSucceed"] in ["成功", "失败"]
    assert log["llgMessage"]
    assert log["llgIpAddress"]
    assert log["createTime"]


@pytest.mark.smoke
@pytest.mark.log
def test_query_login_log_page_success(admin_client):
    """
    用例：管理员查询登录日志分页列表成功。
    目的：验证登录日志列表接口可用。
    """
    params = {
        "userId": "",
        "userName": "",
        "llgName": "",
        "pageNo": 1,
        "pageSize": 20
    }

    resp = admin_client.get(LOGIN_LOG_PAGE_API, params=params)

    print("status_code:", resp.status_code)
    print("response_text:", resp.text)

    assert resp.status_code == 200

    body = resp.json()
    assert_login_log_page_structure(body)

    data = body["data"]
    assert data["pageNo"] == 1
    assert data["pageSize"] == 20
    assert data["totalRows"] >= 1
    assert len(data["rows"]) >= 1

    for log in data["rows"]:
        assert_login_log_field_structure(log)


@pytest.mark.log
def test_login_log_contains_admin_success_record(admin_client):
    """
    用例：登录日志中包含 admin 登录成功记录。
    目的：验证登录成功操作被审计记录。
    """
    params = {
        "userId": "",
        "userName": "",
        "llgName": "登录日志",
        "pageNo": 1,
        "pageSize": 20
    }

    resp = admin_client.get(LOGIN_LOG_PAGE_API, params=params)

    assert resp.status_code == 200

    body = resp.json()
    assert_login_log_page_structure(body)

    rows = body["data"]["rows"]

    assert any(
        log.get("account") == "admin"
        and log.get("llgName") == "登录日志"
        and log.get("llgSucceed") == "成功"
        for log in rows
    )


@pytest.mark.log
def test_login_log_contains_failed_record(admin_client, config):
    """
    用例：错误密码登录后，登录日志中应存在失败记录。
    目的：验证登录失败操作被审计记录。
    """
    # 先主动制造一次登录失败
    fail_payload = build_login_payload(
        config["admin"]["username"],
        "wrong_password"
    )

    fail_resp = admin_client.post(LOGIN_API, json=fail_payload)

    # 当前系统错误密码返回 HTTP 500，但响应体 success=false
    assert fail_resp.status_code in [200, 400, 401, 500]

    params = {
        "userId": "",
        "userName": "",
        "llgName": "登录日志",
        "pageNo": 1,
        "pageSize": 20
    }

    log_resp = admin_client.get(LOGIN_LOG_PAGE_API, params=params)

    assert log_resp.status_code == 200

    body = log_resp.json()
    assert_login_log_page_structure(body)

    rows = body["data"]["rows"]

    assert any(
        log.get("account") == "admin"
        and log.get("llgName") == "登录日志"
        and log.get("llgSucceed") == "失败"
        for log in rows
    )


@pytest.mark.log
def test_query_login_log_with_page_size_one(admin_client):
    """
    用例：pageSize=1 查询登录日志。
    目的：验证登录日志分页参数生效。
    """
    params = {
        "userId": "",
        "userName": "",
        "llgName": "",
        "pageNo": 1,
        "pageSize": 1
    }

    resp = admin_client.get(LOGIN_LOG_PAGE_API, params=params)

    assert resp.status_code == 200

    body = resp.json()
    assert_login_log_page_structure(body)

    data = body["data"]
    assert data["pageNo"] == 1
    assert data["pageSize"] == 1
    assert len(data["rows"]) <= 1


@pytest.mark.log
def test_query_login_log_with_type_filter(admin_client):
    """
    用例：按日志类型查询登录日志。
    目的：验证 llgName 查询条件可用。
    """
    params = {
        "userId": "",
        "userName": "",
        "llgName": "退出日志",
        "pageNo": 1,
        "pageSize": 20
    }

    resp = admin_client.get(LOGIN_LOG_PAGE_API, params=params)

    assert resp.status_code == 200

    body = resp.json()
    assert_login_log_page_structure(body)

    rows = body["data"]["rows"]

    for log in rows:
        assert log["llgName"] == "退出日志"


@pytest.mark.log
def test_query_login_log_without_token_should_fail():
    """
    用例：未携带 token 查询登录日志失败。
    目的：验证日志接口需要登录认证。
    """
    no_token_client = ApiClient()
    no_token_client.clear_token()

    params = {
        "userId": "",
        "userName": "",
        "llgName": "",
        "pageNo": 1,
        "pageSize": 20
    }

    resp = no_token_client.get(LOGIN_LOG_PAGE_API, params=params)

    print("status_code:", resp.status_code)
    print("response_text:", resp.text)

    body = resp.json()

    assert body["success"] is False
    assert body["code"] != "00000"


@pytest.mark.log
@pytest.mark.db
def test_login_success_log_exists_in_db(admin_client, db):
    db_log = db.query_one(
        """
        SELECT llg_id, llg_name, llg_succeed, llg_message, account, create_time
        FROM sys_login_log
        WHERE account = %s
          AND llg_name = %s
          AND llg_succeed = %s
        ORDER BY create_time DESC
        LIMIT 1
        """,
        ("admin", "登录日志", "成功")
    )

    print("db_login_success_log:", db_log)

    assert db_log is not None
    assert db_log["account"] == "admin"
    assert db_log["llg_name"] == "登录日志"
    assert db_log["llg_succeed"] == "成功"
    assert "登录成功" in db_log["llg_message"]
    assert db_log["create_time"] is not None


@pytest.mark.log
@pytest.mark.db
def test_login_failed_log_exists_in_db(admin_client, config, db):
    payload = build_login_payload(
        config["admin"]["username"],
        "wrong_password"
    )

    resp = admin_client.post(LOGIN_API, json=payload)

    print("failed_login_status_code:", resp.status_code)
    print("failed_login_response:", resp.text)

    assert resp.status_code in [200, 400, 401, 500]

    db_log = db.query_one(
        """
        SELECT llg_id, llg_name, llg_succeed, llg_message, account, create_time
        FROM sys_login_log
        WHERE account = %s
          AND llg_name = %s
          AND llg_succeed = %s
        ORDER BY create_time DESC
        LIMIT 1
        """,
        ("admin", "登录日志", "失败")
    )

    print("db_login_failed_log:", db_log)

    assert db_log is not None
    assert db_log["account"] == "admin"
    assert db_log["llg_name"] == "登录日志"
    assert db_log["llg_succeed"] == "失败"
    assert "登录失败" in db_log["llg_message"]
    assert db_log["create_time"] is not None