import requests
import yaml
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]


def load_config():
    config_path = BASE_DIR / "config" / "settings.yaml"
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


class ApiClient:
    def __init__(self):
        self.config = load_config()
        self.base_url = self.config["base_url"].rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(self.config.get("headers", {}))

    def post(self, path, json=None, headers=None):
        return self.session.post(self.base_url + path, json=json, headers=headers)

    def get(self, path, params=None, headers=None):
        return self.session.get(self.base_url + path, params=params, headers=headers)

    def put(self, path, json=None, headers=None):
        return self.session.put(self.base_url + path, json=json, headers=headers)

    def delete(self, path, json=None, headers=None):
        return self.session.delete(self.base_url + path, json=json, headers=headers)

    def set_token(self, token: str):
        self.session.headers.update({"authorization": token})

    def clear_token(self):
        self.session.headers.pop("authorization", None)