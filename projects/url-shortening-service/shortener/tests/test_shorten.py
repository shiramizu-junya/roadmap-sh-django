"""POST /shorten のテスト。

- 第1回: 新しい URL なら 201
- 第2回: 登録済みの URL なら 200
- 第3回: URL の形でなければ 400
- 第4回: 本文の形が違っても 400（Ninja 既定の 422 にしない）
- 第5回: 日時は秒まで（小数なし）・Z 付き。作った直後の createdAt と updatedAt は同じ
- 第6回: URL は2048文字まで（ちょうどは 201、1文字超えたら 400）。url のほかの項目は無視する
- 第7回: 同じ short_code は DB が断る。1回目のコードがぶつかったら、別のコードで作り直して 201
- 第8回: 5回続けてぶつかったら、ちょうど5回試してから、500 と理由（detail）を返す
"""

import re
from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from django.db import IntegrityError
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


# 第5回: 日時は「2021-09-01T12:00:00Z」の形（UTC・Z 付き・秒まで）で、作った直後は同じ値


@pytest.mark.django_db
def test_日時はZ付きで秒までの形で返り作った直後は同じ値() -> None:
    res = client.post("/shorten", json={"url": "https://example.com/time"})

    body = res.json()
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", body["createdAt"])
    assert body["createdAt"] == body["updatedAt"]


@pytest.mark.django_db
def test_秒の変わり目をまたいでも作った日時と最後に変えた日時は同じ(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 時計を読むたびに進む時計。1回目は 12:00:00.999999、2回目は 12:00:01.000001 を返す
    ticks: Iterator[datetime] = iter(
        [
            datetime(2026, 12, 16, 12, 0, 0, 999999, tzinfo=UTC),
            datetime(2026, 12, 16, 12, 0, 1, 1, tzinfo=UTC),
        ]
    )
    monkeypatch.setattr("django.utils.timezone.now", lambda: next(ticks))

    res = client.post("/shorten", json={"url": "https://example.com/tick"})

    body = res.json()
    assert body["createdAt"] == "2026-12-16T12:00:00Z"
    assert body["updatedAt"] == "2026-12-16T12:00:00Z"


# 第6回: URL は2048文字まで（ちょうど上限は通り、1文字でも超えたら 400）。url のほかの項目は無視する


def make_url(length: int) -> str:
    """ちょうど length 文字の URL を作る（https://example.com/ の後ろを a で埋める）。"""
    head = "https://example.com/"
    return head + "a" * (length - len(head))


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("length", "status"),
    [
        (2048, 201),  # ちょうど上限は通る
        (2049, 400),  # 1文字でも超えたら断る
    ],
)
def test_URLは2048文字までで1文字でも超えると400(length: int, status: int) -> None:
    url = make_url(length)
    assert len(url) == length  # テストの道具（make_url）が、言ったとおりの長さを作れているか

    res = client.post("/shorten", json={"url": url})

    assert res.status_code == status


@pytest.mark.django_db
def test_urlのほかの項目やshortCodeを送っても無視される() -> None:
    sent = {"url": "https://example.com/x", "foo": 1, "shortCode": "mine"}  # 要件の受け入れ条件の形
    res = client.post("/shorten", json=sent)

    assert res.status_code == 201
    assert res.json()["shortCode"] != "mine"


# 第7回: 同じ short_code は DB が断る。ぶつかったら、別のコードで作り直して 201 を返す


@pytest.mark.django_db
def test_同じshort_codeで2件保存しようとするとDBが断る() -> None:
    ShortURL.objects.create(url="https://example.com/one", short_code="abc123")
    with pytest.raises(IntegrityError):
        ShortURL.objects.create(url="https://example.com/two", short_code="abc123")


@pytest.mark.django_db
def test_1回目のコードがぶつかったら別のコードで作り直して201(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ShortURL.objects.create(url="https://example.com/old", short_code="abc123")
    # make_code を、1回目は使用済みの abc123、2回目は xyz789 を返す、にせものに差し替える
    codes = iter(["abc123", "xyz789"])
    monkeypatch.setattr("shortener.api.make_code", lambda: next(codes))

    res = client.post("/shorten", json={"url": "https://example.com/new"})

    assert res.status_code == 201
    assert res.json()["shortCode"] == "xyz789"
    assert ShortURL.objects.count() == 2


# 第8回: 5回続けてぶつかったら、ちょうど5回試してから、500 と理由（detail）を返す


@pytest.mark.django_db
def test_コードが5回続けてぶつかると5回試してから500で理由が返る(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ShortURL.objects.create(url="https://example.com/old", short_code="abc123")
    # make_code を、呼ばれた回数を数えながら、いつも使用済みの abc123 を返す、にせものに差し替える
    calls: list[str] = []

    def always_taken() -> str:
        calls.append("abc123")
        return "abc123"

    monkeypatch.setattr("shortener.api.make_code", always_taken)

    res = client.post("/shorten", json={"url": "https://example.com/new"})

    assert res.status_code == 500
    detail = res.json()["detail"]
    assert isinstance(detail, str)
    assert detail != ""
    assert len(calls) == 5  # 最初の1回を含めて、ちょうど5回試してから、あきらめた
    assert ShortURL.objects.count() == 1  # 新しい行は増えていない
