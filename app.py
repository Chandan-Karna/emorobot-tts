import asyncio
import urllib.parse
from http.server import BaseHTTPRequestHandler
import edge_tts

ALLOWED_VOICES = {
    "ne-NP-HemkalaNeural",
    "ne-NP-SagarNeural",
    "hi-IN-SwaraNeural",
    "hi-IN-MadhurNeural",
    "en-US-AvaMultilingualNeural",
    "en-US-BrianMultilingualNeural",
}

HOME_HTML = b"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>EmoRobot 6-Voice Cloud TTS</title>
  <style>
    body { font-family: sans-serif; max-width: 560px; margin: 40px auto; padding: 0 16px; background: #0f172a; color: #e2e8f0; }
    h1 { color: #38bdf8; }
    a { color: #4ade80; display: block; margin: 10px 0; font-size: 16px; }
  </style>
</head>
<body>
  <h1>EmoRobot 6-Voice Cloud TTS is LIVE!</h1>
  <p>Click any voice below to test:</p>
  <a href="/api/esp_tts?voice=ne-NP-HemkalaNeural&text=%E0%A4%A8%E0%A4%AE%E0%A4%B8%E0%A5%8D%E0%A4%A4%E0%A5%87!%20%E0%A4%AE%20%E0%A4%87%E0%A4%AE%E0%A5%8B%20%E0%A4%8F%E0%A4%86%E0%A4%88%20%E0%A4%B0%E0%A5%8B%E0%A4%AC%E0%A5%8B%E0%A4%9F%20%E0%A4%B9%E0%A5%81%E0%A4%81%E0%A5%A4">Nepali Female (Hemkala)</a>
  <a href="/api/esp_tts?voice=ne-NP-SagarNeural&text=%E0%A4%A8%E0%A4%AE%E0%A4%B8%E0%A5%8D%E0%A4%A4%E0%A5%87!%20%E0%A4%AE%20%E0%A4%B8%E0%A4%BE%E0%A4%97%E0%A4%B0%20%E0%A4%B9%E0%A5%81%E0%A4%81%E0%A5%A4">Nepali Male (Sagar)</a>
  <a href="/api/esp_tts?voice=hi-IN-SwaraNeural&text=%E0%A4%A8%E0%A4%AE%E0%A4%B8%E0%A5%8D%E0%A4%A4%E0%A5%87!%20%E0%A4%AE%E0%A5%88%E0%A4%82%20%E0%A4%87%E0%A4%AE%E0%A5%8B%20%E0%A4%B0%E0%A5%8B%E0%A4%AC%E0%A5%8B%E0%A4%9F%20%E0%A4%B9%E0%A5%82%E0%A4%81%E0%A5%A4">Hindi Female (Swara)</a>
  <a href="/api/esp_tts?voice=hi-IN-MadhurNeural&text=%E0%A4%A8%E0%A4%AE%E0%A4%B8%E0%A5%8D%E0%A4%A4%E0%A5%87!%20%E0%A4%AE%E0%A5%88%E0%A4%82%20%E0%A4%AE%E0%A4%A7%E0%A5%81%E0%A4%B0%20%E0%A4%B9%E0%A5%82%E0%A4%81%E0%A5%A4">Hindi Male (Madhur)</a>
  <a href="/api/esp_tts?voice=en-US-AvaMultilingualNeural&text=Hello!%20I%20am%20Emo%20AI%20Assistant%20Robot!">English Female (Ava)</a>
  <a href="/api/esp_tts?voice=en-US-BrianMultilingualNeural&text=Hello!%20I%20am%20Emo%20AI%20Assistant%20Robot!">English Male (Brian)</a>
</body>
</html>"""


async def synth_mp3(text: str, voice: str, rate: str) -> bytes:
    communicate = edge_tts.Communicate(text=text[:300], voice=voice, rate=rate)
    buf = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            buf.extend(chunk["data"])
    return bytes(buf)


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path in ("", "/"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HOME_HTML)
            return

        if parsed.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"OK")
            return

        params = urllib.parse.parse_qs(parsed.query)
        text = (params.get("text", [""])[0] or "").strip()
        voice = (params.get("voice", ["ne-NP-HemkalaNeural"])[0] or "ne-NP-HemkalaNeural").strip()
        rate = (params.get("rate", ["+8%"])[0] or "+8%").strip()

        if not text:
            self.send_response(400)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"Missing text")
            return

        if voice not in ALLOWED_VOICES:
            voice = "ne-NP-HemkalaNeural"

        try:
            audio = asyncio.run(synth_mp3(text, voice, rate))
            self.send_response(200)
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Content-Length", str(len(audio)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(audio)
        except Exception as e:
            msg = str(e).encode("utf-8", errors="ignore")
            self.send_response(500)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(msg)
