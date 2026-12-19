import secrets
import string
from datetime import datetime

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import IntegrityError, transaction
from django.http import HttpRequest, HttpResponse
from ninja import NinjaAPI, Schema, Status
from ninja.errors import HttpError
from ninja.errors import ValidationError as NinjaValidationError
from pydantic import ConfigDict
from pydantic.alias_generators import to_camel

from .models import ShortURL

api = NinjaAPI(title="URL Shortening Service")

# 短縮コードに使う62種類の文字（A-Z・a-z・0-9）
CODE_CHARS = string.ascii_letters + string.digits

# 「http か https で始まる、URL の形をした文字列か」を確かめる道具（要件で決めたもの）
url_validator = URLValidator(schemes=["http", "https"])

# 受け付ける URL の長さの上限（要件。models.py の url の max_length と同じ）
MAX_URL_LENGTH = 2048

# 短縮コードがぶつかったときに、保存を試す回数（最初の1回を含めて。要件）
MAX_TRIES = 5


class ShortenIn(Schema):
    """画面から届く本文の形: {"url": "..."}"""

    url: str


class ShortURLOut(Schema):
    """画面へ返す本文の形。項目名は camelCase（short_code → shortCode）にして返す。"""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: int
    url: str
    short_code: str
    created_at: datetime
    updated_at: datetime


@api.exception_handler(NinjaValidationError)
def validation_error_to_400(request: HttpRequest, exc: Exception) -> HttpResponse:
    """本文の形が違う（url が無い・文字列でない）とき、422 ではなく 400 と日本語の理由で返す。"""
    detail = '本文に文字列の url がありません。{"url": "https://…"} の形で送ってください'
    return api.create_response(request, {"detail": detail}, status=400)


def make_code() -> str:
    """62種類の文字から、ランダムに6文字を選んでつなげる。"""
    return "".join(secrets.choice(CODE_CHARS) for _ in range(6))


@api.post("/shorten", response={200: ShortURLOut, 201: ShortURLOut}, by_alias=True)
def shorten(request, payload: ShortenIn):
    # 長すぎる URL は、形を調べる前に、400 と「何文字までか」という理由で返す
    # ✍️ 第6回 穴③: ここを書く（2行）
    if len(payload.url) > MAX_URL_LENGTH:
        raise HttpError(400, f"url が長すぎます。{MAX_URL_LENGTH} 文字までにしてください")

    # URL の形をしていなければ、保存せずに、400 と日本語の理由を返す
    # ✍️ 第3回 穴②: ここを書く（4行）
    try:
        url_validator(payload.url)
    except ValidationError:
        raise HttpError(400, "url には http:// か https:// で始まる URL を入れてください") from None

    # すでに同じ URL が登録されていたら、新しく作らずに、その行を 200 で返す
    existing = ShortURL.objects.filter(url=payload.url).first()
    if existing is not None:
        return Status(200, existing)

    # 新しいコードで保存する。コードがほかの行とぶつかったら（DB が断ったら）、作り直す
    for _ in range(MAX_TRIES):
        try:
            with transaction.atomic():  # 失敗したら、この中だけを巻き戻す（セーブポイント）
                short_url = ShortURL.objects.create(url=payload.url, short_code=make_code())
        except IntegrityError:
            continue  # このコードは使用済みだった。次の回で別のコードを試す
        return Status(201, short_url)

    # MAX_TRIES 回とも、ぶつかった（第8回で、500 と日本語の理由を返すようにする）
    raise RuntimeError(f"短縮コードが {MAX_TRIES} 回続けて、ほかの行とぶつかりました")
