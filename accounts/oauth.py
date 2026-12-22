"""Keycloak でログインする（OAuth 2.0 の認可コードフロー）。

登場人物:
- 利用者（リソースオーナー）: ブラウザの前にいる人。合言葉は Keycloak の画面にだけ打つ
- このアプリ（クライアント）: Django。Keycloak に「この人を確かめて」と頼む
- Keycloak（認可サーバー）: 合言葉を確かめて、引換券（code）を出す
"""

import json
import logging
import os
import secrets
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.contrib import auth
from django.http import HttpRequest, HttpResponseRedirect
from ninja import Router, Schema
from ninja.security import django_auth

from .models import Profile, User

# Keycloak とのやり取りを、runserver の画面に出す（config/settings.py の LOGGING）
logger = logging.getLogger(__name__)

# Keycloak でログインする API 一式。URL の頭（/auth/oauth）は config/api.py で決める
router = Router()

# Keycloak の窓口の住所（realm「roadmap」の入り口）。/auth を付けると、ログイン画面の窓口になる
KEYCLOAK_URL = "http://localhost:8080/realms/roadmap/protocol/openid-connect"

# Keycloak に登録した、このアプリの名前（keycloak/realm.json の clientId）
CLIENT_ID = "django-app"

# Keycloak に登録した、このアプリの合言葉（keycloak/realm.json の secret）。
# Keycloak と、このアプリ（サーバー）だけが知っている。ブラウザには渡さない。
# 本番ではコードに書かず、環境変数で渡す。手元の練習用だけ、既定値を置く
CLIENT_SECRET = os.environ.get("KEYCLOAK_CLIENT_SECRET", "django-secret")

# ログインが終わったら、Keycloak がブラウザを戻す先。画面（5173）を通って、下の callback に届く
REDIRECT_URI = "http://localhost:5173/api/auth/oauth/callback"


@router.get("/login")
def oauth_login(request: HttpRequest) -> HttpResponseRedirect:
    """ブラウザを、Keycloak のログイン画面へ送る（認可リクエスト）。"""
    # 行きの番号（state）。推測できない乱数を作り、このブラウザのセッションに控えておく
    state = secrets.token_urlsafe(16)
    request.session["oauth_state"] = state
    params: dict[str, str] = {
        "response_type": "code",  # 「終わったら、引換券（code）をください」
        "client_id": CLIENT_ID,  # 頼んでいるのは、どのアプリか
        "redirect_uri": REDIRECT_URI,  # 終わったら、ブラウザをどこへ戻すか
        "state": state,  # 「戻すとき、この番号もそのまま付けて返して」
    }
    return HttpResponseRedirect(f"{KEYCLOAK_URL}/auth?{urlencode(params)}")


def post_form(url: str, data: dict[str, str]) -> dict[str, Any]:
    """Keycloak に直接 POST して、返ってきた JSON を辞書にする。

    サーバーどうしのやり取りで、ブラウザは通らない。
    Keycloak が 400 や 401 を返したら、HTTPError を投げる。
    """
    request = Request(url, data=urlencode(data).encode(), method="POST")
    logger.info("→ Keycloak へ POST %s", url.removeprefix(KEYCLOAK_URL))
    with urlopen(request, timeout=5) as response:
        body: dict[str, Any] = json.load(response)
    logger.info("← Keycloak から %s（%s）", response.status, ", ".join(body))
    return body


def user_from_keycloak(username: str) -> User:
    """Keycloak の利用者名に当たる、Django の User を返す。初めての人なら作る。"""
    user, created = User.objects.get_or_create(username=username)
    if created:
        # 合言葉は Keycloak だけが持つ。Django では、合言葉ではログインさせない
        user.set_unusable_password()
        user.save()
        Profile.objects.create(user=user)  # 登録（/auth/register）と同じく、空のプロフィールも作る
    return user


@router.get("/callback")
def oauth_callback(request: HttpRequest, code: str, state: str = "") -> HttpResponseRedirect:
    """Keycloak から戻ってきたブラウザを受け取り、code を身分証に引き換えて、ログインさせる。"""
    # (4') 帰りの番号が、このブラウザの行きの番号と同じか。違えば、ほかの人が始めたログイン
    expected = request.session.pop("oauth_state", None)  # 控えは1回使ったら消す
    if state != expected:
        return HttpResponseRedirect("/login?oauth=state_mismatch")

    try:
        # (5) 引換券（code）を、身分証（アクセストークン）に引き換える
        token = post_form(
            f"{KEYCLOAK_URL}/token",
            {
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": REDIRECT_URI,
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
            },
        )
        # (6) 身分証を Keycloak に見せて、有効か・だれのものかを聞く（イントロスペクション）
        info = post_form(
            f"{KEYCLOAK_URL}/token/introspect",
            {
                "token": token["access_token"],
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
            },
        )
    except HTTPError as error:
        # Keycloak に断られた（引換券が古い・使用済み、アプリの合言葉が違う など）。理由はログに出す
        logger.warning("Keycloak に断られた: %s %s", error.code, error.read().decode())
        return HttpResponseRedirect("/login?oauth=failed")

    # (7) 有効な身分証なら、その人として、Django のセッションでログインする
    if not info["active"]:
        return HttpResponseRedirect("/login?oauth=failed")
    user = user_from_keycloak(info["username"])
    auth.login(request, user)
    return HttpResponseRedirect("/login?oauth=loggedin")


class MeOut(Schema):
    username: str


@router.get("/me", response=MeOut, auth=django_auth)
def oauth_me(request: HttpRequest):
    """(9) セッションの Cookie を見て、いまログインしている人を返す。"""
    return request.user
