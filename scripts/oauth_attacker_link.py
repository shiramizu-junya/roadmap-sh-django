"""悪い人（kc-taro）の「ログインの続き」のリンクを作る（oauth 第3回の実験用）。

悪い人が自分のパソコンでやることを、ブラウザの代わりにこのスクリプトがやる。

1. このアプリの /api/auth/oauth/login を開く（悪い人のセッションで、ログインを始める）
2. Keycloak のログイン画面に、悪い人の名前と合言葉（パスワード）を打つ
3. Keycloak が「callback へ戻って」と返した住所（URL）を、開かずに表示する

表示されたリンクを、あなたのブラウザで開くと、何が起きるかを見る。
引換券（code）は60秒で切れるので、表示されたらすぐ開く。

使い方（リポジトリ直下で。Keycloak・runserver・vite が動いていること）:
    uv run python scripts/oauth_attacker_link.py
"""

import html
import re
from http.cookiejar import CookieJar, DefaultCookiePolicy
from urllib.parse import urlencode
from urllib.request import (
    HTTPCookieProcessor,
    HTTPRedirectHandler,
    Request,
    build_opener,
)

APP_LOGIN = "http://localhost:5173/api/auth/oauth/login"
USERNAME = "kc-taro"  # 悪い人（keycloak/realm.json）
PASSWORD = "kcpass456"


class LocalhostCookiePolicy(DefaultCookiePolicy):
    """Keycloak の Cookie（Secure 付き）を、http の localhost にも送る。ブラウザと同じふるまい。"""

    def return_ok_secure(self, cookie, request):  # type: ignore[no-untyped-def]
        return True


class NoRedirect(HTTPRedirectHandler):
    """302 を自動でたどらない。Location を自分で読むため。"""

    def redirect_request(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        return None


def main() -> None:
    # 悪い人のブラウザの代わり。Cookie は悪い人のもの（あなたのブラウザとは別）
    opener = build_opener(HTTPCookieProcessor(CookieJar(LocalhostCookiePolicy())), NoRedirect())

    def location(request: Request | str) -> str:
        try:
            opener.open(request)
        except Exception as error:  # 302 は HTTPError として届く
            headers = getattr(error, "headers", None)
            if headers is not None and headers.get("Location"):
                return str(headers["Location"])
            raise
        raise SystemExit("302 が返ってこなかった。runserver と vite は動いている？")

    # 1. このアプリでログインを始める → Keycloak のログイン画面の住所が返る
    authorize_url = location(APP_LOGIN)

    # 2. ログイン画面を開いて、フォームの送り先を読み、名前と合言葉を送る
    page = opener.open(authorize_url).read().decode()
    found = re.search(r'<form[^>]*id="kc-form-login"[^>]*action="([^"]+)"', page)
    if found is None:
        raise SystemExit("Keycloak のログイン画面が読めなかった。Keycloak は動いている？")
    form = urlencode({"username": USERNAME, "password": PASSWORD, "credentialId": ""}).encode()

    # 3. Keycloak が返す「callback へ戻って」の住所を、開かずに表示する
    callback_url = location(Request(html.unescape(found.group(1)), data=form))
    print("悪い人（kc-taro）の callback の住所です。60秒以内に、あなたのブラウザで開いてください:")
    print()
    print(callback_url)


if __name__ == "__main__":
    main()
