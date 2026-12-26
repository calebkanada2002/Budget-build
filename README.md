# Budget Build: your own website

This folder is the whole game. When it's set up, anyone can open your link, type a name and a room code, and play. Nobody needs an account. AI decks (✨ topics, "Make your own deck" and 🏠 Home Team) run through your own Claude API key, which stays hidden on the server.

You'll use three free services:

| Service | What it does | Cost |
|---|---|---|
| **Supabase** | Keeps everyone's phones in sync during a game | Free |
| **GitHub** | Stores the game files | Free |
| **Netlify** | Hosts the website and runs the AI helper | Free |
| **Anthropic (Claude API)** | Writes AI decks and judges rounds | Pay per use (small); set a monthly limit |

Setup takes about 20–30 minutes the first time.

---

## Step 1: Supabase (online rooms)

1. Go to **supabase.com** and sign up.
2. Click **New project**. Name it anything (for example, `budget-build`), choose a database password and pick the region closest to you. Wait a minute while it sets up.
3. Open **Project Settings → API Keys** (on some accounts it's **Project Settings → API**).
4. Copy two things:
   - **Project URL** (looks like `https://abcd1234.supabase.co`)
   - The **publishable** key (starts with `sb_publishable_`). If you only see an **anon public** key, use that one.
5. Open **`config.js`** in this folder with any text editor and paste them in:

```js
window.BB_CONFIG = {
  SUPABASE_URL: "https://abcd1234.supabase.co",
  SUPABASE_KEY: "sb_publishable_..."
};
```

These two values are meant to be public. They only let browsers join game rooms. Never put your **secret** or **service_role** key here.

> Free Supabase projects pause after about a week with no activity. The game then says "The online server is asleep." Log in to Supabase, open the project and restore it. To keep it from pausing, open the project in the Supabase dashboard when they email you a warning, or move it to a paid plan, which never pauses.

## Step 2: GitHub (store the files)

1. Go to **github.com** and sign up.
2. Click **+ → New repository**. Name it `budget-build` and click **Create repository**.
3. Click **uploading an existing file**.
4. Drag in **everything in this folder**, including the **`vendor`** and **`netlify`** folders. Keep the folder structure: the AI helper must stay at `netlify/functions/make-deck.mjs`.
5. Click **Commit changes**.

## Step 3: Netlify (put it online)

1. Go to **netlify.com** and sign up with your GitHub account.
2. Click **Add new site → Import an existing project → GitHub** and choose `budget-build`.
3. Leave the build settings as they are (the `netlify.toml` file handles them) and click **Deploy**.
4. After about a minute you'll get a link like `https://something-random.netlify.app`. You can rename it under **Site configuration → Change site name**, for example `budgetbuild-youth.netlify.app`.

The game now works for one-phone and online play. Next, turn on AI decks.

## Step 4: Claude API key (AI decks)

1. Go to **console.anthropic.com** and sign up.
2. Under **Billing**, add a small amount of credit. Under **Limits**, set a **monthly spend limit** you're comfortable with.
3. Under **API Keys**, click **Create Key** and copy it. It starts with `sk-ant-`. Keep it private.
4. In Netlify, open your site, then **Site configuration → Environment variables → Add a variable**:
   - Key: `ANTHROPIC_API_KEY`
   - Value: your `sk-ant-...` key
5. Optional: add `GAME_PASSWORD` with any word, like `potluck`. Players will then have to type it before generating AI decks, so strangers who find your link can't use up your credit.
6. Go to **Deploys → Trigger deploy → Deploy site** so the new settings take effect.

The ✨ and 🏠 Home Team options now appear in the game.

**Optional settings** (also environment variables):

| Name | What it does | Default |
|---|---|---|
| `ANTHROPIC_MODEL` | Which Claude model writes decks | `claude-haiku-5-5` |
| `MAX_DECKS_PER_HOUR` | AI decks each player can make per hour | `20` |
| `MAX_JUDGES_PER_HOUR` | Rounds Claude can judge per player per hour | `60` |

---

## Playing

- **Host:** open the link, type your name and tap **Host a game**. Share the 4-letter code.
- **Players:** open the same link, type a name and the code and tap **Join**.
- **TV:** open the link on a laptop or smart TV, type the code and tap **Use this screen as the TV**.
- **One phone:** tap **Pass and play** to hand one device around, or **Play solo**.

**Three ways to play** (the host picks in the lobby):

- **🔁 Draft:** take turns claiming prices, $1 to $10. Each price goes to one player.
- **🔨 Auction:** everyone gets the same money ($25, $50 or $100). One pick goes up at a time, and the highest bid takes it. No positions, duds or mysteries: you only get what you win, up to 5. If nobody bids, two people sometimes play rock paper scissors (at most twice an auction) and the loser takes it for free.
- **🤫 Secret bids:** everyone bids in secret at each stop, and the top bid gets the best item.

**Who picks the winner:** everyone votes, one player judges, or 🤖 Claude judges.

## Making changes later

Edit a file on GitHub (open it and click the ✏️ pencil), then commit. Netlify redeploys automatically in about a minute.

| To change | Edit |
|---|---|
| Decks, requests and sports goals | `decks.js` |
| Screens and rules | `index.html` |
| What Claude is told | `netlify/functions/make-deck.mjs` |

Packs you write, edit or make with AI are saved in that browser only. In online games, the host's packs are shared with the room automatically.

## If something doesn't work

- **"The online server is asleep":** restore the Supabase project (see Step 1).
- **"Can't reach online play":** check that `config.js` has your Supabase URL and key, with the quotes kept.
- **No ✨ options:** check that `ANTHROPIC_API_KEY` is set in Netlify and that you redeployed after adding it.
- **"Couldn't make that deck":** check your Anthropic credit and spend limit. In Netlify, open **Logs → Functions → make-deck** to see the error.

## Tests

The `tests` folder plays real games in Chrome with a pretend online service and a pretend Claude. It needs Python with Playwright, plus Node.

```
python3 tests/test_modes.py      # full games in every mode
python3 tests/test_auction.py    # tough auction moments
python3 tests/test_edges.py      # dropped phones, refreshes, slow voters
python3 tests/test_offline.py    # opens without internet
node tests/test_function.mjs     # the AI helper
```
