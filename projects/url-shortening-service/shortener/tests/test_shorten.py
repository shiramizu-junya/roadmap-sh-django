"""POST /shorten のテスト。第1回: 新しい URL なら 201。第2回: 登録済みの URL なら 200。"""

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
