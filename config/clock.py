import asyncio
from collections.abc import AsyncIterator
from datetime import datetime
from zoneinfo import ZoneInfo

from django.http import HttpRequest, StreamingHttpResponse
from ninja import Router

router = Router()


def now_text() -> str:
    # 今の時刻を「14:05:20」の形の文字にする（日本時間）
    return datetime.now(ZoneInfo("Asia/Tokyo")).strftime("%H:%M:%S")


# つながっている間、1秒ごとに今の時刻を送り続ける
async def ticks() -> AsyncIterator[str]:
    while True:
        yield f"data: {now_text()}\n\n"  # 1通ぶん。空の行が「ここで1通おわり」の印
        await asyncio.sleep(1)  # 1秒待つ。待つ間、Django はほかの仕事をしてよい


# 時計の道を開く。答えを一度に返さず、ticks() が出す文字を、出るたびに送る
@router.get("/stream")
async def clock_stream(request: HttpRequest) -> StreamingHttpResponse:
    return StreamingHttpResponse(ticks(), content_type="text/event-stream")
