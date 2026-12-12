"""Exercise async_fetch_player's curl path against a local fake Jagex server."""
import asyncio, importlib.util, json, pathlib, sys, threading, types
from http.server import BaseHTTPRequestHandler, HTTPServer

base = pathlib.Path(__file__).parent.parent / "custom_components" / "runescape_hiscores"
pkg = types.ModuleType("rs"); pkg.__path__ = [str(base)]; sys.modules["rs"] = pkg
for name in ("const", "api"):
    spec = importlib.util.spec_from_file_location(f"rs.{name}", base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec); sys.modules[f"rs.{name}"] = mod
    spec.loader.exec_module(mod)
api = sys.modules["rs.api"]

GOOD = json.dumps({"name": "aarony", "skills": [{"id": 0, "name": "Overall", "rank": 1, "level": 3232, "xp": 5567243519}], "activities": []})

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if "player=ghost" in self.path:
            self.send_response(404); self.end_headers(); return
        if "player=html" in self.path:
            body = b"<!doctype html><!-- Made in Framer --><html></html>"
            self.send_response(200); self.send_header("content-type", "text/html"); self.end_headers(); self.wfile.write(body); return
        if "player=Two%20Words" in self.path:
            GOODB = GOOD.encode(); self.send_response(200); self.end_headers(); self.wfile.write(GOODB); return
        self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers(); self.wfile.write(GOOD.encode())

srv = HTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
api.API_URL = f"http://127.0.0.1:{srv.server_port}/m=hiscore/index_lite.json"
assert api._CURL_PATH, "curl not found in this environment"

async def main():
    d = await api.async_fetch_player(None, "aarony")
    assert d["skills"]["Overall"]["xp"] == 5567243519
    d = await api.async_fetch_player(None, "Two Words")      # space is URL-quoted
    assert "Overall" in d["skills"]
    try: await api.async_fetch_player(None, "ghost"); raise SystemExit("expected PlayerNotFound")
    except api.PlayerNotFound: pass
    try: await api.async_fetch_player(None, "html"); raise SystemExit("expected CannotConnect")
    except api.CannotConnect as e: assert "via curl" in str(e) and "Framer" in str(e), str(e); print("html case message:", e)
    # 5 repeated calls, like repeated polls
    for _ in range(5): await api.async_fetch_player(None, "aarony")
    # curl missing -> falls back to aiohttp path (mock it)
    api._CURL_PATH = "/nonexistent/curl"
    async def fake(session, player): return 200, GOOD
    api._fetch_with_aiohttp = fake
    d = await api.async_fetch_player(None, "aarony"); assert "Overall" in d["skills"]
    print("curl path tests passed (success, space in name, 404, html page, repeats, fallback)")
asyncio.run(main())
