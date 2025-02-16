import asyncio
import io
from aiohttp_proxy import ProxyConnector


from config import settings


from tools.http import make_download_request

async def process_text_to_speech(text: str, max_attempts: int = 3) -> io.BytesIO:
    url = "https://api.elevenlabs.io/v1/text-to-speech/0W0uJepa22ONUAuyqIPA"

    body = {
        "text": text,
        "voice_id": "0W0uJepa22ONUAuyqIPA",
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.5, "style": 0.5, "use_speaker_boost": True},
    }

    for attempt in range(max_attempts):
        try:
            _, data = await make_download_request(
                url,
                "POST",
                headers={
                    "xi-api-key": settings.VOICE.KEY,
                    "Content-Type": "application/json",
                },
                json=body,
                session_settings={"connector": ProxyConnector.from_url(settings.OTHER.PROXY)},
            )
            return io.BytesIO(data)
        except Exception as e:
            print(e)
            if attempt < max_attempts - 1:
                await asyncio.sleep(5)
    raise Exception("All attempts to process text to speech have failed.")
