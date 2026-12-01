#!/usr/bin/env python3
"""SUOMSIANG MINER launcher.

Serves index.html on 127.0.0.1 only and lets the page start/stop the OFFICIAL miner
client of a pool (Qubic.li, Jetski, ...) that the user downloaded themselves.
It never asks for, stores or sends a wallet Seed - only the public 60-letter Qubic ID.
"""
import atexit, json, os, re, secrets, shlex, subprocess, sys, threading, time, webbrowser
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

FROZEN = getattr(sys, "frozen", False)
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
HOME = os.environ.get("SUOMSIANG_HOME") or (os.path.dirname(sys.executable) if FROZEN else os.path.dirname(SRC_DIR))
RES = getattr(sys, "_MEIPASS", None)
POOLS_FILE = os.path.join(HOME, "pools.json")

DEFAULT_POOLS = {"pools": [
    {"id": "qubicli", "name": "Qubic.li", "type": "qli",
     "exe": "miners/qubicli/qli-Client.exe", "get": "https://pool.qubic.li"},
    {"id": "jetski", "name": "Jetski Pool", "type": "custom",
     "exe": "miners/jetski/qubjetski-Miner.exe",
     "args": "-wallet {ID} -workername SUOMSIANG -cpu -threads {THREADS} -pplns",
     "get": "https://qubic.jetskipool.ai/get-started",
     "note": "UNVERIFIED for Windows: these flags are the documented Linux ones (-wallet -workername -cpu -threads -pplns). Run qubjetski-Miner.exe -help in cmd to confirm; if the Windows miner only has its wizard, run it by hand."}
]}

ID_RE = re.compile(r"^[A-Z]{60}$")
TOKEN_RE = re.compile(r"^[A-Za-z0-9._\-]{20,3000}$")

def say(msg):
    try:
        if sys.stdout: print(msg, flush=True)
    except Exception:
        pass

def load_pools():
    os.makedirs(os.path.join(HOME, "miners", "qubicli"), exist_ok=True)
    os.makedirs(os.path.join(HOME, "miners", "jetski"), exist_ok=True)
    if not os.path.exists(POOLS_FILE):
        with open(POOLS_FILE, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_POOLS, f, indent=2)
    try:
        with open(POOLS_FILE, encoding="utf-8") as f:
            return json.load(f)["pools"]
    except Exception:
        return DEFAULT_POOLS["pools"]

def pool_state(p):
    exe = os.path.normpath(os.path.join(HOME, p.get("exe", "")))
    if not os.path.isfile(exe):
        return "missing_exe", exe
    if p.get("type") == "custom" and not p.get("args", "").strip():
        return "need_args", exe
    return "ok", exe

def find_index():
    for d in (RES, HOME, os.path.dirname(SRC_DIR), SRC_DIR):
        if d and os.path.isfile(os.path.join(d, "index.html")):
            return os.path.join(d, "index.html")
    raise FileNotFoundError("index.html not found")

class Miner:
    def __init__(self):
        self.proc = None; self.lines = deque(maxlen=3000); self.total = 0
        self.lock = threading.Lock(); self.pool = None

    def push(self, s):
        with self.lock:
            self.lines.append(s); self.total += 1

    def running(self):
        return self.proc is not None and self.proc.poll() is None

    def start(self, argv, cwd, shown):
        if self.running(): raise RuntimeError("already running")
        with self.lock:
            self.lines.clear(); self.total = 0
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self.proc = subprocess.Popen(argv, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace",
                                     bufsize=1, creationflags=flags)
        self.push("$ " + shown)
        threading.Thread(target=self._read, args=(self.proc,), daemon=True).start()

    def _read(self, proc):
        for line in proc.stdout:
            self.push(line.rstrip("\r\n"))
        code = proc.wait()
        self.push("--- miner exited (code %s) ---" % code)

    def stop(self):
        p = self.proc
        if p and p.poll() is None:
            p.terminate()
            try: p.wait(5)
            except Exception: p.kill()

    def since(self, n):
        with self.lock:
            first = self.total - len(self.lines)
            i = max(n - first, 0)
            return list(self.lines)[i:], self.total

miner = Miner()
TOKEN = secrets.token_urlsafe(24)
state = {"seen": time.time(), "bye": 0.0, "port": 0, "server": None}

class H(BaseHTTPRequestHandler):
    server_version = "SUOMSIANG"
    def log_message(self, *a): pass

    def _hostok(self):
        host = self.headers.get("Host", "")
        if host not in ("127.0.0.1:%d" % state["port"], "localhost:%d" % state["port"]): return False
        org = self.headers.get("Origin")
        return org is None or org in ("http://" + host,)

    def _tokok(self, q):
        t = self.headers.get("X-Token") or (q.get("k") or [""])[0]
        return secrets.compare_digest(t, TOKEN)

    def _send(self, code, body, ctype="application/json"):
        b = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + ("; charset=utf-8" if "text" in ctype or "json" in ctype else ""))
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers(); self.wfile.write(b)

    def do_GET(self): self._route("GET")
    def do_POST(self): self._route("POST")

    def _route(self, method):
        u = urlparse(self.path); q = parse_qs(u.query)
        if not self._hostok() or not self._tokok(q):
            return self._send(403, {"error": "forbidden"})
        state["seen"] = time.time()
        try:
            if method == "GET" and u.path == "/":
                with open(find_index(), encoding="utf-8") as f: html = f.read()
                inj = '<script>window.SM_TOKEN=%s;</script>' % json.dumps(TOKEN)
                return self._send(200, html.replace("</head>", inj + "</head>", 1).encode("utf-8"), "text/html")
            if method == "GET" and u.path == "/api/config":
                out = []
                for p in load_pools():
                    st, exe = pool_state(p)
                    out.append({"id": p["id"], "name": p["name"], "ready": st == "ok", "reason": st,
                                "exe": p.get("exe", ""), "get": p.get("get", ""), "note": p.get("note", "")})
                return self._send(200, {"pools": out, "running": miner.running(), "cores": os.cpu_count() or 1})
            if method == "GET" and u.path == "/api/log":
                try: n = max(int((q.get("from") or ["0"])[0]), 0)
                except ValueError: n = 0
                lines, nxt = miner.since(n)
                return self._send(200, {"lines": lines, "next": nxt, "running": miner.running()})
            if method == "POST":
                ln = int(self.headers.get("Content-Length") or 0)
                if ln > 20000: return self._send(413, {"error": "too large"})
                data = json.loads(self.rfile.read(ln) or b"{}") if ln else {}
                if u.path == "/api/stop":
                    miner.stop(); return self._send(200, {"ok": True})
                if u.path == "/api/bye":
                    state["bye"] = time.time(); return self._send(200, {"ok": True})
                if u.path == "/api/start":
                    return self._start(data)
            return self._send(404, {"error": "not found"})
        except Exception as e:
            return self._send(500, {"error": str(e)})

    def _start(self, d):
        pools = {p["id"]: p for p in load_pools()}
        p = pools.get(d.get("pool"))
        if not p: return self._send(400, {"error": "bad_pool"})
        qid = str(d.get("id", ""))
        if not ID_RE.match(qid): return self._send(400, {"error": "bad_id"})
        try: threads = int(d.get("threads"))
        except (TypeError, ValueError): return self._send(400, {"error": "bad_threads"})
        if not 1 <= threads <= 1024: return self._send(400, {"error": "bad_threads"})
        tok = str(d.get("token") or "")
        if tok and not TOKEN_RE.match(tok): return self._send(400, {"error": "bad_token"})
        st, exe = pool_state(p)
        if st != "ok": return self._send(400, {"error": st})
        cwd = os.path.dirname(exe)
        if p.get("type") == "qli":
            argv = [exe, "--ClientSettings:QubicAddress=" + qid, "--ClientSettings:Trainer:CpuThreads=%d" % threads,
                    "--ClientSettings:Alias=SUOMSIANG", "--ClientSettings:Pps=true"]
            if tok: argv.append("--ClientSettings:AccessToken=" + tok)
        else:
            tmpl = p.get("args", "").replace("{ID}", qid).replace("{THREADS}", str(threads))
            argv = [exe] + shlex.split(tmpl, posix=(os.name != "nt"))
        shown = " ".join(a if "AccessToken=" not in a else "--ClientSettings:AccessToken=***" for a in argv)
        miner.start(argv, cwd, shown)
        return self._send(200, {"ok": True})

def watchdog():
    while True:
        time.sleep(2)
        now = time.time()
        gone = (state["bye"] and now - state["bye"] > 8 and state["seen"] < state["bye"]) or now - state["seen"] > 180
        if gone:
            say("page closed - stopping"); miner.stop()
            state["server"].shutdown(); return

def main():
    args = sys.argv[1:]
    port = 0; browser = True
    if "--no-browser" in args: browser = False
    if "--port" in args: port = int(args[args.index("--port") + 1])
    load_pools()
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    state["port"] = srv.server_address[1]; state["server"] = srv
    atexit.register(miner.stop)
    url = "http://127.0.0.1:%d/?k=%s" % (state["port"], TOKEN)
    say("SUOMSIANG MINER running at " + url)
    threading.Thread(target=watchdog, daemon=True).start()
    if browser: webbrowser.open(url)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    finally: miner.stop()

if __name__ == "__main__":
    main()
