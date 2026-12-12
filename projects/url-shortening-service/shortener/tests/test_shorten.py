"""第1回: 正しい URL を送ると、短縮コード付きで 201 が返る。"""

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
