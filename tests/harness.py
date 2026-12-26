"""Playtest rig: real Chrome pages in one room, with a fake Supabase and a fake AI."""
import json, os, time, glob
from playwright.sync_api import sync_playwright
SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.environ.get("SHOTS", "/tmp/shots"); os.makedirs(SHOTS, exist_ok=True)
FAKE = open(os.path.join(SITE, "tests/fake-supabase.js")).read()
CONFIG = 'window.BB_CONFIG={SUPABASE_URL:"https://fake.supabase.co",SUPABASE_KEY:"sb_publishable_fake"};'
TYPES = {".html":"text/html",".js":"text/javascript",".png":"image/png",".woff2":"font/woff2",".webmanifest":"application/json"}
CHROME = next((p for p in ["/usr/bin/google-chrome", *glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome")] if os.path.exists(p)), None)
BUGS = []
AI = {"on": False, "fail": False, "calls": []}
def ai(r):
    if r.request.method == "GET": return r.fulfill(json={"ok": True, "ai": AI["on"], "password": False})
    b = r.request.post_data_json; AI["calls"].append(b)
    if AI["fail"]: return r.fulfill(status=502, json={"error": "upstream", "status": 529})
    t = b["type"]
    if t == "judge": out = {"winner": len(b["builds"]) - 1, "score": 7, "why": "Nothing says party like expired ranch on a wood-fired crust."}
    elif t == "plan": out = {"name": "Music Mix", "emoji": "🎵", "cats": ["🎤 Singer","🎸 Guitar","🥁 Drums","🎹 Keys","🏟️ Venue"]}
    elif b.get("part") == "alts": out = {"a": [[f"alt {i} {j}" for j in range(3)] for i in range(10)]}
    else: out = {"o": [f"option {i}" for i in range(10)], "g": ["g1","g2"], "b": ["b1","b2"]}
    r.fulfill(json={"deck": out})
def route(r):
    u = r.request.url
    if not u.startswith("http://bb.test/"): return r.abort()
    path = u.split("http://bb.test/", 1)[1].split("?")[0] or "index.html"
    if path == "config.js": return r.fulfill(body=CONFIG, content_type="text/javascript")
    if path == "vendor/supabase.js": return r.fulfill(body=FAKE, content_type="text/javascript")
    if path.startswith(".netlify/functions"): return ai(r)
    fp = os.path.join(SITE, path)
    if os.path.isfile(fp): return r.fulfill(path=fp, content_type=TYPES.get(os.path.splitext(fp)[1], "application/octet-stream"))
    r.fulfill(status=404, body="")
class Room:
    def __init__(self, tag, pw, dark=False):
        self.tag = tag; self.b = pw.chromium.launch(executable_path=CHROME, args=["--autoplay-policy=no-user-gesture-required"]); self.pages = []
        self.ctx = self.b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2); self.ctx.route("**/*", route)
        if dark: self.ctx.add_init_script("localStorage.setItem('bb-dark','1')")
    def bug(self, m): BUGS.append(f"[{self.tag}] {m}"); print("  BUG", BUGS[-1], flush=True)
    def check(self, ok, m):
        if not ok: self.bug(m)
        return ok
    def page(self, who, w=390, h=844, url="http://bb.test/"):
        p = self.ctx.new_page(); p.set_viewport_size({"width": w, "height": h}); p.who = who
        p.on("pageerror", lambda e: self.bug(f"JS error on {who}: {e}"))
        p.on("console", lambda m: self.bug(f"console.error on {who}: {m.text}") if m.type == "error" and "Failed to load" not in m.text and "ERR_" not in m.text else None)
        p.goto(url); p.wait_for_timeout(350); return p
    def host(self, name="Caleb"):
        p = self.page(name); p.fill("#nm", name); p.get_by_role("button", name="Host a game").click(); p.wait_for_function("state.screen==='online' && game()"); p.wait_for_timeout(250)
        self.pages.append(p); self.code = p.evaluate("ME.code"); return p
    def join(self, name):
        p = self.page(name); p.fill("#nm", name); p.fill("#cd", self.code); p.get_by_role("button", name="Join", exact=True).click(); p.wait_for_function("state.screen==='online' && game()", timeout=8000)
        self.pages.append(p); return p
    def setup(self, n):
        names = ["Caleb","Sarah","Josh","Mia","Ben","Ava","Eli","Zoe","Sam","Liv","Max","Kay"][:n]
        self.host(names[0]); [self.join(x) for x in names[1:]]; self.wait(700)
        for p in self.pages: self.check(p.evaluate("playersNow().length") == n, f"{p.who} sees {p.evaluate('playersNow().length')} players, expected {n}")
        return self.pages
    def wait(self, ms): self.pages[0].wait_for_timeout(ms)
    def ids(self): return {p.evaluate("myId()"): p for p in self.pages if not p.is_closed()}
    @property
    def hostp(self): return next(p for p in self.pages if not p.is_closed() and p.evaluate("iAmHost()"))
    def g(self): return self.hostp.evaluate("game()")
    def start(self):
        r = self.g()["round"]; b = self.hostp.locator(".bar .btn.alt"); b.click(); self.wait(700)
        return self.g()["round"] == r + 1
    def draft(self, pick="mid", limit=90, stop_after=None):
        t0 = time.time(); made = 0; ids = self.ids()
        while time.time() - t0 < limit:
            t = self.hostp.evaluate("turnInfo()")
            if t.get("done"): return True
            if stop_after is not None and made >= stop_after: return t
            p = ids.get(t["cur"])
            if not p: return t
            p.wait_for_function("turnInfo().cur===myId() || turnInfo().done", timeout=6000)
            left = p.evaluate("(()=>{const o=myOptions(turnInfo().stop).filter(x=>x.ok);return o.map(x=>x.t)})()")
            if left:
                v = left[-1] if pick == "cheap" else left[0] if pick == "rich" else left[len(left)//2]
                p.locator(".pbtn:not(.used)", has_text=f"${v}").first.click()
            elif not p.evaluate("myMystUsed()"): p.locator(".pbtn.myst").click()
            else: p.get_by_text("Take the leftovers").click()
            p.evaluate("commitPending()"); made += 1; self.wait(520)
        self.bug(f"draft never finished: {self.hostp.evaluate('JSON.stringify(turnInfo())')}"); return False
    def auction(self):
        for s in range(5):
            for i, p in enumerate(self.pages):
                if p.is_closed() or not p.evaluate("game().order.includes(myId())"): continue
                p.wait_for_function(f"turnInfo().done || turnInfo().stop>={s}", timeout=6000); p.evaluate(f"placeBid({[4,3,2,1,0][(s+i)%5]})")
            self.wait(650)
    def live(self, style="mix", limit=400):
        """Plays an auction to the end. Waiting between lots is skipped by moving the host's clock."""
        k = 0; t0 = time.time()
        while time.time() - t0 < limit:
            G = self.g(); L = G["live"]
            if L["s"] >= 5: return self.live_check()
            self.hostp.evaluate("(()=>{const L=myPres.game.live;if(Date.now()<L.opens)liveSave(Object.assign({},L,{opens:Date.now()-500,sent:Date.now()}));hostLiveTick()})()"); self.wait(130)
            if self.g()["live"]["s"] >= 5: continue
            ps = [p for p in self.pages if not p.is_closed()]; k += 1
            if style != "silent" and k % 5:   # every fifth lot gets no bids at all
                for j in range(2):
                    p = ps[(k + j) % len(ps)]
                    p.evaluate("(()=>{const g=game();if(!g.live||g.live.s>=5)return;const L=liveNow(g),me=myId();if(liveCanBid(g,L)&&L.by!==me)liveBid(Math.min(liveCash(g,me,L),(L.high||0)+%d))})()" % [1, 5, 10, 3][(k + j) % 4]); self.wait(330)
            self.hostp.evaluate("(()=>{const L=myPres.game.live;liveSave(Object.assign({},L,{ends:Date.now()-900}));hostLiveTick()})()"); self.wait(60)
            self.hostp.evaluate("(()=>{for(let i=0;i<30&&myPres.game.live.rps;i++){const L=myPres.game.live;liveSave(Object.assign({},L,{rps:Object.assign({},L.rps,{end:0})}));hostLiveTick()}})()"); self.wait(60)
        self.bug("live auction never finished"); return False
    def live_check(self):
        """Nobody has more than 5 items, nobody overspent, nothing was sold twice, and every phone agrees."""
        self.wait(700); G = self.g(); teams = [p.evaluate("JSON.stringify(liveAll(game()))") for p in self.pages if not p.is_closed()]
        self.check(len(set(teams)) == 1, "phones disagree about who won what")
        for id, t in json.loads(teams[0]).items():
            self.check(len(t) <= 5, f"a player finished the auction with {len(t)} items"); self.check(all(3 <= x["t"] <= 10 and not x.get("m") for x in t), "a dud or mystery was sold"); self.check(sum(x["bid"] for x in t) <= G["budget"], "a player spent more than they have")
        lots = [w[0] for w in G["live"]["w"]]; self.check(len(lots) == len(set(lots)), "a lot was sold twice"); return True
    def show_done(self, skip=True, timeout=60000):
        for p in self.pages:
            if p.is_closed(): continue
            p.wait_for_function("show && turnInfo().done", timeout=6000)
            if skip: p.evaluate("endShow()")
            else: p.wait_for_function("showDone(game())", timeout=timeout)
        self.wait(500)
    def vote(self, plan=None):
        """plan: {voter index: target index} into game order; default everyone votes for the first build that isn't theirs"""
        G = self.g(); order = G["order"]; ids = self.ids()
        voters = [G["judge"]] if G.get("judge") else order
        for i, v in enumerate(voters):
            p = ids.get(v)
            if not p: continue
            tgt = order[plan[i]] if plan else order[0] if (v != order[0] or len(order) == 2) else order[1]
            name = p.evaluate(f"blindOn(game()) ? blindLabel(game(), {json.dumps(tgt)}) : nameOf({json.dumps(tgt)})")
            p.locator(".bar .chips .btn", has_text=name).first.click(); self.wait(100)
        self.wait(900)
    def shot(self, p, name, full=False):
        f = f"{SHOTS}/{self.tag}-{name}.png"; p.screenshot(path=f, full_page=full); return f
    def close(self): self.b.close()
def run(tests):
    with sync_playwright() as pw:
        for t in tests:
            n = len(BUGS); t0 = time.time()
            try: t(pw)
            except Exception as e: BUGS.append(f"[{getattr(t,"__name__","t")}] CRASHED: {str(e)[:500]}"); print("  ", BUGS[-1], flush=True)
            print(f"{getattr(t,"__name__","t")}: {len(BUGS)-n} bugs ({time.time()-t0:.0f}s)", flush=True)
    print("\n".join(BUGS) or "NO BUGS"); return BUGS
