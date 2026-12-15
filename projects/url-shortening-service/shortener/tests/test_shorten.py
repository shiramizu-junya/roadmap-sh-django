"""POST /shorten のテスト。

- 第1回: 新しい URL なら 201
- 第2回: 登録済みの URL なら 200
- 第3回: URL の形でなければ 400
- 第4回: 本文の形が違っても 400（Ninja 既定の 422 にしない）
"""

import re

import pytest
from ninja.testing import TestClient

from shortener.api import api
from shortener.models import ShortURL

client = TestClient(api)


@pytest.mark.django_db
def test_正しいURLを送ると201で5つの項目が返る() -> None:
    res = client.post("/shorten", json={"url": "https://example.com/very/long/path"})

    assert res.status_code == 201
    body = res.json()
    assert set(body) == {"id", "url", "shortCode", "createdAt", "updatedAt"}
    assert isinstance(body["id"], int)
    assert body["url"] == "https://example.com/very/long/path"
    assert re.fullmatch(r"[A-Za-z0-9]{6}", body["shortCode"])


@pytest.mark.django_db
def test_送ったURLとコードがDBに1行保存される() -> None:
    res = client.post("/shorten", json={"url": "https://example.com/a"})

    saved = ShortURL.objects.get()
    assert saved.url == "https://example.com/a"
    assert saved.short_code == res.json()["shortCode"]


# 第2回: すでに登録済みの URL をもう一度送ると、新しく作らずに前と同じコードが 200 で返る


@pytest.mark.django_db
def test_登録済みのURLを送ると200で前と同じコードが返る() -> None:
    first = client.post("/shorten", json={"url": "https://example.com/same"})
    second = client.post("/shorten", json={"url": "https://example.com/same"})

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json() == first.json()  # shortCode も updatedAt も、前とまったく同じ
    assert ShortURL.objects.count() == 1  # 新しい行は増えていない


@pytest.mark.django_db
def test_末尾のスラッシュが違えば別のURLとして新しく作る() -> None:
    first = client.post("/shorten", json={"url": "https://example.com"})
    second = client.post("/shorten", json={"url": "https://example.com/"})

    assert first.status_code == 201
    assert second.status_code == 201
    assert second.json()["shortCode"] != first.json()["shortCode"]


# 第3回: URL の形をしていないものは、保存せずに 400 と日本語の理由（detail）を返す


@pytest.mark.django_db
@pytest.mark.parametrize(
    "url",
    [
        "",  # 空文字
        "abc",  # URL の形をしていない
        "javascript:alert(1)",  # http / https 以外
        "ftp://example.com/file",  # http / https 以外
        "http://intranet",  # ドメインの後ろ（.com など）が無い
    ],
)
def test_URLの形でないものを送ると400で理由が返り保存されない(url: str) -> None:
    res = client.post("/shorten", json={"url": url})

    assert res.status_code == 400
    detail = res.json()["detail"]
    assert isinstance(detail, str)
    assert detail != ""
    assert ShortURL.objects.count() == 0


@pytest.mark.django_db
@pytest.mark.parametrize("url", ["http://localhost:8000", "https://例え.jp/パス"])
def test_localhostや日本語を含むURLは受け付ける(url: str) -> None:
    res = client.post("/shorten", json={"url": url})

    assert res.status_code == 201
    assert res.json()["url"] == url


# 第4回: 本文の形が違う（url が無い・文字列でない）ときも、Ninja 既定の 422 ではなく 400 で返す


@pytest.mark.django_db
@pytest.mark.parametrize(
    "body",
    [
        {},  # url が無い
        {"url": None},  # 文字列でない
        {"url": 123},  # 文字列でない
        [],  # JSON のオブジェクトでない
    ],
)
def test_本文の形が違うと422ではなく400で理由が返る(body: object) -> None:
    res = client.post("/shorten", json=body)

    assert res.status_code == 400
    detail = res.json()["detail"]
    assert isinstance(detail, str)
    assert detail != ""
    assert ShortURL.objects.count() == 0


@pytest.mark.django_db
def test_本文が空でも400で理由が返る() -> None:
    res = client.post("/shorten")

    assert res.status_code == 400
    assert isinstance(res.json()["detail"], str)
