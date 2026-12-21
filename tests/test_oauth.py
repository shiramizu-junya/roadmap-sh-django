"""Keycloak でログインする（OAuth）のテスト。

- 第1回: ログインを押すと Keycloak へ送られ、戻ってきた code を受け取れる
- 第2回: code を身分証に引き換え、Django のセッションでログインする

Keycloak とのやり取り（post_form）は、テストでは本物の Keycloak を呼ばずに、にせものに差し替える。
"""

from io import BytesIO
from typing import Any
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import pytest
from django.test import Client
from ninja.testing import TestClient

from accounts import oauth
from accounts.models import Profile, User
from config.api import api

client = TestClient(api)

CALLBACK = "/api/auth/oauth/callback?code=abc123"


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


def fake_keycloak(
    monkeypatch: pytest.MonkeyPatch, introspection: dict[str, Any]
) -> list[tuple[str, dict[str, str]]]:
    """post_form を、決まった返事をするにせの Keycloak に差し替える。呼ばれた記録を返す。"""
    calls: list[tuple[str, dict[str, str]]] = []

    def fake_post_form(url: str, data: dict[str, str]) -> dict[str, Any]:
        calls.append((url, data))
        if url.endswith("/token"):
            return {"access_token": "access-xyz", "token_type": "Bearer"}
        return introspection

    monkeypatch.setattr(oauth, "post_form", fake_post_form)
    return calls


@pytest.mark.django_db
def test_callback_exchanges_code_for_token(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = fake_keycloak(monkeypatch, {"active": True, "username": "kc-hanako"})

    Client().get(CALLBACK)

    # 1回目: 引換券（code）を身分証に引き換える。アプリの名前と合言葉も一緒に見せる
    url, data = calls[0]
    assert url == f"{oauth.KEYCLOAK_URL}/token"
    assert data == {
        "grant_type": "authorization_code",
        "code": "abc123",
        "redirect_uri": "http://localhost:5173/api/auth/oauth/callback",
        "client_id": "django-app",
        "client_secret": oauth.CLIENT_SECRET,
    }
    # 2回目: もらった身分証を見せて、だれのものか聞く
    url, data = calls[1]
    assert url == f"{oauth.KEYCLOAK_URL}/token/introspect"
    assert data["token"] == "access-xyz"


@pytest.mark.django_db
def test_callback_logs_in_with_session(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_keycloak(monkeypatch, {"active": True, "username": "kc-hanako"})
    browser = Client()

    res = browser.get(CALLBACK)

    assert res.status_code == 302
    assert res["Location"] == "/login?oauth=loggedin"
    # 初めての人なので、Django の User とプロフィールができる。合言葉では入れない
    user = User.objects.get(username="kc-hanako")
    assert not user.has_usable_password()
    assert Profile.objects.filter(user=user).exists()
    # セッションの Cookie が出ていて、それで「いまだれか」が分かる
    assert "sessionid" in res.cookies
    assert browser.get("/api/auth/oauth/me").json() == {"username": "kc-hanako"}


@pytest.mark.django_db
def test_callback_with_inactive_token_does_not_log_in(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_keycloak(monkeypatch, {"active": False})
    browser = Client()

    res = browser.get(CALLBACK)

    assert res["Location"] == "/login?oauth=failed"
    assert browser.get("/api/auth/oauth/me").status_code == 401


@pytest.mark.django_db
def test_callback_refused_by_keycloak_does_not_log_in(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(url: str, data: dict[str, str]) -> dict[str, Any]:
        # 使用済みの引換券を持って行ったときの、Keycloak の返事
        body = BytesIO(b'{"error":"invalid_grant","error_description":"Code not valid"}')
        raise HTTPError(url, 400, "Bad Request", {}, body)  # type: ignore[arg-type]

    monkeypatch.setattr(oauth, "post_form", refuse)
    browser = Client()

    res = browser.get(CALLBACK)

    assert res["Location"] == "/login?oauth=failed"
    assert browser.get("/api/auth/oauth/me").status_code == 401
