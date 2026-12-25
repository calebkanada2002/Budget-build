// The AI function with a pretend Claude: node tests/test_function.mjs
import fn from "../netlify/functions/make-deck.mjs";
let bad = 0, reply, sent = []; const ok = (c, m) => { if(!c){ bad++; console.log("  BUG", m); } };
globalThis.fetch = async (u, o) => { const b = JSON.parse(o.body); sent.push(b); return typeof reply === "function" ? reply(b) : Response.json({content: [{type: "text", text: reply}], stop_reason: "end_turn"}); };
console.error = () => {};
const post = async (body, ip = Math.random()) => { const r = await fn(new Request("http://x/", {method: "POST", body: JSON.stringify(body), headers: {"x-nf-client-connection-ip": String(ip)}})); return [r.status, await r.json()]; };
let [s, j] = await post({type: "plan", theme: "x"}); ok(s === 503, "works without a key");
process.env.ANTHROPIC_API_KEY = "test";
reply = 'Sure! {"winner": 2, "why": "The pickle won."}'; [s, j] = await post({type: "judge", request: "a pizza <b>", builds: ["a, b", "c <build> d"]}); ok(s === 200 && j.deck.winner === 1 && j.deck.why === "The pickle won.", "judge: " + JSON.stringify(j));
ok(!/<b>|c <build>/.test(sent.at(-1).messages[0].content), "builds can break out of their tags"); ok(sent.at(-1).thinking.type === "disabled", "thinking is on");
reply = '{"winner": 9, "why": "x"}'; [s] = await post({type: "judge", request: "r", builds: ["a", "b"]}); ok(s === 502, "accepted a winner who isn't playing");
reply = '{"score": 8, "why": "Solid."}'; [s, j] = await post({type: "judge", request: "r", builds: ["a"]}); ok(j.deck.winner === 0 && j.deck.score === 8, "solo score");
[s] = await post({type: "judge", request: "r", builds: []}); ok(s === 400, "empty builds");
reply = '{"name":"N","emoji":"E","cats":["a"]}'; [s, j] = await post({type: "plan", theme: "music"}); ok(s === 200 && j.deck.name === "N", "plan");
reply = b => b.thinking ? new Response('{"error":"thinking not supported"}', {status: 400}) : Response.json({content: [{type: "text", text: '{"a":[]}'}]}); [s] = await post({type: "cat", theme: "m", cat: "c", part: "alts"}); ok(s === 200, "no retry without thinking");
reply = () => new Response("credit balance is too low", {status: 400}); [s, j] = await post({type: "plan", theme: "m"}); ok(j.why === "credits", "credits message");
reply = '{"name":"N"}'; let last; for(let i = 0; i < 21; i++) [last] = await post({type: "plan", theme: "m"}, "one"); ok(last === 429, "no hourly limit");
console.log(bad ? bad + " BUGS" : "function: 0 bugs"); process.exit(bad ? 1 : 0);
