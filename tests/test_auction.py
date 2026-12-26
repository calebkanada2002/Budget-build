"""Things that can go wrong in a live auction."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from harness import *
def open_room(pw, tag, n, deck="nba_all"):
    r = Room(tag, pw); ps = r.setup(n); ps[0].evaluate(f"hostSetDeck('{deck}');setMode('live')"); r.wait(500); r.check(r.start(), "auction didn't start"); return r, ps
def up(r):   # wait for bidding to open on every phone
    for p in r.pages:
        if not p.is_closed(): p.wait_for_function("(()=>{const g=game();return g&&g.live&&Date.now()>=liveOpens(liveNow(g))&&document.querySelector('.lotcount')})()", timeout=9000)
def high(p): return p.evaluate("(()=>{const L=liveNow(game());return [L.high,L.by]})()")
def race(pw):
    r, ps = open_room(pw, "race", 4)
    for k in range(4):
        up(r); n = r.g()["live"]["n"]
        for p in ps: p.evaluate("setTimeout(()=>liveBid(7),20)")
        r.wait(1900); hs = [high(p) for p in ps]; r.check(all(h == hs[0] for h in hs) and hs[0][0] == 7, f"four $7 bids at once: phones disagree {hs}")
        r.hostp.wait_for_function(f"game().live.n!=={n}||game().live.fin", timeout=12000)
    r.check(all(w[2] == 7 for w in r.g()["live"]["w"]), "wrong price charged"); r.close()
def realtime(pw):
    r, ps = open_room(pw, "realtime", 3); up(r); t = time.time(); ps[1].locator(".bids .pbtn").first.click(); r.wait(300)
    r.check("Your bid" in ps[1].inner_text(".lot"), "my bid isn't shown right away"); r.check(high(ps[2])[0] == 1, "bid took over 300ms to reach the others")
    ps[2].wait_for_timeout(3000); ps[2].locator(".bids .pbtn").nth(1).click(); r.wait(2900); r.check(not r.g()["live"]["last"], "a late bid didn't restart the clock")
    ps[0].wait_for_function("document.querySelector('.lvt')&&/Going once/.test(document.querySelector('.lvt').textContent)", timeout=4000); ps[0].wait_for_function("document.querySelector('.lvt')&&/Going twice/.test(document.querySelector('.lvt').textContent)", timeout=2500)
    ps[0].wait_for_function("game().live.last", timeout=4000); L = r.g()["live"]; r.check(L["last"][2] == 3 and L["last"][3] == "sold", f"wrong sale {L['last']}"); r.wait(400)
    for p in ps: r.check("$3" in p.inner_text(".soldcard"), f"{p.who} doesn't see who won")
    r.check("$22 left" in ps[2].inner_text(".bar"), "money not taken off"); r.close()
def passes(pw):
    r, ps = open_room(pw, "passes", 3); up(r); t = time.time(); ps[1].locator(".bids .pbtn").first.click(); r.wait(300); [ps[i].locator(".passbtn").click() for i in (0, 2)]
    ps[0].wait_for_function("game().live.last", timeout=4000); r.check(time.time() - t < 4, "doesn't sell early when everyone else is out"); r.check(r.g()["live"]["last"][3] == "sold", "not sold")
    up(r); n = r.g()["live"]["n"]; t = time.time()
    for p in ps:
        if p.locator(".passbtn").count(): p.locator(".passbtn").click()
    ps[0].wait_for_function(f"game().live.n!=={n}", timeout=4000); r.check(r.g()["live"]["last"][3] == "bin", "a pick nobody wants should go in the bin"); r.close()
def broke(pw):
    r, ps = open_room(pw, "broke", 2); up(r); b = ps[1].locator(".allin"); b.click(); r.check("Sure?" in b.inner_text(), "all in needs a second tap"); b.click(); r.wait(500); r.check(high(ps[0])[0] == 25, "all in didn't go through")
    ps[0].wait_for_function("game().live.last", timeout=3500); r.live(); r.check(r.g()["live"]["s"] == 5, "auction stuck after someone went broke"); r.wait(400)
    r.check("Biggest buy" in ps[0].inner_text("#app"), "no deals line"); r.vote(); r.wait(400); r.check(r.g()["scoredRound"] == 1, "not scored"); r.close()
def silent(pw):
    r, ps = open_room(pw, "silent", 3); r.live(style="silent"); G = r.g(); r.check(G["live"]["w"] == [], "someone was handed a player nobody bid on"); r.close()
def lost_bid(pw):
    r, ps = open_room(pw, "lost-bid", 3); up(r); ps[1].evaluate("R.emit=()=>{}"); ps[1].evaluate("liveBid(12)"); r.wait(2300); r.check(all(high(p)[0] == 12 for p in ps), f"a bid was lost: {[high(p) for p in ps]}")
    ps[0].evaluate("R.emit=()=>{}"); ps[2].evaluate("liveBid(20)"); r.wait(1300); r.check(all(high(p)[0] == 20 for p in ps), f"the price didn't reach everyone: {[high(p) for p in ps]}"); r.close()
def drops(pw):
    r, ps = open_room(pw, "drops", 4); up(r); ps[2].evaluate("liveBid(9)"); r.wait(500); ps[2].close(); ps[0].wait_for_function("game().live.last", timeout=14000); r.check(r.g()["live"]["last"][3] == "sold", "a sale was lost when the winner's phone dropped")
    r.live(); r.wait(300); r.check(r.g()["live"]["s"] == 5, "auction stuck after a player left"); r.close()
def host_goes(pw):
    r, ps = open_room(pw, "host-goes", 3); up(r); ps[1].evaluate("liveBid(14)"); r.wait(400); ps[0].evaluate("_arm={k:'leave',t:Date.now()};leaveRoom()"); ps[1].wait_for_timeout(2600); r.pages = ps[1:]
    r.check(sum(p.evaluate("iAmHost()") for p in r.pages) == 1, "no new host"); r.check(high(ps[2])[0] == 14, "the bid was lost with the host"); h = r.hostp; h.wait_for_function("game().live.last", timeout=14000); r.live(); r.check(r.g()["live"]["s"] == 5, "auction stuck after the host left"); r.close()
def refreshes(pw):
    r, ps = open_room(pw, "refreshes", 3); up(r); ps[1].evaluate("liveBid(8)"); r.wait(500)
    for p in (ps[2], ps[0]): p.reload(); p.wait_for_function("state.screen==='online' && game() && game().live", timeout=9000)
    r.wait(700); r.check(r.live(), "auction stuck after refreshes"); r.close()
def eleven(pw):
    r, ps = open_room(pw, "eleven", 11, "pizza"); G = r.g(); r.check(len(G["live"]["q"]) == 40, f"{len(G['live']['q'])} picks for 11 players"); r.live(style="silent"); r.wait(500); r.shot(ps[3], "vote"); r.close()
def queue(pw):
    r = Room("queue", pw); p = r.host(); bad = p.evaluate("""(()=>{const out=[],keys=Object.keys(DECKS).filter(k=>/_(cur|ret|all)$/.test(k)).concat(['pizza']);
      const real=new Set();for(const k of keys)if(k!=='pizza')DECKS[k].cats.forEach(c=>c.o.forEach((x,i)=>{[x,...(c.a[i]||[])].forEach(y=>{if(i>=8)real.add(y)})}));
      for(const key of keys)for(let n=2;n<=11;n++)for(let k=0;k<20;k++){const d=jitter(DECKS[key],'t'+k+n),q=liveQueue(n,'x'+n+k,d),names=q.map(x=>{const [s,i]=x.split('.');if(+i>7)out.push('dud '+key);return d.cats[s].o[i]});
      if(new Set(names).size!==names.length)out.push('same twice '+key);names.forEach(x=>{if(NOT_PLAYERS.has(x)||/mystery/i.test(x))out.push('not a player '+x)});if(q.length<Math.min(20,n*3))out.push('short '+key+' '+n+' '+q.length)}return [...new Set(out)].slice(0,8)})()"""); r.check(not bad, f"bad running order: {bad}")
    r.check(p.evaluate("isRoster(DECKS.nfl_cur)&&!isRoster(DECKS.pizza)&&!isRoster(DECKS.nba_fran)"), "player decks not recognized"); r.close()
ALL = [queue, race, realtime, passes, broke, silent, lost_bid, drops, host_goes, refreshes, eleven]
if __name__ == "__main__":
    want = sys.argv[1:]; sys.exit(1 if run([t for t in ALL if not want or t.__name__ in want]) else 0)
