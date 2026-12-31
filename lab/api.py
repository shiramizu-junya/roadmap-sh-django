import asyncio
from collections.abc import AsyncIterator

from django.http import HttpRequest, StreamingHttpResponse
from ninja import Router

# 自分で考えて作る場所。URL は /api/lab/... になる
router = Router()

TIMER = 10


async def count_down() -> AsyncIterator[str]:
    for n in range(TIMER, 0, -1):
        yield f"data: {n}\n\n"
        await asyncio.sleep(1)
    yield "data: 終わり\n\n"


@router.get("/countdown")
async def count_down_stream(request: HttpRequest) -> StreamingHttpResponse:
    return StreamingHttpResponse(count_down(), content_type="text/event-stream")
