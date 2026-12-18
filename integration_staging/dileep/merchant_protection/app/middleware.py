"""Small in-process IP rate limiter for local/demo use."""
import time
from collections import OrderedDict, deque

from starlette.responses import JSONResponse


class SimpleRateLimitMiddleware:
    """Limit each client IP to a bounded number of requests per rolling minute."""

    def __init__(self, app, requests_per_minute=120):
        self.app = app
        self.requests_per_minute = requests_per_minute
        self.window_seconds = 60
        self.clients = OrderedDict()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        client = scope.get("client")
        address = client[0] if client else "unknown"
        now = time.monotonic()
        if address not in self.clients and len(self.clients) >= 1024:
            self.clients.popitem(last=False)
        history = self.clients.setdefault(address, deque())
        self.clients.move_to_end(address)
        while history and now - history[0] >= self.window_seconds:
            history.popleft()
        if len(history) >= self.requests_per_minute:
            response = JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Try again shortly."},
            )
            await response(scope, receive, send)
            return
        history.append(now)
        await self.app(scope, receive, send)
