"""Legacy leads only. Requires explicit deployment and separate credentials."""
import aiohttp
from settings import settings


async def send_alert(text: str):
    if not settings.BOT_TOKEN or not settings.CHAT_ID:
        raise RuntimeError("Legacy leads not configured")
    url = f"https://api.telegram.org/bot{settings.BOT_TOKEN}/sendMessage"
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as client:
        async with client.post(url, json={"chat_id": settings.CHAT_ID, "text": text},
                               allow_redirects=False) as response:
            if response.status != 200 or (await response.json()).get("ok") is not True:
                raise RuntimeError("Legacy delivery unsuccessful")
