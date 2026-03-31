import time
from collections import defaultdict, deque
from typing import Deque, Dict

from fastapi import HTTPException, Request, status


_buckets: Dict[str, Deque[float]] = defaultdict(deque)


def rate_limit(limit: int, per_seconds: int):
    async def _dependency(request: Request) -> None:
        forwarded_for = request.headers.get("x-forwarded-for")
        client_ip = (forwarded_for.split(",")[0].strip() if forwarded_for else None) or (
            request.client.host if request.client else "unknown"
        )
        route = request.url.path
        key = f"{client_ip}:{route}"

        now = time.time()
        window_start = now - per_seconds
        bucket = _buckets[key]

        while bucket and bucket[0] < window_start:
            bucket.popleft()

        if len(bucket) >= limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Try again in {per_seconds} seconds.",
            )
        bucket.append(now)

    return _dependency

