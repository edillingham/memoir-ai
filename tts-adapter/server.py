import json
import os
import uuid
import urllib.request
import urllib.error

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

POCKET_TTS_URL = os.environ.get(
    "POCKET_TTS_URL",
    "http://memoir-pocket-tts-test:8000/tts"
)


class Handler(BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path == "/health":
            self.send_json(200, {"status": "healthy"})
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path not in ("/v1/audio/speech", "/audio/speech"):
            self.send_error(404)
            return

        try:
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length))

            text = payload.get("input", "")

            if not isinstance(text, str) or not text.strip():
                self.send_json(400, {"error": "Missing input text"})
                return

            boundary = uuid.uuid4().hex

            body = (
                f"--{boundary}\r\n"
                'Content-Disposition: form-data; name="text"\r\n'
                "\r\n"
                f"{text}\r\n"
                f"--{boundary}--\r\n"
            ).encode("utf-8")

            request = urllib.request.Request(
                POCKET_TTS_URL,
                data=body,
                headers={
                    "Content-Type":
                        f"multipart/form-data; boundary={boundary}"
                },
                method="POST"
            )

            with urllib.request.urlopen(request, timeout=180) as response:
                audio = response.read()

            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(len(audio)))
            self.end_headers()
            self.wfile.write(audio)

        except Exception as error:
            print(f"TTS error: {error}", flush=True)
            self.send_json(502, {"error": "Speech generation failed"})

    def send_json(self, status, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", 8001), Handler)
    print("Pocket TTS adapter listening on port 8001", flush=True)
    server.serve_forever()
