import base64
import logging

from aiohttp import web

from config import Settings
from database import Database
from xray_manager import XrayManager

logger = logging.getLogger(__name__)


def create_app(db: Database, xray: XrayManager, settings: Settings) -> web.Application:
    app = web.Application()

    async def subscription_handler(request: web.Request) -> web.Response:
        token = request.match_info["token"]
        user = db.get_user_by_token(token)

        if user is None or not user.is_subscription_active():
            return web.Response(text="Subscription expired", status=403)

        label = user.username or str(user.telegram_id)
        link = xray.build_vless_link(user.vless_uuid, f"{settings.bot_name}-{label}")
        body = base64.b64encode(link.encode()).decode()
        return web.Response(
            text=body,
            content_type="text/plain",
            headers={
                "Content-Disposition": f'inline; filename="{settings.bot_name}.txt"',
                "Profile-Update-Interval": "12",
            },
        )

    async def health_handler(_: web.Request) -> web.Response:
        return web.Response(text="ok")

    app.router.add_get("/sub/{token}", subscription_handler)
    app.router.add_get("/health", health_handler)
    return app


async def start_subscription_server(
    db: Database,
    xray: XrayManager,
    settings: Settings,
) -> web.AppRunner:
    app = create_app(db, xray, settings)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", settings.subscription_port)
    await site.start()
    logger.info("Subscription server on port %s", settings.subscription_port)
    return runner
