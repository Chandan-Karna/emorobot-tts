import io
import os
from aiohttp import web
import edge_tts

CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "*",
}

ALLOWED_VOICES = {
    "ne-NP-HemkalaNeural",
    "ne-NP-SagarNeural",
    "hi-IN-SwaraNeural",
    "hi-IN-MadhurNeural",
    "en-US-AvaMultilingualNeural",
    "en-US-BrianMultilingualNeural",
}


async def handle_home(request):
    html = """<!doctype html><html><head><meta charset="utf-8"><title>EmoRobot 6-Voice Cloud TTS</title>
    <style>body{font-family:sans-serif;max-width:560px;margin:40px auto;padding:0 16px;background:#0f172a;color:#e2e8f0}
    h1{color:#38bdf8}a{color:#4ade80;display:block;margin:8px 0}</style></head><body>
    <h1>EmoRobot 6-Voice Cloud TTS is LIVE!</h1>
    <p>All 6 Studio Neural Voices ready for ESP32 (Nepali, Hindi &amp; English):</p>
    <a href="/api/esp_tts?voice=ne-NP-HemkalaNeural&text=%E0%A4%A8%E0%A4%AE%E0%A4%B8%E0%A5%8D%E0%A4%A4%E0%A5%87!%20%E0%A4%AE%20%E0%A4%87%E0%A4%AE%E0%A5%8B%20%E0%A4%B0%E0%A5%8B%E0%A4%AC%E0%A5%8B%E0%A4%9F%20%E0%A4%B9%E0%A5%81%E0%A4%81%E0%A5%A4">Test Nepali Female (Hemkala)</a>
    <a href="/api/esp_tts?voice=ne-NP-SagarNeural&text=%E0%A4%A8%E0%A4%AE%E0%A4%B8%E0%A5%8D%E0%A4%A4%E0%A5%87!%20%E0%A4%AE%20%E0%A4%B8%E0%A4%BE%E0%A4%97%E0%A4%B0%20%E0%A4%B9%E0%A5%81%E0%A4%81%E0%A5%A4">Test Nepali Male (Sagar)</a>
    <a href="/api/esp_tts?voice=hi-IN-SwaraNeural&text=%E0%A4%A8%E0%A4%AE%E0%A4%B8%E0%A5%8D%E0%A4%A4%E0%A5%87!%20%E0%A4%AE%E0%A5%88%E0%A4%82%20%E0%A4%87%E0%A4%AE%E0%A5%8B%20%E0%A4%B0%E0%A5%8B%E0%A4%AC%E0%A5%8B%E0%A4%9F%20%E0%A4%B9%E0%A5%82%E0%A4%81%E0%A5%A4">Test Hindi Female (Swara)</a>
    <a href="/api/esp_tts?voice=hi-IN-MadhurNeural&text=%E0%A4%A8%E0%A4%AE%E0%A4%B8%E0%A5%8D%E0%A4%A4%E0%A5%87!%20%E0%A4%AE%E0%A5%88%E0%A4%82%20%E0%A4%AE%E0%A4%A7%E0%A5%81%E0%A4%B0%20%E0%A4%B9%E0%A5%82%E0%A4%81%E0%A5%A4">Test Hindi Male (Madhur)</a>
    <a href="/api/esp_tts?voice=en-US-AvaMultilingualNeural&text=Hello!%20I%20am%20Emo%20AI%20Assistant%20Robot!">Test English Female (Ava)</a>
    <a href="/api/esp_tts?voice=en-US-BrianMultilingualNeural&text=Hello!%20I%20am%20Emo%20AI%20Assistant%20Robot!">Test English Male (Brian)</a>
    </body></html>"""
    return web.Response(text=html, content_type="text/html", headers=CORS_HEADERS)


async def handle_health(request):
    return web.Response(text="OK", headers=CORS_HEADERS)


async def handle_esp_tts(request):
    try:
        text = (request.query.get("text") or "").strip()
        voice = (request.query.get("voice") or "ne-NP-HemkalaNeural").strip()
        rate = (request.query.get("rate") or "+8%").strip()

        if not text:
            return web.Response(status=400, text="Missing text", headers=CORS_HEADERS)
        if voice not in ALLOWED_VOICES:
            voice = "ne-NP-HemkalaNeural"

        communicate = edge_tts.Communicate(text=text[:300], voice=voice, rate=rate)
        audio_buf = io.BytesIO()
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_buf.write(chunk["data"])

        audio_bytes = audio_buf.getvalue()
        if not audio_bytes:
            return web.Response(status=500, text="No audio", headers=CORS_HEADERS)

        return web.Response(
            body=audio_bytes,
            content_type="audio/mpeg",
            headers={
                **CORS_HEADERS,
                "Content-Length": str(len(audio_bytes)),
                "Cache-Control": "no-store",
            },
        )
    except Exception as e:
        return web.Response(status=500, text=str(e), headers=CORS_HEADERS)


def main():
    app = web.Application()
    app.router.add_get("/", handle_home)
    app.router.add_get("/health", handle_health)
    app.router.add_get("/api/esp_tts", handle_esp_tts)
    port = int(os.environ.get("PORT", "7860"))
    print(f"EmoRobot Cloud TTS running on 0.0.0.0:{port}")
    web.run_app(app, host="0.0.0.0", port=port, print=None)


if __name__ == "__main__":
    main()
