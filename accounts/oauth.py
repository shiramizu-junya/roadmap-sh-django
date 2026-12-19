"""Keycloak でログインする（OAuth 2.0 の認可コードフロー）。

登場人物:
- 利用者（リソースオーナー）: ブラウザの前にいる人。合言葉は Keycloak の画面にだけ打つ
- このアプリ（クライアント）: Django。Keycloak に「この人を確かめて」と頼む
- Keycloak（認可サーバー）: 合言葉を確かめて、引換券（code）を出す
"""

from urllib.parse import urlencode

from django.http import HttpRequest, HttpResponseRedirect
from ninja import Router

# Keycloak でログインする API 一式。URL の頭（/auth/oauth）は config/api.py で決める
router = Router()

# Keycloak の窓口の住所（realm「roadmap」の入り口）。/auth を付けると、ログイン画面の窓口になる
KEYCLOAK_URL = "http://localhost:8080/realms/roadmap/protocol/openid-connect"

# Keycloak に登録した、このアプリの名前（keycloak/realm.json の clientId）
CLIENT_ID = "django-app"

# ログインが終わったら、Keycloak がブラウザを戻す先。画面（5173）を通って、下の callback に届く
REDIRECT_URI = "http://localhost:5173/api/auth/oauth/callback"


@router.get("/login")
def oauth_login(request: HttpRequest) -> HttpResponseRedirect:
    """ブラウザを、Keycloak のログイン画面へ送る（認可リクエスト）。"""
    params: dict[str, str] = {
        "response_type": "code",  # 「終わったら、引換券（code）をください」
        "client_id": CLIENT_ID,  # 頼んでいるのは、どのアプリか
        "redirect_uri": REDIRECT_URI,  # 終わったら、ブラウザをどこへ戻すか
    }
    return HttpResponseRedirect(f"{KEYCLOAK_URL}/auth?{urlencode(params)}")


@router.get("/callback")
def oauth_callback(request: HttpRequest, code: str) -> HttpResponseRedirect:
    """Keycloak から戻ってきたブラウザを受け取る。"""
    # code（引換券）は、第2回で Keycloak に渡して、身分証に引き換える。
    # 今は、届いたことを画面に知らせるだけ
    return HttpResponseRedirect("/login?oauth=received")
