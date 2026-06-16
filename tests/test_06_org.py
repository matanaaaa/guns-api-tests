import pytest

from utils.api_client import ApiClient, load_config


LOGIN_API = "/api/loginApi"
ORG_TREE_API = "/api/common/org/tree"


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