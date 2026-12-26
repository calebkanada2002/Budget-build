"""Full online games, every mode, from the lobby to a champion and Play again."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from harness import *
def check_cards(r, ps, G, k):
    txts = [p.evaluate("[...document.querySelectorAll('.build .n')].map(e=>e.textContent).join('|')") for p in ps]
    r.check(len(set(txts)) == 1, f"round {k+1}: phones show different builds")
    if G["mode"] != "live": r.check(txts[0].count("|") == 5 * len(G["order"]) - 1, f"round {k+1}: {txts[0].count('|')+1} cards shown, expected {5*len(G['order'])}")
def game(pw, n, mode="draft", decider="all", blind=False, target=3, shots=False):
    r = Room(f"{mode}-{n}-{decider}", pw); AI["on"] = decider == "ai"
    ps = r.setup(n); h = ps[0]
    h.evaluate(f"setMode('{mode}'); setDecider('{decider}'); hostSetTarget({target})")
    if blind: h.evaluate("setBlind()")
    r.wait(700)
    for k in range(8):
        if not r.start():
            break
        G = r.g(); r.check(len(G["order"]) == n - (1 if G["judge"] else 0), f"round {k+1}: wrong number of builders {len(G['order'])}")
        for p in ps: r.check(p.evaluate("game().round") == G["round"], f"{p.who} is on the wrong round")
        {"draft": lambda: r.draft(["mid","cheap","rich"][k % 3]), "auction": r.auction, "live": r.live}[mode]()
        r.wait(500); r.show_done(skip=k > 0 or n > 3)
        if decider != "ai": check_cards(r, ps, G, k)
        if decider == "ai": r.hostp.wait_for_function("game().scoredRound===game().round", timeout=15000)
        else: r.vote()
        G = r.g()
        if not r.check(G["scoredRound"] == G["round"], f"round {k+1} never scored: {h.evaluate('JSON.stringify(votesIn(game()))')}"): break
        for p in ps: r.check("Round" in p.inner_text("#app"), f"{p.who} has no result banner")
        ps[1].evaluate(f"voteAward('chaos', '{[x for x in G['order'] if x != ps[1].evaluate('myId()')][0]}')"); r.wait(500)
    G = r.g()
    if r.check(G.get("champion"), f"no champion, scores {G['scores']}"):
        r.wait(600)
        for p in ps: r.check("Game over" in p.inner_text("#app"), f"{p.who} doesn't see the champion")
        h.get_by_role("button", name="Play again").click(); r.wait(900)
        for p in ps: r.check("tie" not in p.inner_text("#app").lower() and "winner" not in p.inner_text("#app").lower(), f"{p.who} sees an old result after Play again")
        r.check(r.start() and r.hostp.evaluate("rd(game())") == 1, "Play again doesn't restart at round 1")
    r.close()
def draft3(pw): game(pw, 3)
def draft2(pw): game(pw, 2)
def draft6(pw): game(pw, 6)
def judge4blind(pw): game(pw, 4, decider="judge", blind=True)
def claude3(pw): game(pw, 3, decider="ai")
def sealed3(pw): game(pw, 3, "auction")
def sealed4judge(pw): game(pw, 4, "auction", "judge")
def live3(pw): game(pw, 3, "live")
def live2(pw): game(pw, 2, "live")
def live6judge(pw): game(pw, 6, "live", "judge", target=2)
def live4claude(pw): game(pw, 4, "live", "ai", target=2)
if __name__ == "__main__":
    all_ = [draft3, draft2, draft6, judge4blind, claude3, sealed3, sealed4judge, live3, live2, live6judge, live4claude]
    want = sys.argv[1:]; sys.exit(1 if run([t for t in all_ if not want or t.__name__ in want]) else 0)
