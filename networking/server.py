from pathlib import Path
from aiohttp import web

# Locate the website folder
PROJECT_DIR = Path(__file__).resolve().parent.parent
WEBSITE_DIR = PROJECT_DIR / "website"


async def index(request):
    return web.FileResponse(WEBSITE_DIR / "index.html")


async def websocket_handler(request):
    ws = web.WebSocketResponse()
    await ws.prepare(request)

    print("A phone connected!")

    await ws.send_json({
        "type": "message",
        "text": "Connected to Connect More!"
    })

    async for msg in ws:
        if msg.type == web.WSMsgType.TEXT:
            data = msg.json()

            print("Received:", data)

            # Temporary response for testing
            await ws.send_json({
                "type": "message",
                "text": "Message received!"
            })

    print("Phone disconnected.")

    return ws


def create_app():
    app = web.Application()

    app.router.add_get("/", index)
    app.router.add_get("/ws", websocket_handler)

    app.router.add_get(
        "/style.css",
        lambda request: web.FileResponse(WEBSITE_DIR / "style.css")
    )

    app.router.add_get(
        "/controller.js",
        lambda request: web.FileResponse(WEBSITE_DIR / "controller.js")
    )

    return app


if __name__ == "__main__":
    web.run_app(
        create_app(),
        host="0.0.0.0",
        port=8000
    )
