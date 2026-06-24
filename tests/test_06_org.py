import pytest

from utils.api_client import ApiClient, load_config


LOGIN_API = "/api/loginApi"
ORG_TREE_API = "/api/common/org/tree"
ORG_PAGE_API = "/api/hrOrganization/page"
ORG_DETAIL_API = "/api/hrOrganization/detail"
ORG_ADD_API = "/api/hrOrganization/add"
ORG_EDIT_API = "/api/hrOrganization/edit"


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


def flatten_org_tree(org_list):
    result = []

    if not org_list:
        return result

    for org in org_list:
        result.append(org)
        children = org.get("children") or []
        result.extend(flatten_org_tree(children))

    return result

def find_org_by_name(admin_client, org_name: str):
    """从组织树中按名称查找组织节点。"""
    payload = {
        "searchText": ""
    }

    resp = admin_client.post(ORG_TREE_API, json=payload)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    org_tree_list = body["data"]["orgTreeList"]
    all_orgs = flatten_org_tree(org_tree_list)

    for org in all_orgs:
        if org.get("orgName") == org_name:
            return org

    return None

@pytest.mark.org
def test_query_org_page_success(admin_client):
    """
    用例：查询组织分页成功。
    目的：验证组织架构分页接口可正常返回组织数据。
    """
    params = {
        "searchText": "",
        "pageNo": 1,
        "pageSize": 20
    }

    resp = admin_client.get(ORG_PAGE_API, params=params)

    print("org_page_status_code:", resp.status_code)
    print("org_page_response_text:", resp.text)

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
    assert data["totalRows"] >= 1

@pytest.mark.org
def test_org_detail_success(admin_client):
    """
    用例：查询组织详情成功。
    目的：验证可从组织树中提取 orgId，并通过详情接口查询组织详情。
    """
    org = find_org_by_name(admin_client, "南京公司")

    if org is None:
        org = find_org_by_name(admin_client, "综合管理部")

    assert org is not None
    assert org.get("orgId")

    org_id = org["orgId"]

    resp = admin_client.get(ORG_DETAIL_API, params={
        "orgId": org_id
    })

    print("org_detail_status_code:", resp.status_code)
    print("org_detail_response_text:", resp.text)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    data = body["data"]
    assert data is not None

    assert "orgName" in data
    assert data["orgName"] == org["orgName"]



def assert_org_field_structure(org: dict):
    assert "orgId" in org
    assert "orgParentId" in org
    assert "orgName" in org
    assert "orgType" in org
    assert "children" in org
    assert "nodeId" in org
    assert "nodeParentId" in org
    assert "haveSubOrgFlag" in org

    assert org["orgId"]
    assert org["orgName"]
    assert org["nodeId"] == org["orgId"]
    assert isinstance(org["children"], list)


@pytest.mark.smoke
@pytest.mark.org
def test_query_org_tree_success(admin_client):
    payload = {
        "searchText": ""
    }

    resp = admin_client.post(ORG_TREE_API, json=payload)

    print("status_code:", resp.status_code)
    print("response_text:", resp.text)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    data = body["data"]
    assert data is not None
    assert "orgTreeList" in data
    assert "expandOrgIdList" in data

    org_tree_list = data["orgTreeList"]
    assert isinstance(org_tree_list, list)
    assert len(org_tree_list) >= 1

@pytest.mark.org
def test_add_org_without_add_org_permission_should_fail(normal_client):
    """
    用例：普通用户无 ADD_ORG 权限新增组织失败。
    目的：验证组织新增接口不仅要求登录，还要求具备 ADD_ORG 权限码。
    """
    payload = {
        "orgName": "无权限新增组织测试",
        "orgParentId": "1674672546647220226",
        "orgType": 2,
        "orgSort": 999,
        "statusFlag": 1
    }

    resp = normal_client.post(ORG_ADD_API, json=payload)

    print("no_permission_status_code:", resp.status_code)
    print("no_permission_response_text:", resp.text)

    body = resp.json()

    assert body["success"] is False
    assert body["code"] != "00000"

    if body.get("code") == "B0309":
        assert "权限校验失败" in body.get("message", "")


@pytest.mark.org
def test_query_org_tree_with_search_text(admin_client):
    """
    用例：按关键字查询组织树成功。
    目的：验证组织树 searchText 查询条件可用。
    """
    payload = {
        "searchText": "南京"
    }

    resp = admin_client.post(ORG_TREE_API, json=payload)

    print("search_org_status_code:", resp.status_code)
    print("search_org_response_text:", resp.text)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    org_tree_list = body["data"]["orgTreeList"]
    all_orgs = flatten_org_tree(org_tree_list)

    org_names = [org["orgName"] for org in all_orgs]

    assert any("南京" in name for name in org_names)

@pytest.mark.org
def test_org_tree_field_structure(admin_client):
    payload = {
        "searchText": ""
    }

    resp = admin_client.post(ORG_TREE_API, json=payload)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    org_tree_list = body["data"]["orgTreeList"]
    all_orgs = flatten_org_tree(org_tree_list)

    assert len(all_orgs) >= 1

    for org in all_orgs:
        assert_org_field_structure(org)


@pytest.mark.org
def test_org_tree_contains_company_node(admin_client):
    payload = {
        "searchText": ""
    }

    resp = admin_client.post(ORG_TREE_API, json=payload)

    assert resp.status_code == 200

    body = resp.json()
    assert_success_response(body)

    org_tree_list = body["data"]["orgTreeList"]
    all_orgs = flatten_org_tree(org_tree_list)

    org_names = [org["orgName"] for org in all_orgs]

    assert "北京公司" in org_names or "南京公司" in org_names


@pytest.mark.org
def test_query_org_tree_without_token_should_fail():
    no_token_client = ApiClient()
    no_token_client.clear_token()

    payload = {
        "searchText": ""
    }

    resp = no_token_client.post(ORG_TREE_API, json=payload)

    print("status_code:", resp.status_code)
    print("response_text:", resp.text)

    body = resp.json()

    assert body["success"] is False
    assert body["code"] != "00000"