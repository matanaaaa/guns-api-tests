import pytest
import time

from utils.api_client import ApiClient, load_config
from utils.db_client import DbClient


LOGIN_API = "/api/loginApi"
USER_PAGE_API = "/api/sysUser/page"
USER_ADD_API = "/api/sysUser/add"
USER_DETAIL_API = "/api/sysUser/detail"
USER_EDIT_API = "/api/sysUser/edit"
USER_UPDATE_STATUS_API = "/api/sysUser/updateStatus"
USER_BIND_ROLES_API = "/api/sysUser/bindRoles"
USER_RESET_PASSWORD_API = "/api/sysUser/resetPassword"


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


def assert_user_page_structure(body: dict):
    """校验用户分页接口基础结构。"""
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


def assert_user_field_structure(user: dict):
    """校验单个用户对象字段结构。"""
    assert "userId" in user
    assert "realName" in user
    assert "account" in user
    assert "statusFlag" in user
    assert "statusFlagWrapper" in user
    assert "userOrgDTO" in user

    assert user["userId"]
    assert user["account"]
    assert user["realName"]
    assert user["statusFlag"] in [1, 2]
    assert user["statusFlagWrapper"] in ["启用", "禁用"]

    org = user["userOrgDTO"]
    assert org is not None
    assert "companyName" in org
    assert "deptName" in org
    assert "positionName" in org

def build_add_user_payload(account: str):
    """
    构造新增用户请求体。
    使用系统已有的组织/职位数据，避免 orgId、positionId 缺失导致新增失败。
    """
    return {
        "account": account,
        "password": "123456",
        "realName": "自动化测试用户",
        "sex": "M",
        "statusFlag": 1,
        "superAdminFlag": "N",
        "userSort": 1001,
        "userCertificateList": [],
        "userOrgList": [
            {
                "userId": None,
                "orgId": "1674675494710255617",
                "orgName": "综合管理部",
                "companyId": "1674672546647220226",
                "companyName": "南京公司",
                "deptId": "1674675494710255617",
                "deptName": "综合管理部",
                "positionId": "1671418731163627522",
                "positionName": "员工",
                "mainFlag": "Y",
                "statusFlag": 1
            }
        ]
    }

def query_user_by_account(admin_client, account: str):
    """通过用户分页接口按账号查询用户。"""
    params = {
        "orgIdCondition": "",
        "searchText": account,
        "pageNo": 1,
        "pageSize": 20
    }

    resp = admin_client.get(USER_PAGE_API, params=params)
    assert resp.status_code == 200

    body = resp.json()
    assert_user_page_structure(body)

    rows = body["data"]["rows"]
    for user in rows:
        if user.get("account") == account:
            return user

    return None


def create_test_user(admin_client, db=None, account_prefix="test_user"):
    """新增测试用户，并返回 account 和 user_id。"""
    account = f"{account_prefix}_{int(time.time())}"
    payload = build_add_user_payload(account)

    resp = admin_client.post(USER_ADD_API, json=payload)

    print("create_user_status_code:", resp.status_code)
    print("create_user_response_text:", resp.text)

    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert body["code"] == "00000"

    user = query_user_by_account(admin_client, account)
    assert user is not None

    user_id = user["userId"]

    if db is not None:
        db_user = db.query_one(
            """
            SELECT user_id, account, real_name, status_flag, del_flag
            FROM sys_user
            WHERE account = %s
            """,
            (account,)
        )
        assert db_user is not None
        assert db_user["account"] == account

    return account, user_id, user

@pytest.mark.user
def test_add_user_empty_account_should_fail(admin_client):
    payload = build_add_user_payload("")
    resp = admin_client.post(USER_ADD_API, json=payload)

    print("status_code:", resp.status_code)
    print("response_text:", resp.text)

    body = resp.json()

    assert body["success"] is False
    assert body["code"] != "00000"


@pytest.mark.user
def test_add_user_empty_password_should_fail(admin_client):
    account = "test_empty_pwd_auto"

    payload = build_add_user_payload(account)
    payload["password"] = ""

    resp = admin_client.post(USER_ADD_API, json=payload)

    print("status_code:", resp.status_code)
    print("response_text:", resp.text)

    body = resp.json()

    assert body["success"] is False
    assert body["code"] != "00000"


@pytest.mark.user
def test_add_user_empty_org_list_should_fail(admin_client):
    account = "test_empty_org_auto"

    payload = build_add_user_payload(account)
    payload["userOrgList"] = []

    resp = admin_client.post(USER_ADD_API, json=payload)

    print("status_code:", resp.status_code)
    print("response_text:", resp.text)

    body = resp.json()

    assert body["success"] is False
    assert body["code"] != "00000"

@pytest.mark.smoke
@pytest.mark.user
def test_query_user_page_success(admin_client):
    """管理员查询用户分页列表成功。"""
    params = {
        "orgIdCondition": "",
        "searchText": "",
        "pageNo": 1,
        "pageSize": 20
    }

    resp = admin_client.get(USER_PAGE_API, params=params)

    assert resp.status_code == 200

    body = resp.json()
    assert_user_page_structure(body)

    data = body["data"]

    assert data["pageNo"] == 1
    assert data["pageSize"] == 20
    assert data["totalRows"] >= 1
    assert len(data["rows"]) >= 1

    for user in data["rows"]:
        assert_user_field_structure(user)


@pytest.mark.user
def test_query_user_page_contains_admin(admin_client):
    """用户列表中应包含管理员账号 admin。"""
    params = {
        "orgIdCondition": "",
        "searchText": "",
        "pageNo": 1,
        "pageSize": 20
    }

    resp = admin_client.get(USER_PAGE_API, params=params)

    assert resp.status_code == 200

    body = resp.json()
    assert_user_page_structure(body)

    rows = body["data"]["rows"]
    accounts = [user["account"] for user in rows]

    assert "admin" in accounts


@pytest.mark.user
def test_query_user_page_with_search_admin(admin_client):
    """按关键字 admin 查询用户。"""
    params = {
        "orgIdCondition": "",
        "searchText": "admin",
        "pageNo": 1,
        "pageSize": 20
    }

    resp = admin_client.get(USER_PAGE_API, params=params)

    assert resp.status_code == 200

    body = resp.json()
    assert_user_page_structure(body)

    rows = body["data"]["rows"]
    assert len(rows) >= 1

    for user in rows:
        assert "admin" in user["account"] or "admin" in str(user.get("realName", ""))


@pytest.mark.user
def test_query_user_page_with_search_zhangsan(admin_client):
    """按关键字 zhangsan 查询用户。"""
    params = {
        "orgIdCondition": "",
        "searchText": "zhangsan",
        "pageNo": 1,
        "pageSize": 20
    }

    resp = admin_client.get(USER_PAGE_API, params=params)

    assert resp.status_code == 200

    body = resp.json()
    assert_user_page_structure(body)

    rows = body["data"]["rows"]
    assert len(rows) >= 1

    accounts = [user["account"] for user in rows]
    assert "zhangsan" in accounts


@pytest.mark.user
def test_query_user_page_with_page_size_one(admin_client):
    """pageSize=1 时，每页最多返回 1 条数据。"""
    params = {
        "orgIdCondition": "",
        "searchText": "",
        "pageNo": 1,
        "pageSize": 1
    }

    resp = admin_client.get(USER_PAGE_API, params=params)

    assert resp.status_code == 200

    body = resp.json()
    assert_user_page_structure(body)

    data = body["data"]
    assert data["pageNo"] == 1
    assert data["pageSize"] == 1
    assert len(data["rows"]) <= 1


@pytest.mark.user
def test_query_user_page_with_large_page_no(admin_client):
    """超大页码查询时，应返回空列表或无数据页。"""
    params = {
        "orgIdCondition": "",
        "searchText": "",
        "pageNo": 9999,
        "pageSize": 20
    }

    resp = admin_client.get(USER_PAGE_API, params=params)

    assert resp.status_code == 200

    body = resp.json()
    assert_user_page_structure(body)

    data = body["data"]
    assert data["pageNo"] == 9999
    assert isinstance(data["rows"], list)
    assert len(data["rows"]) == 0


@pytest.mark.user
def test_query_user_page_without_token_should_fail():
    """未携带 token 查询用户列表失败。"""
    no_token_client = ApiClient()
    no_token_client.clear_token()

    params = {
        "orgIdCondition": "",
        "searchText": "",
        "pageNo": 1,
        "pageSize": 20
    }

    resp = no_token_client.get(USER_PAGE_API, params=params)

    print("status_code:", resp.status_code)
    print("response_text:", resp.text)

    body = resp.json()

    assert body["success"] is False
    assert body["code"] != "00000"

@pytest.mark.user
def test_add_user_success_and_query(admin_client, db):
    """
    用例：新增用户成功，并通过用户列表查询校验。
    目的：验证用户新增接口可用，且新增后数据能在分页列表中查询到。
    """
    account = f"test_auto_{int(time.time())}"
    payload = build_add_user_payload(account)

    add_resp = admin_client.post(USER_ADD_API, json=payload)

    print("add_status_code:", add_resp.status_code)
    print("add_response_text:", add_resp.text)

    assert add_resp.status_code == 200

    add_body = add_resp.json()
    assert add_body["success"] is True
    assert add_body["code"] == "00000"
    assert add_body["message"] == "请求成功"

    query_params = {
        "orgIdCondition": "",
        "searchText": account,
        "pageNo": 1,
        "pageSize": 20
    }

    query_resp = admin_client.get(USER_PAGE_API, params=query_params)

    assert query_resp.status_code == 200

    query_body = query_resp.json()
    assert_user_page_structure(query_body)

    rows = query_body["data"]["rows"]
    accounts = [user["account"] for user in rows]

    assert account in accounts

    db_user = db.query_one(
        """
        SELECT user_id, account, real_name, sex, status_flag, del_flag
        FROM sys_user
        WHERE account = %s
        """,
        (account,)
    )

    print("db_user:", db_user)

    assert db_user is not None
    assert db_user["account"] == account
    assert db_user["real_name"] == "自动化测试用户"
    assert db_user["sex"] == "M"
    assert db_user["status_flag"] == 1
    assert db_user["del_flag"] == "N"

@pytest.mark.user
def test_add_duplicate_user_should_fail(admin_client):
    """
    用例：重复账号新增失败。
    目的：验证系统不允许创建重复账号。
    """
    account = f"test_dup_{int(time.time())}"
    payload = build_add_user_payload(account)

    first_resp = admin_client.post(USER_ADD_API, json=payload)

    print("first_add_status_code:", first_resp.status_code)
    print("first_add_response_text:", first_resp.text)

    assert first_resp.status_code == 200
    first_body = first_resp.json()
    assert first_body["success"] is True
    assert first_body["code"] == "00000"

    second_resp = admin_client.post(USER_ADD_API, json=payload)

    print("second_add_status_code:", second_resp.status_code)
    print("second_add_response_text:", second_resp.text)

    second_body = second_resp.json()

    assert second_body["success"] is False
    assert second_body["code"] != "00000"
    assert "账号" in second_body["message"] or "重复" in second_body["message"] or "存在" in second_body["message"]


@pytest.mark.user
@pytest.mark.db
def test_add_user_empty_org_list_should_not_insert_dirty_data(admin_client, db):
    account = "test_dirty_org_auto"

    payload = build_add_user_payload(account)
    payload["userOrgList"] = []

    resp = admin_client.post(USER_ADD_API, json=payload)

    print("status_code:", resp.status_code)
    print("response_text:", resp.text)

    body = resp.json()

    assert body["success"] is False
    assert body["code"] != "00000"

    db_user = db.query_one(
        """
        SELECT user_id, account, real_name, status_flag, del_flag
        FROM sys_user
        WHERE account = %s
        """,
        (account,)
    )

    print("dirty_db_user:", db_user)

    assert db_user is None

@pytest.mark.user
def test_user_detail_success(admin_client, db):
    """
    用例：查看用户详情成功。
    目的：验证新增用户后，可通过详情接口查询到用户基础信息。
    """
    account, user_id, _ = create_test_user(admin_client, db, "test_detail")

    resp = admin_client.get(USER_DETAIL_API, params={
        "userId": user_id
    })

    print("detail_status_code:", resp.status_code)
    print("detail_response_text:", resp.text)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    data = body["data"]
    assert data is not None
    assert data["userId"] == user_id
    assert data["account"] == account
    assert data["realName"] == "自动化测试用户"


@pytest.mark.user
@pytest.mark.db
def test_edit_user_success_and_db_check(admin_client, db):
    """
    用例：编辑用户信息成功，并通过详情接口和 MySQL 回查校验。
    目的：验证用户编辑接口可用，且接口查询结果与数据库状态一致。
    """
    account, user_id, _ = create_test_user(admin_client, db, "test_edit")

    new_real_name = "自动化编辑用户"

    payload = build_add_user_payload(account)
    payload["userId"] = user_id
    payload["realName"] = new_real_name

    # 编辑接口中 userOrgList 里最好也带上 userId
    for org in payload.get("userOrgList", []):
        org["userId"] = user_id

    resp = admin_client.post(USER_EDIT_API, json=payload)

    print("edit_status_code:", resp.status_code)
    print("edit_response_text:", resp.text)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    detail_resp = admin_client.get(USER_DETAIL_API, params={
        "userId": user_id
    })

    detail_body = detail_resp.json()
    assert_success_response(detail_body)

    detail_data = detail_body["data"]
    assert detail_data["userId"] == user_id
    assert detail_data["realName"] == new_real_name

    db_user = db.query_one(
        """
        SELECT user_id, account, real_name, status_flag, del_flag
        FROM sys_user
        WHERE user_id = %s
        """,
        (user_id,)
    )

    print("edited_db_user:", db_user)

    assert db_user is not None
    assert db_user["account"] == account
    assert db_user["real_name"] == new_real_name
    assert db_user["del_flag"] == "N"


@pytest.mark.user
def test_disable_user_then_login_fail_and_enable_back(admin_client, config, db):
    """
    用例：禁用用户后登录失败，并恢复启用。
    目的：验证用户状态变更接口生效，且禁用状态会影响登录行为。
    """
    account, user_id, _ = create_test_user(admin_client, db, "test_status")

    disable_payload = {
        "userId": user_id,
        "statusFlag": 2
    }

    disable_resp = admin_client.post(USER_UPDATE_STATUS_API, json=disable_payload)

    print("disable_status_code:", disable_resp.status_code)
    print("disable_response_text:", disable_resp.text)

    assert disable_resp.status_code == 200
    disable_body = disable_resp.json()
    assert_success_response(disable_body)

    # 禁用后尝试登录该用户
    login_payload = build_login_payload(account, "123456")
    login_client = ApiClient()
    login_resp = login_client.post(LOGIN_API, json=login_payload)

    print("disabled_login_status_code:", login_resp.status_code)
    print("disabled_login_response_text:", login_resp.text)

    login_body = login_resp.json()
    token = (login_body.get("data") or {}).get("token")

    assert token is None
    assert login_body.get("success") is False or login_body.get("code") != "00000"

    # 恢复启用，避免影响后续用例
    enable_payload = {
        "userId": user_id,
        "statusFlag": 1
    }

    enable_resp = admin_client.post(USER_UPDATE_STATUS_API, json=enable_payload)

    print("enable_status_code:", enable_resp.status_code)
    print("enable_response_text:", enable_resp.text)

    assert enable_resp.status_code == 200
    enable_body = enable_resp.json()
    assert_success_response(enable_body)


@pytest.mark.user
def test_bind_user_roles_success(admin_client, config, db):
    """
    用例：绑定用户角色成功。
    目的：验证用户角色绑定接口可用。
    """
    account, user_id, _ = create_test_user(admin_client, db, "test_bind_role")

    role_id = config.get("role", {}).get("normal_role_id")
    assert role_id is not None, "请在配置文件中配置 role.normal_role_id"

    payload = {
        "userId": user_id,
        "roleIdList": [role_id]
    }

    resp = admin_client.post(USER_BIND_ROLES_API, json=payload)

    print("bind_roles_status_code:", resp.status_code)
    print("bind_roles_response_text:", resp.text)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

@pytest.fixture(scope="module")
def normal_client(config):
    normal_client = ApiClient()
    payload = build_login_payload(
        config["normal_user"]["username"],
        config["normal_user"]["password"]
    )
    resp = normal_client.post(LOGIN_API, json=payload)
    body = resp.json()
    normal_client.set_token(body["data"]["token"])
    return normal_client

@pytest.mark.user
def test_add_user_without_add_user_permission_should_fail(normal_client):
    payload = build_add_user_payload(f"test_no_perm_{int(time.time())}")

    resp = normal_client.post(USER_ADD_API, json=payload)

    print("no_permission_status_code:", resp.status_code)
    print("no_permission_response_text:", resp.text)

    body = resp.json()

    assert body["success"] is False
    assert body["code"] != "00000"