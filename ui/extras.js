// Extra buttons for the chat page: model notes on hover, screen share, live talk. Everything stays on this PC.
(() => {
  let stream = null, live = false;
  const incog = sessionStorage.getItem('incognito') === '1';
  const css = document.createElement('style');
  css.textContent = `#xtip{position:fixed;z-index:99999;max-width:300px;padding:8px 11px;border-radius:8px;background:#222;color:#fff;font:13px/1.4 system-ui;pointer-events:none;display:none;box-shadow:0 4px 16px #0005}
.xon{background:#c62828!important;color:#fff!important}
@media(min-width:1500px){.max-w-3xl,.assistant-response,.agent-trace{max-width:62rem!important}}
.markdown-content hr{margin:1.1rem 0 .6rem!important}.markdown-content hr~p,.markdown-content hr~p *{font-size:.86em;font-style:normal;opacity:.85}.markdown-content hr~p *{font-size:1em;opacity:1}
#xlive{position:fixed;right:18px;bottom:18px;z-index:9999;width:370px;max-width:calc(100vw - 24px);border-radius:16px;background:var(--card,#fff);color:var(--card-foreground,#222);border:1px solid var(--border,#ccc);box-shadow:0 12px 40px #0004;font:14px/1.45 system-ui;overflow:hidden;display:flex;flex-direction:column}
#xlive.pip{position:static;width:100%;height:100vh;border:0;border-radius:0;box-shadow:none}
#xlive header{display:flex;align-items:center;gap:10px;padding:12px 14px 6px}#xlive header b{flex:1;font-size:15px}
#xlive .orb{width:14px;height:14px;border-radius:50%;background:#9aa;transition:transform .08s}#xlive .orb.listening{background:#2e9e5b}#xlive .orb.thinking{background:#d99a2b}#xlive .orb.speaking{background:#3b78e7}#xlive .orb.off{background:#c0392b}
#xlive .state{padding:0 14px 6px;opacity:.75;font-size:13px}#xlive .log{overflow:auto;max-height:260px;min-height:74px;padding:4px 14px;flex:1}
#xlive .log p{margin:0 0 8px}#xlive .log .me{opacity:.65}#xlive .shot{width:100%;max-height:96px;object-fit:contain;background:#0002;border-radius:8px;margin:0 0 6px}
#xlive footer{display:flex;flex-wrap:wrap;gap:6px;padding:8px 12px 12px;border-top:1px solid var(--border,#ddd)}#xlive input{flex:1 1 100%;padding:8px 10px;border-radius:9px;border:1px solid var(--border,#ccc);background:transparent;color:inherit;font:inherit}
#xlive button{border:1px solid var(--border,#ccc);background:transparent;color:inherit;border-radius:9px;padding:6px 10px;font:13px system-ui;cursor:pointer}#xlive button:hover{background:#8882}#xlive button.on{background:#2e9e5b;color:#fff;border-color:#2e9e5b}#xlive button.end{background:#c0392b;color:#fff;border-color:#c0392b;margin-left:auto}
#xpriv{position:fixed;top:12px;right:16px;z-index:45;display:flex;align-items:center;gap:7px;min-width:34px;height:34px;padding:0 8px;border-radius:17px;border:1px solid var(--border,#ccc);background:var(--card,#fff);color:var(--muted-foreground,#666);cursor:pointer;font:13px system-ui}#xpriv.on{color:#2e7d4f;border-color:#2e7d4f}#xpriv span:empty{display:none}
#xprivm{position:fixed;top:52px;right:16px;z-index:46;width:310px;border-radius:14px;border:1px solid var(--border,#ccc);background:var(--card,#fff);color:var(--card-foreground,#222);box-shadow:0 12px 36px #0003;padding:6px;display:none;font:14px/1.35 system-ui}#xprivm.open{display:block}
#xprivm button{display:block;width:100%;text-align:left;border:0;background:none;color:inherit;border-radius:9px;padding:9px 10px;cursor:pointer;font:inherit}#xprivm button:hover{background:#8881}#xprivm b{font-weight:600}#xprivm small{display:block;opacity:.65;font-size:12px}#xprivm i{float:right;font-style:normal;font-size:12px;opacity:.7}#xprivm .on i{color:#2e7d4f;opacity:1;font-weight:600}#xprivm .red b{color:#c0392b}
video.xvid{display:block;max-width:min(100%,640px);max-height:70vh;border-radius:12px;margin:8px 0}
#xsay{position:fixed;left:50%;transform:translateX(-50%);bottom:110px;z-index:40;font:13px system-ui;max-width:320px;padding:6px 10px;border-radius:8px;background:#222;color:#fff;display:none}`;
  document.head.append(css);
  const el = (t, id, text) => { const e = document.createElement(t); if (id) e.id = id; if (text) e.textContent = text; return e; };
  const tip = el('div', 'xtip'), say = el('div', 'xsay'); document.body.append(tip, say);
  // the two buttons live in the message box; the page redraws them, so find them fresh each time
  const paint = () => { for (const [n, on] of [['share', !!stream], ['live', live]]) document.querySelectorAll(`[data-x=${n}]`).forEach((b) => b.classList.toggle('xon', on)); };
  document.addEventListener('click', (e) => { const b = e.target.closest?.('[data-x]'); if (!b) return; e.preventDefault(); b.dataset.x === 'share' ? openLive(true) : openLive(false); }, true);
  setInterval(() => paint(), 500);
  const note = (t) => { say.textContent = t || ''; say.style.display = t ? 'block' : 'none'; };
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));

  // 1. What each model is best for
  let about = {}, over = null; setInterval(() => { if (over && !over.matches(':hover')) { over = null; tip.style.display = 'none'; } }, 400);
  const load = () => fetch('/v1/models').then((r) => r.json()).then((d) => { about = Object.fromEntries(d.data.map((m) => [m.id, m.about]).filter((x) => x[1])); }).catch(() => {});
  load(); setInterval(load, 60000);
  document.addEventListener('mouseover', (e) => {
    let n = e.target, hit = null;
    if (!(n instanceof Element) || !n.closest('[role=dialog],[role=listbox],[data-slot=input-area]') || n.closest('[role=textbox]')) { tip.style.display = 'none'; return; }
    for (let i = 0; n && i < 7 && !hit; i++, n = n.parentElement) {
      const t = (n.textContent || '').trim() + ' ' + (n.getAttribute('title') || '');
      if (t.length > 160) break;
      hit = Object.keys(about).sort((a, b) => b.length - a.length).find((k) => t.includes(k));
    }
    if (!hit) { tip.style.display = 'none'; return; }
    over = e.target; tip.textContent = about[hit]; tip.style.display = 'block';
    const w = tip.offsetWidth, h = tip.offsetHeight, x = e.clientX - w - 18;
    tip.style.left = Math.max(8, x > 8 ? x : Math.min(e.clientX + 18, innerWidth - w - 8)) + 'px'; tip.style.top = Math.max(8, Math.min(e.clientY - h / 2, innerHeight - h - 8)) + 'px';
  }, true);
  // the plus menu: say plainly what "Add files" takes
  new MutationObserver(() => {
    for (const m of document.querySelectorAll('[role=menuitem]')) for (const c of m.querySelectorAll('*')) if (!c.children.length && c.textContent.trim() === 'Add files') c.textContent = 'Add pictures, videos, PDFs or files';
  }).observe(document.body, { childList: true, subtree: true });

  // 2. The message box
  const box = () => document.querySelector('[data-slot=input-area] [role=textbox]');
  const type = (t) => { const b = box(); b.focus(); document.execCommand('insertText', false, t); };
  const enter = () => box().dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, bubbles: true, cancelable: true }));
  const attach = (f) => { const d = new DataTransfer(); d.items.add(f); box().dispatchEvent(new ClipboardEvent('paste', { clipboardData: d, bubbles: true, cancelable: true })); };

  // 3. Videos made here play in the chat
  const films = () => document.querySelectorAll('.markdown-content a[href*="/jobs/"]').forEach((a) => {
    if (!/\.(mp4|webm)$/i.test(a.pathname) || a.search || a.dataset.film) return; a.dataset.film = 1;
    const v = el('video'); v.className = 'xvid'; v.controls = true; v.loop = true; v.preload = 'metadata'; v.src = a.getAttribute('href'); a.after(v);
  });
  setInterval(films, 700);

  // Privacy: incognito chats, the internet switch, private search, delete for good
  const shield = el('button', 'xpriv'), menu = el('div', 'xprivm'); shield.type = 'button'; shield.title = 'Privacy'; shield.setAttribute('aria-label', 'Privacy');
  shield.innerHTML = '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/></svg><span></span>';
  menu.innerHTML = '<button data-p="incognito"><b>New incognito chat</b><small>Kept in memory only. Closing the tab removes it and its files.</small></button><button data-p="offline"><b>No internet</b><i></i><small>Nothing can be looked up. Chat, pictures, videos and voice still work.</small></button><button data-p="tor"><b>Private search</b><i></i><small>Searches go through the Tor network: websites see the search words, but not who asks. Slower.</small></button><button data-p="wipe" class="red"><b>Delete everything</b><small>All chats, everything made in them (AI files\\Jobs) and the AI\'s memory. Not into the bin, no copy.</small></button>';
  document.body.append(shield, menu); let sw = {}, sure = 0;
  const showSw = () => {
    for (const k of ['offline', 'tor']) { const b = menu.querySelector(`[data-p=${k}]`); b.classList.toggle('on', !!sw[k]); b.querySelector('i').textContent = !sw[k] ? 'off' : k === 'tor' && !sw.tor_ready ? 'connecting' : 'on'; }
    shield.querySelector('span').textContent = [incog && 'Incognito', sw.offline ? 'No internet' : sw.tor && 'Private search'].filter(Boolean).join(' · '); shield.classList.toggle('on', !!(incog || sw.offline || sw.tor));
  };
  const setSw = (o = {}) => fetch('/switches', { method: 'POST', body: JSON.stringify(o) }).then((r) => r.json()).then((d) => { sw = d; showSw(); if (sw.tor && !sw.tor_ready && !sw.offline) setTimeout(setSw, 2000); }).catch(() => {});
  setSw(); shield.onclick = () => { menu.classList.toggle('open'); sure = 0; menu.querySelector('[data-p=wipe] b').textContent = 'Delete everything'; setSw(); };
  document.addEventListener('pointerdown', (e) => { if (!menu.contains(e.target) && !shield.contains(e.target)) menu.classList.remove('open'); }, true);
  menu.onclick = async (e) => {
    const k = e.target.closest('[data-p]')?.dataset.p; if (!k) return;
    if (k === 'incognito') { window.open('/?incognito', '_blank', 'noopener'); menu.classList.remove('open'); } else if (k !== 'wipe') setSw({ [k]: !sw[k] });
    else if (!sure) { sure = 1; menu.querySelector('[data-p=wipe] b').textContent = 'Click again to delete everything'; }
    else {
      await fetch('/forget', { method: 'POST', body: JSON.stringify({ all: true }) }); const L = indexedDB.databases ? await indexedDB.databases() : [];
      await Promise.all(L.map((d) => new Promise((r) => { const q = indexedDB.deleteDatabase(d.name); q.onsuccess = q.onerror = q.onblocked = r; }))); location.href = '/'; location.reload();
    }
  };

  // 4. Live: talk with the AI, and let it look at the screen and guide. Voice, screen and answers stay on this PC.
  let win = null, mic = null, ac = null, node = null, ears = null, video = null, turn = 0, pipWin = null;
  let talking = false, thinking = false, muted = false, talk = [], playing = [], playAt = 0, abort = null, tuned = '';
  const $ = (c) => win.querySelector(c);
  const state = (k, t) => { if (!win) return; $('.orb').className = 'orb ' + k; $('.state').textContent = t; };
  const idle = () => state(muted || !mic ? 'off' : 'listening', !mic ? 'Type below. No microphone is on.' : muted ? 'Microphone is off' : 'Listening. Just speak.');
  const line = (who, t) => { const p = el('p'); p.className = who; p.textContent = t; $('.log').append(p); $('.log').scrollTop = 1e9; return p; };

  // the microphone, cut into sentences. An audio worklet keeps running when this page is behind other windows
  const WORK = 'registerProcessor("ears",class extends AudioWorkletProcessor{constructor(){super();this.b=[];this.n=0}process(i){const c=i[0][0];if(c){this.b.push(c.slice());this.n+=c.length;if(this.n>=800){const o=new Float32Array(this.n);let k=0;for(const x of this.b){o.set(x,k);k+=x.length}this.port.postMessage(o,[o.buffer]);this.b=[];this.n=0}}return true}})';
  const wav = (parts, rate) => {
    const n = parts.reduce((s, x) => s + x.length, 0), b = new DataView(new ArrayBuffer(44 + n * 2)), w = (o, t) => [...t].forEach((c, i) => b.setUint8(o + i, c.charCodeAt(0)));
    w(0, 'RIFF'); b.setUint32(4, 36 + n * 2, true); w(8, 'WAVEfmt '); b.setUint32(16, 16, true); b.setUint16(20, 1, true); b.setUint16(22, 1, true); b.setUint32(24, rate, true); b.setUint32(28, rate * 2, true); b.setUint16(32, 2, true); b.setUint16(34, 16, true); w(36, 'data'); b.setUint32(40, n * 2, true);
    let o = 44; for (const p of parts) for (const x of p) { b.setInt16(o, Math.max(-1, Math.min(1, x)) * 32767, true); o += 2; } return new Blob([b], { type: 'audio/wav' });
  };
  const listen = async () => {
    mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    await ac.audioWorklet.addModule(URL.createObjectURL(new Blob([WORK], { type: 'text/javascript' })));
    node = new AudioWorkletNode(ac, 'ears'); ac.createMediaStreamSource(mic).connect(node);
    let floor = 0.004, pre = [], clip = [], loud = 0, quiet = 0, on = false;
    node.port.onmessage = ({ data }) => {
      if (muted || !win) { on = false; clip = []; return; }
      const ms = data.length / ac.sampleRate * 1000; let e = 0; for (const x of data) e += x * x; e = Math.sqrt(e / data.length);
      const bar = Math.max(0.010, floor * 3.2) * (talking ? 2.2 : 1), hit = e > bar;   // it must be louder to interrupt, so the loudspeaker does not do it
      if (!on) floor = floor * 0.97 + Math.min(e, floor * 3 + 0.001) * 0.03;
      $('.orb').style.transform = `scale(${1 + Math.min(1.2, e * 14)})`;
      if (!on) { pre.push(data); if (pre.length > 24) pre.shift(); loud = hit ? loud + ms : Math.max(0, loud - ms * 1.5); if (loud > (talking ? 320 : 130)) { on = true; clip = pre; pre = []; quiet = 0; if (talking || thinking) hush(); state('listening', 'I am listening...'); } return; }
      clip.push(data); quiet = hit ? 0 : quiet + ms; const len = clip.length * ms;
      if (quiet > 850 || len > 45000) { const c = clip; on = false; clip = []; loud = 0; heard(wav(c, ac.sampleRate)); }
    };
  };
  const heard = async (blob) => {
    const my = ++turn; state('thinking', 'Writing down what you said...'); const f = new FormData(); f.append('file', blob, 'talk.wav');
    const r = await fetch('/v1/audio/transcriptions', { method: 'POST', body: f }).then((x) => x.json()).catch((e) => ({ error: { message: String(e) } }));
    if (my !== turn || !win) return; if (r.error) return state('off', r.error.message); const t = (r.text || '').trim(); if (t.length < 2) return idle(); say_(t);
  };

  // the voice: one sentence at a time, the next one is made while this one is spoken
  const hush = () => { turn++; abort?.abort(); playing.forEach((s) => { try { s.onended = null; s.stop(); } catch {} }); playing = []; playAt = 0; speechSynthesis.cancel(); talking = thinking = false; };
  const plain = (t) => t.replace(/```[\s\S]*?```/g, ' ').replace(/https?:\/\/\S+/g, '').replace(/[*_#`|>\[\]]/g, ' ').replace(/\s+/g, ' ').trim();
  const windowsVoice = (t) => new Promise((done) => {
    const hi = /[\u0900-\u097F]/.test(t), vs = speechSynthesis.getVoices().filter((v) => v.localService), v = vs.find((v) => v.lang.startsWith(hi ? 'hi' : 'en-IN')) || vs.find((v) => v.lang.startsWith('en')) || vs[0]; if (!v) return done(false);   // Windows voices only, never online ones
    const u = new SpeechSynthesisUtterance(t); u.voice = v; u.lang = v.lang; u.onend = u.onerror = () => done(true); speechSynthesis.speak(u);
  });
  const speaker = (my) => {
    let chain = Promise.resolve(); const ends = [];
    return {
      add: (t) => {
        t = plain(t); if (!t) return; const got = tuned === 'windows' ? null : fetch('/speak', { method: 'POST', body: JSON.stringify({ text: t }) }).then((r) => r.ok ? r.arrayBuffer() : null).catch(() => null);
        chain = chain.then(async () => {
          const b = got && await got; if (my !== turn || !win) return; talking = true; state('speaking', 'Speaking. Talk to interrupt me.');
          if (!b) { if (!await windowsVoice(t)) state('off', 'No voice was found on this PC'); return; }
          const a = await ac.decodeAudioData(b); if (my !== turn) return; const s = ac.createBufferSource(); s.buffer = a; s.connect(ac.destination); playAt = Math.max(ac.currentTime + 0.03, playAt); s.start(playAt); playAt += a.duration + 0.12; playing.push(s); window.__spoken = (window.__spoken || 0) + a.duration; ends.push(new Promise((r) => { s.onended = r; }));
        });
      },
      end: async () => { await chain; await Promise.all(ends); if (my === turn && win) { talking = false; playing = []; idle(); } },
    };
  };

  // the screen
  const frame = () => {
    if (!stream || !video?.videoWidth) return ''; const k = Math.min(1, 1600 / video.videoWidth), c = el('canvas'); c.width = video.videoWidth * k; c.height = video.videoHeight * k; c.getContext('2d').drawImage(video, 0, 0, c.width, c.height); return c.toDataURL('image/jpeg', 0.85);
  };
  const stopShare = () => { stream?.getTracks().forEach((t) => t.stop()); stream = null; if (win) { $('.shot').style.display = 'none'; $('.share').classList.remove('on'); $('.share').textContent = 'Share screen'; } paint(); };
  const share = async () => {
    if (stream) return stopShare();
    try { stream = await navigator.mediaDevices.getDisplayMedia({ video: { frameRate: 5 }, audio: false }); } catch { return idle(); }
    video = el('video'); video.srcObject = stream; video.muted = true; await video.play(); stream.getVideoTracks()[0].onended = stopShare; $('.share').classList.add('on'); $('.share').textContent = 'Stop sharing'; paint();
    for (let i = 0; i < 20 && !video.videoWidth; i++) await wait(100);
    ask('(I have just shared my screen with you. Say in one short sentence what you see open, then ask me what I want to do.)', 'One moment, I am looking at your screen.');
  };

  // one turn: my words and the screen go to the AI on this PC, its words come back and are spoken
  const say_ = (t) => { line('me', t); ask(t); };
  const ask = async (t, lead) => {
    const my = ++turn; hush(); const now = ++turn; thinking = true; abort = new AbortController(); state('thinking', stream ? 'Looking at your screen...' : 'Thinking...');
    const pic = frame(), sp = speaker(now); if (lead) { line('ai', lead); sp.add(lead); } if (pic) { $('.shot').src = pic; $('.shot').style.display = 'block'; }
    talk.push({ role: 'user', content: t }); const messages = talk.slice(-13).map((m) => ({ ...m })); if (pic) messages[messages.length - 1].content = [{ type: 'image_url', image_url: { url: pic } }, { type: 'text', text: t }];
    let all = '', rest = '', p = null;
    try {
      const r = await fetch('/live', { method: 'POST', signal: abort.signal, headers: { 'Content-Type': 'application/json', ...(incog ? { 'X-Incognito': '1' } : {}) }, body: JSON.stringify({ messages, screen: !!pic }) });
      if (!r.ok) throw new Error((await r.json()).error?.message || r.status); const rd = r.body.getReader(), dec = new TextDecoder(); let buf = '';
      for (;;) {
        const { done, value } = await rd.read(); if (done) break; buf += dec.decode(value, { stream: true }); const L = buf.split('\n'); buf = L.pop();
        for (const l of L) { if (!l.startsWith('data: {')) continue; const d = JSON.parse(l.slice(6)); if (d.error) throw new Error(d.error.message || 'error'); const x = d.choices?.[0]?.delta?.content; if (!x || now !== turn) continue; all += x; rest += x; if (!p) p = line('ai', ''); p.textContent = plain(all); $('.log').scrollTop = 1e9;
          let m; while ((m = rest.match(/^([\s\S]{12,}?[.!?।])\s+/))) { sp.add(m[1]); rest = rest.slice(m[0].length); } }
      }
      if (now !== turn) return; thinking = false; sp.add(rest); talk.push({ role: 'assistant', content: all }); if (!all.trim()) idle(); await sp.end();
    } catch (e) { if (now === turn && win) { thinking = false; state('off', 'It did not work: ' + e.message); } if (talk.at(-1)?.role === 'user') talk.pop(); }
  };

  const closeLive = () => { hush(); stopShare(); mic?.getTracks().forEach((t) => t.stop()); mic = null; ac?.close(); ac = null; pipWin?.close(); pipWin = null; win?.remove(); win = null; talk = []; live = false; paint(); };
  const onTop = async () => {   // a small window that stays above all other programs
    if (pipWin) return pipWin.close(); if (!window.documentPictureInPicture) return state('off', 'This browser has no window that stays on top');
    pipWin = await documentPictureInPicture.requestWindow({ width: 360, height: 420 }); for (const s of document.querySelectorAll('style,link[rel=stylesheet]')) pipWin.document.head.append(s.cloneNode(true)); pipWin.document.documentElement.className = document.documentElement.className; pipWin.document.body.style.margin = '0'; win.classList.add('pip'); pipWin.document.body.append(win); $('.top').textContent = 'Back to the page';
    pipWin.addEventListener('pagehide', () => { pipWin = null; if (win) { win.classList.remove('pip'); document.body.append(win); $('.top').textContent = 'Keep on top'; } });
  };
  const openLive = async (withScreen) => {
    if (win) { if (withScreen) return share(); return closeLive(); }
    win = el('div', 'xlive'); win.innerHTML = '<header><span class="orb"></span><b>Live</b></header><div class="state"></div><div class="log"><img class="shot" alt="What the AI sees" style="display:none"></div><footer><input placeholder="Or type here and press Enter" aria-label="Type to Live"><button class="share" type="button">Share screen</button><button class="mute" type="button">Microphone off</button><button class="top" type="button">Keep on top</button><button class="end" type="button">End</button></footer>'; document.body.append(win); live = true; paint();
    $('.share').onclick = share; $('.end').onclick = closeLive; $('.top').onclick = () => onTop().catch((e) => state('off', e.message)); $('.mute').onclick = () => { muted = !muted; $('.mute').textContent = muted ? 'Microphone on' : 'Microphone off'; idle(); };
    $('input').onkeydown = (e) => { e.stopPropagation(); if (e.key === 'Enter' && e.target.value.trim()) { const t = e.target.value.trim(); e.target.value = ''; say_(t); } };
    ac = new AudioContext(); ac.resume(); muted = false; fetch('/speak', { method: 'POST', body: JSON.stringify({ text: 'Hi.' }) }).catch(() => {});   // wakes the voice up
    state('thinking', 'Starting...'); const shared = withScreen ? share() : null;
    try { await listen(); } catch { mic = null; line('ai', 'The browser did not give me the microphone. Click the icon left of the address, allow the microphone and open Live again. You can also type; I will still answer aloud.'); }
    await shared; if (win && !withScreen) { fetch('/live', { method: 'POST', body: JSON.stringify({ warm: true }) }).catch(() => {}); hush(); const sp = speaker(++turn), hi = 'Hi, I am listening. How can I help?'; line('ai', hi); sp.add(hi); sp.end(); }
  };
})();
