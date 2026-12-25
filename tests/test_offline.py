"""Service worker: opens offline, picks up new versions."""
import sys, os, threading, http.server, functools, shutil, tempfile; sys.path.insert(0, os.path.dirname(__file__))
from harness import *
d = tempfile.mkdtemp(); shutil.copytree(SITE, d + "/s", ignore=shutil.ignore_patterns(".git", "tests"))
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def end_headers(self): self.send_header("Cache-Control", "no-cache"); super().end_headers()
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=d + "/s")); threading.Thread(target=srv.serve_forever, daemon=True).start(); U = f"http://localhost:{srv.server_port}/"
def offline(pw):
    b = pw.chromium.launch(executable_path=CHROME); c = b.new_context(viewport={"width": 390, "height": 844}); p = c.new_page(); errs = []; p.on("pageerror", lambda e: errs.append(str(e)))
    p.goto(U); p.wait_for_function("navigator.serviceWorker.ready.then(()=>true)"); p.wait_for_timeout(1200)
    f = d + "/s/index.html"; t = open(f).read(); open(f, "w").write(t.replace("<title>", "<title>v-next ", 1)); p.reload(); p.wait_for_timeout(600)
    if "v-next" not in p.title(): BUGS.append("a new version doesn't show up on refresh")
    c.set_offline(True); p.goto(U + "?room=abcd"); p.wait_for_timeout(800)
    if "Budget Build" not in p.inner_text("#app"): BUGS.append("doesn't open offline")
    p.goto(U); p.wait_for_timeout(500); p.get_by_text("Play solo").click(); p.wait_for_timeout(400)
    if "Pick a deck" not in p.inner_text("#app"): BUGS.append("solo doesn't work offline")
    if p.evaluate("document.fonts.check('16px \"Bricolage Grotesque\"')") is not True: BUGS.append("font missing offline")
    if errs: BUGS.append(f"errors offline: {errs}")
    b.close()
if __name__ == "__main__": sys.exit(1 if run([offline]) else 0)
