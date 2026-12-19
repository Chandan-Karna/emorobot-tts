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
