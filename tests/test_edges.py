"""Things that go wrong on game night: dropped phones, refreshes, people leaving, slow voters, small screens."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from harness import *
def cur(r): return r.ids().get(r.hostp.evaluate("turnInfo().cur"))
def drop_draft(pw):
    r = Room("drop-draft", pw); ps = r.setup(3); r.start(); r.draft(stop_after=2)
    ps[1].evaluate("__fake.drop()"); r.wait(2600)
    r.check("Reconnecting" in ps[1].inner_text("#app"), "dropped player sees no Reconnecting notice")
    ps[1].evaluate("__fake.restore()"); ps[1].wait_for_function("R.connected()", timeout=20000); r.wait(1200)
    r.check(ps[0].evaluate("playersNow().length") == 3, "host doesn't see the player come back")
    r.check(r.draft(), "draft stuck after a reconnect"); r.show_done(); r.vote(); r.check(r.g()["scoredRound"] == 1, "round not scored"); r.close()
def gone_draft(pw):
    r = Room("gone-draft", pw); ps = r.setup(3); r.start(); ps[2].close(); r.wait(800)
    t = r.draft(limit=60); r.wait(2500)
    b = ps[0].get_by_role("button", name="Go on without")
    if r.check(b.count() == 1, "host has no way to skip a player who left"):
        b.click(); r.wait(300); ps[0].get_by_role("button", name="Tap again to skip").click(); r.wait(800)
        r.check(r.draft() is True, "draft stuck after skipping"); r.show_done(); r.vote(); r.check(r.g()["scoredRound"] == 1, "round not scored after a skip")
    r.close()
def gone_sealed(pw):
    r = Room("gone-sealed", pw); ps = r.setup(3); ps[0].evaluate("setMode('auction')"); r.wait(500); r.start()
    for p in ps: p.evaluate("placeBid(3)")
    r.wait(900); before = ps[0].evaluate("JSON.stringify(auctionAll(game())[game().order[0]][0])"); ps[2].close(); r.wait(2600)
    ps[0].evaluate("placeBid(2)"); r.wait(600)
    b = ps[0].get_by_role("button", name="Go on without")
    if r.check(b.count() == 1, "host can't move on when a bidder leaves"):
        b.click(); r.wait(300); ps[0].get_by_role("button", name="Tap again to skip").click(); r.wait(600)
        r.auction(); r.auction(); r.check(ps[0].evaluate("turnInfo().done"), "sealed bids stuck after a skip")
        r.check(ps[0].evaluate("JSON.stringify(auctionAll(game())[game().order[0]][0])") == before, "skipping changed a stop that was already settled")
        r.show_done(); r.vote(); r.check(r.g()["scoredRound"] == 1, "round not scored")
    r.close()
def judge_left(pw):
    r = Room("judge-left", pw); ps = r.setup(4); ps[0].evaluate("setDecider('judge')"); r.wait(400); r.start(); r.draft(); r.show_done(); r.vote(); r.wait(400); r.start(); r.draft(); r.show_done()
    j = r.ids()[r.g()["judge"]]; r.check(j is not ps[0], "judge didn't rotate"); j.close(); r.wait(2600)
    b = ps[0].get_by_role("button", name="The judge left")
    if r.check(b.count() == 1, "stuck when the judge leaves"): b.click(); r.wait(600); r.vote(); r.check(r.g()["scoredRound"] == 2, "vote after the judge left didn't score")
    r.close()
def slow_voter(pw):
    r = Room("slow-voter", pw); ps = r.setup(4); r.start(); r.draft(); r.show_done(); G = r.g(); ids = r.ids()
    for v in G["order"][:2]: ids[v].evaluate(f"judgeVote('{G['order'][2]}')")
    r.wait(700); r.check(r.g()["scoredRound"] == 0, "scored before everyone voted")
    ps[0].get_by_role("button", name="Count the votes now").click(); r.wait(300); ps[0].get_by_role("button", name="Tap again to count").click(); r.wait(700)
    r.check(r.g()["winner"] == G["order"][2], "counting early picked the wrong winner"); r.close()
def host_leaves(pw):
    r = Room("host-leaves", pw); ps = r.setup(3); r.start(); r.draft(stop_after=2)
    ps[0].get_by_role("button", name="Leave").click(); r.wait(200); ps[0].get_by_role("button", name="Tap again to leave").click(); ps[1].wait_for_timeout(2500)
    r.check(ps[0].evaluate("state.screen") == "menu", "host didn't get back to the menu")
    hosts = [p.evaluate("iAmHost()") for p in ps[1:]]; r.check(sum(hosts) == 1, f"expected one new host right away, got {hosts}")
    r.pages = ps[1:]; r.wait(2500); h = r.hostp
    r.draft(limit=40)
    b = h.get_by_role("button", name="Go on without")
    if b.count(): b.click(); r.wait(300); h.get_by_role("button", name="Tap again to skip").click(); r.wait(700); r.draft()
    r.check(h.evaluate("turnInfo().done"), "draft stuck after the host left"); r.close()
def host_drops(pw):
    r = Room("host-drops", pw); ps = r.setup(3); r.start(); r.draft(stop_after=1); ps[0].evaluate("__fake.drop()"); ps[1].wait_for_timeout(3000)
    r.check("host lost connection" in ps[1].inner_text("#app").lower(), "players aren't told the host dropped"); r.check(not ps[1].evaluate("iAmHost()"), "someone took over too fast")
    ps[0].evaluate("__fake.restore()"); ps[0].wait_for_function("R.connected()", timeout=20000); r.wait(1500)
    r.check(ps[0].evaluate("iAmHost()") and sum(p.evaluate("iAmHost()") for p in ps) == 1, "host didn't come back as host"); r.check(r.draft(), "stuck after the host came back"); r.close()
def refresh(pw):
    r = Room("refresh", pw); ps = r.setup(3); r.start(); r.draft(stop_after=5); b4 = [p.evaluate("JSON.stringify(myPres.picks)") for p in ps]
    for p in ps[::-1]: p.reload(); p.wait_for_function("state.screen==='online' && game() && game().round===1", timeout=9000); r.wait(700)
    r.check([p.evaluate("JSON.stringify(myPres.picks)") for p in ps] == b4, "a refresh lost picks"); r.check(ps[0].evaluate("iAmHost()"), "host lost the crown on refresh")
    r.check(r.draft(), "stuck after refreshes"); r.show_done(); ps[1].reload(); ps[1].wait_for_function("state.screen==='online' && game()"); r.wait(900)
    r.check(ps[1].evaluate("showDone(game())"), "refreshing replays a reveal you already saw"); r.vote(); r.check(r.g()["scoredRound"] == 1, "not scored"); r.close()
def second_room(pw):
    r = Room("second-room", pw); ps = r.setup(2); r.start(); r.draft(); r.show_done(skip=False); r.vote(); r.wait(300)
    for p in ps[::-1]: p.evaluate("_arm={k:'leave',t:Date.now()};leaveRoom()"); p.wait_for_function("state.screen==='menu'", timeout=5000)
    r.wait(400); ps[0].fill("#nm", "Caleb"); ps[0].get_by_role("button", name="Host a game").click(); ps[0].wait_for_function("game()"); code = ps[0].evaluate("ME.code")
    ps[1].fill("#cd", code); ps[1].get_by_role("button", name="Join", exact=True).click(); ps[1].wait_for_function("state.screen==='online' && game()"); r.wait(900)
    r.start(); r.draft(); r.wait(1500)
    try: r.show_done(skip=False, timeout=25000)
    except Exception: r.bug("cards don't flip by themselves in the second room")
    r.close()
def no_room(pw):
    r = Room("no-room", pw); p = r.page("lost"); p.fill("#nm", "Al"); p.fill("#cd", "zzzz"); p.get_by_role("button", name="Join", exact=True).click(); p.wait_for_timeout(9500)
    r.check("No game in room ZZZZ" in p.inner_text("#app"), "wrong code just hangs"); p.get_by_role("button", name="Try another code").click(); p.wait_for_timeout(500); r.check(p.evaluate("state.screen") == "menu", "can't get back to the menu"); r.close()
def split(pw):
    r = Room("split", pw); AI["on"] = True; ps = r.setup(2); r.start(); r.draft(); r.show_done(); r.vote([0, 1]); r.check("You split" in ps[0].inner_text(".bar"), "no way to settle a split vote")
    ps[0].get_by_role("button", name="Flip a coin").click(); r.wait(700); G = r.g(); r.check(G["scoredRound"] == 1 and G["winner"], "coin flip didn't score")
    r.start(); r.draft(); r.show_done(); r.vote([0, 1]); ps[0].get_by_role("button", name="Ask Claude").click(); r.wait(1500); G = r.g(); r.check(G["scoredRound"] == 2 and G["winner"], "Claude tiebreak didn't score")
    r.check("expired ranch" in ps[1].inner_text("#app"), "the other player doesn't see the verdict"); r.shot(ps[1], "verdict")
    r.start(); r.draft(); r.show_done(); r.vote([0, 1]); r.vote([0, 0]) if False else ps[1].evaluate("judgeVote(game().order[0])"); ps[0].evaluate("judgeVote(game().order[0])"); r.wait(700); r.check(r.g()["scoredRound"] == 3, "changing your mind after a split doesn't score"); r.close()
def claude_down(pw):
    r = Room("claude-down", pw); AI["on"] = True; ps = r.setup(3); ps[0].evaluate("setDecider('ai')"); AI["fail"] = True; r.wait(400); r.start(); r.draft(); r.show_done(); r.wait(2500); AI["fail"] = False
    r.check("Who built it best" in ps[1].inner_text(".bar"), "no fallback vote when Claude can't judge"); r.vote(); r.check(r.g()["scoredRound"] == 1, "fallback vote didn't score"); r.close()
def timer(pw):
    r = Room("timer", pw); ps = r.setup(2); ps[0].evaluate("hostSetTimer(5)"); r.wait(400); r.start()
    ps[0].wait_for_function("turnInfo().done", timeout=75000); r.check(ps[0].evaluate("picksOf(myId()).filter(p=>p.l).length") == 5, "timer didn't hand out leftovers"); r.close()
def tv_late(pw):
    r = Room("tv", pw); AI["on"] = False; ps = r.setup(3); T = r.page("TV", 1280, 720); T.fill("#cd", r.code); T.get_by_text("Use this screen as the TV").click(); T.wait_for_function("state.screen==='online' && game()"); r.wait(700)
    r.check(ps[0].evaluate("playersNow().length") == 3, "the TV counts as a player"); r.shot(T, "lobby"); r.start(); r.wait(500); r.draft(stop_after=4); r.shot(T, "draft")
    L = r.join("Dee"); r.wait(600); r.check("in for the next round" in L.inner_text("#app"), "late joiner isn't told when they play"); r.draft(); r.wait(5000); r.shot(T, "reveal"); r.show_done(); T.evaluate("endShow()"); r.wait(1200); r.shot(T, "vote"); r.vote(); r.shot(T, "result")
    r.start(); r.check(len(r.g()["order"]) == 4, "late joiner not in round 2"); r.close()
def clocks(pw):
    r = Room("clocks", pw); ps = r.setup(3); ps[0].evaluate("setMode('live')"); ps[2].evaluate("(()=>{const o=Date.now;Date.now=()=>o()+95000})()"); r.wait(500); r.start(); [p.wait_for_function("document.querySelector('.lvt')", timeout=6000) for p in (ps[0], ps[2])]
    a, b = [p.evaluate("Math.round((+document.querySelector('.lvt').dataset.ends-Date.now())/1000)") for p in (ps[0], ps[2])]
    r.check(abs(a - b) <= 1, f"phones show different auction clocks: {a}s and {b}s"); r.close()
def twelve(pw):
    r = Room("twelve", pw); ps = r.setup(12); r.start(); r.check(len(r.g()["order"]) == 11, "should cap at 11 builders"); r.draft("cheap", limit=150); r.show_done(); r.shot(ps[1], "vote"); r.vote(); r.check(r.g()["scoredRound"] == 1, "12-player round not scored"); r.close()
def evil(pw):
    r = Room("evil", pw); ps = r.setup(2); ps[1].evaluate("setPres({name:'<img src=x onerror=window.top.__pwn=1>', emoji:'<b>x</b>'})"); r.wait(700); r.start(); r.wait(900)
    r.check(not ps[0].evaluate("window.__pwn || document.querySelectorAll('#app img').length"), "a player name can run code on other phones"); r.close()
def solo_pp(pw):
    r = Room("solo", pw); AI["on"] = True; p = r.page("solo"); r.pages = [p]
    def build():
        for i in range(5): p.locator(".pbtn:not(.used)").nth(-2 if i else 0).click(); p.wait_for_timeout(260)
        p.get_by_role("button", name="Lock in my build").click()
    p.get_by_text("Play solo").click(); p.wait_for_timeout(300); p.locator(".deck").first.click(); p.get_by_role("button", name="Start building").click(); p.wait_for_timeout(300); r.shot(p, "build"); build(); p.wait_for_timeout(1600)
    p.evaluate("soloAgain()"); p.wait_for_timeout(1500)   # leave in the middle of the reveal
    p.get_by_role("button", name="Start building").click(); p.wait_for_timeout(300); build(); p.wait_for_timeout(6000)
    r.check(p.locator(".build .n, .reveal .n").count() == 5, "solo cards don't flip after leaving a reveal early"); p.get_by_role("button", name="Ask Claude").click(); p.wait_for_timeout(700); r.check("7/10" in p.inner_text("#app"), "no solo score"); r.shot(p, "scored")
    p.evaluate("state.screen='menu';render()"); p.get_by_text("Pass and play").click(); p.wait_for_timeout(300)
    for n in ["Ann","Bo","Cy"]: p.fill("#pn", n); p.get_by_role("button", name="Add").click(); p.wait_for_timeout(150)
    r.shot(p, "ppsetup"); p.locator(".deck").first.click(); p.get_by_role("button", name="Start game").click(); p.wait_for_timeout(300); p.get_by_role("button", name="Draw a request").click(); p.get_by_role("button", name="Done, pass the phone").click(); p.wait_for_timeout(300)
    p.get_by_role("button", name="start my build").click(); p.wait_for_timeout(300); build(); p.wait_for_timeout(400)
    p.reload(); p.wait_for_timeout(600); b = p.get_by_role("button", name="Resume pass and play")
    if r.check(b.count() == 1, "a refresh loses the pass-and-play game"):
        b.click(); p.wait_for_timeout(400); r.check("Pass the phone to Bo" in p.inner_text("#app"), "resume lands on the wrong player"); r.shot(p, "handoff")
        for _ in range(2): p.get_by_role("button", name="start my build").click(); p.wait_for_timeout(300); build(); p.wait_for_timeout(400)
        p.get_by_role("button", name="Start the reveal").click(); p.wait_for_function("document.querySelectorAll('.build .n').length===15", timeout=30000); p.wait_for_timeout(900); r.shot(p, "ppreveal")
        p.get_by_role("button", name="Ask Claude").click(); p.wait_for_timeout(900); r.check(p.evaluate("state.pp.scores.Cy") == 1, "Claude's pick didn't score"); r.shot(p, "ppresult")
        p.get_by_role("button", name="Next round").click(); p.wait_for_timeout(300); p.get_by_role("button", name="← Menu").click(); p.wait_for_timeout(200); r.check(p.evaluate("state.screen") == "pp", "one tap ends the whole game"); p.get_by_role("button", name="Tap again").click(); p.wait_for_timeout(300); r.check(p.evaluate("state.screen") == "menu", "can't quit")
    r.close()
def ai_deck(pw):
    r = Room("ai-deck", pw); AI["on"] = True; ps = r.setup(2); h = ps[0]; h.fill("#th", "music"); h.get_by_role("button", name="Generate deck").click(); h.wait_for_function("!genBusy && /ready/.test(genMsg)", timeout=9000); r.wait(700)
    r.check(ps[1].evaluate("deckOf(game()).name") == "Music Mix", "the other phone doesn't get the AI deck"); r.start(); r.draft(); r.show_done(); r.vote(); r.check(r.g()["scoredRound"] == 1, "AI deck round not scored")
    h.reload(); h.wait_for_function("state.screen==='online' && game()"); r.check(h.evaluate("Object.values(DECKS).some(d=>d.name==='Music Mix' && d.ai)"), "AI deck lost on refresh"); r.close()
def asleep(pw):
    r = Room("asleep", pw); p = r.page("solo"); r.pages = [p]; p.evaluate("__fake.dropped=true"); p.fill("#nm", "Caleb"); p.get_by_role("button", name="Host a game").click()
    p.wait_for_function("/server is asleep/.test(document.getElementById('app').innerText)", timeout=9000); r.shot(p, "menu"); p.evaluate("__fake.dropped=false"); p.get_by_role("button", name="Host a game").click(); p.wait_for_function("state.screen==='online'", timeout=9000); r.close()
ALL = [asleep, drop_draft, gone_draft, gone_sealed, judge_left, slow_voter, host_leaves, host_drops, refresh, second_room, no_room, split, claude_down, timer, tv_late, clocks, twelve, evil, solo_pp, ai_deck]
if __name__ == "__main__":
    want = sys.argv[1:]; sys.exit(1 if run([t for t in ALL if not want or t.__name__ in want]) else 0)
