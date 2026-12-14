"""HTTP request protection middleware."""

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send


class RequestSizeLimitMiddleware:
    """Reject HTTP requests exceeding the configured body limit."""

    def __init__(
        self,
        app: ASGIApp,
        max_bytes: int,
    ) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def reject() -> None:
            response = JSONResponse(
                status_code=413,
                content={"detail": "Request body exceeds the maximum allowed size."},
            )
            await response(scope, receive, send)

        for name, value in scope.get("headers", []):
            if name.lower() == b"content-length":
                try:
                    declared_size = int(value)
                except ValueError:
                    response = JSONResponse(
                        status_code=400,
                        content={"detail": "Invalid Content-Length header."},
                    )
                    await response(scope, receive, send)
                    return

                if declared_size < 0:
                    response = JSONResponse(
                        status_code=400,
                        content={"detail": "Invalid Content-Length header."},
                    )
                    await response(scope, receive, send)
                    return

                if declared_size > self.max_bytes:
                    await reject()
                    return

        messages = []
        received_bytes = 0

        while True:
            message = await receive()

            if message["type"] == "http.disconnect":
                return

            received_bytes += len(message.get("body", b""))

            if received_bytes > self.max_bytes:
                await reject()
                return

            messages.append(message)

            if not message.get("more_body", False):
                break

        message_iterator = iter(messages)

        async def replay_receive():
            message = next(message_iterator, None)

            if message is not None:
                return message

            return await receive()

        await self.app(scope, replay_receive, send)
