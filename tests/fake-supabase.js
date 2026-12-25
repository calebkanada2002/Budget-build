// Stand-in for Supabase Realtime: pages in one browser talk over BroadcastChannel.
(function(){
  const LAT = () => 30 + Math.random() * 60;
  // The real service delivers the first presence message quickly, but later changes take seconds. Copy that.
  const SLOW = () => 1500 + Math.random() * 1500;
  const F = window.__fake = {dropped: false, chans: [], tracks: 0};
  function makeChannel(name, opts){
    const key = opts.config.presence.key, bc = new BroadcastChannel("fake-" + name), state = {}, sync = [], cast = [];
    let statusCb = null, mine = null, alive = true, waiting = 0, calls = [];
    const post = m => { if(alive && !F.dropped) bc.postMessage(m); };
    const fire = () => setTimeout(() => sync.forEach(f => f()), 5);
    const ch = {
      on(type, filter, cb){ if(type === "presence") sync.push(cb); else cast.push({ev: filter.event, cb}); return ch; },
      subscribe(cb){ statusCb = cb; setTimeout(() => { if(!alive) return; if(F.dropped){ cb("TIMED_OUT"); return; } post({t: "hello"}); cb("SUBSCRIBED"); }, LAT()); return ch; },
      presenceState(){ const o = {}; Object.keys(state).forEach(k => o[k] = [state[k]]); if(mine) o[key] = [mine]; return JSON.parse(JSON.stringify(o)); },
      track: async obj => { if(!alive || F.dropped) throw new Error("closed"); F.tracks++;
        // The real service cuts off anyone who sends more than 5 presence updates in 30 seconds
        const now = Date.now(); calls = calls.filter(t => now - t < 30000); calls.push(now);
        if(calls.length > 5){ F.kicked = (F.kicked || 0) + 1; console.error("KICKED: too many presence updates"); if(statusCb) statusCb("CLOSED"); post({t: "leave", key}); alive = false; bc.close(); throw new Error("rate"); } const first = !mine; mine = JSON.parse(JSON.stringify(obj)); if(first) setTimeout(() => post({t: "track", key, meta: mine}), LAT()); else if(!waiting) waiting = setTimeout(() => { waiting = 0; if(mine) post({t: "track", key, meta: mine}); }, SLOW()); fire(); return "ok"; },
      untrack: async () => { mine = null; post({t: "leave", key}); fire(); },
      send: async m => { setTimeout(() => post({t: "bc", event: m.event, payload: m.payload}), LAT()); return "ok"; },
      _status: s => statusCb && statusCb(s), _kill(){ if(!alive) return; if(F.dropped) bc.postMessage({t: "leave", key}); else post({t: "leave", key}); alive = false; bc.close(); }
    };
    bc.onmessage = e => {
      if(!alive || F.dropped) return; const m = e.data;
      if(m.t === "hello"){ if(mine) post({t: "track", key, meta: mine}); }
      else if(m.t === "track"){ state[m.key] = m.meta; fire(); }
      else if(m.t === "leave"){ delete state[m.key]; fire(); }
      else if(m.t === "bc") cast.forEach(h => { if(h.ev === "*" || h.ev === m.event) h.cb({event: m.event, payload: m.payload}); });
    };
    addEventListener("pagehide", () => post({t: "leave", key}));
    F.chans.push(ch); return ch;
  }
  F.drop = () => { F.dropped = true; F.chans.forEach(c => { c._status("CLOSED"); c._kill(); }); };
  F.restore = () => { F.dropped = false; };
  window.supabase = {createClient: () => ({channel: makeChannel, removeChannel: async c => { try { c._kill(); } catch(e){} }})};
})();
