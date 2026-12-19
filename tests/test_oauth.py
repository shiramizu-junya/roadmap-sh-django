"""Keycloak でログインする（OAuth）のテスト。

- 第1回: ログインを押すと Keycloak へ送られ、戻ってきた code を受け取れる
"""

from urllib.parse import parse_qs, urlsplit

from ninja.testing import TestClient

from config.api import api

client = TestClient(api)


def test_login_redirects_to_keycloak_authorize_endpoint() -> None:
    res = client.get("/auth/oauth/login")

    assert res.status_code == 302
    url = urlsplit(res["Location"])
    # 行き先は、Keycloak の「ログイン画面の窓口」
    assert f"{url.scheme}://{url.netloc}{url.path}" == (
        "http://localhost:8080/realms/roadmap/protocol/openid-connect/auth"
    )
    # 窓口に渡すのは3つだけ。合言葉（password）は、このアプリから送らない
    assert parse_qs(url.query) == {
        "response_type": ["code"],
        "client_id": ["django-app"],
        "redirect_uri": ["http://localhost:5173/api/auth/oauth/callback"],
    }


def test_callback_receives_code_and_goes_back_to_screen() -> None:
    res = client.get("/auth/oauth/callback?code=abc123")

    assert res.status_code == 302
    assert res["Location"] == "/login?oauth=received"
