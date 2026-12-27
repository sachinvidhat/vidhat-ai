// Extra buttons for the chat page: model notes on hover, screen share, live talk. Everything stays on this PC.
(() => {
  let stream = null, live = false;
  const css = document.createElement('style');
  css.textContent = `#xtip{position:fixed;z-index:99999;max-width:300px;padding:8px 11px;border-radius:8px;background:#222;color:#fff;font:13px/1.4 system-ui;pointer-events:none;display:none;box-shadow:0 4px 16px #0005}
.xon{background:#c62828!important;color:#fff!important}
@media(min-width:1500px){.max-w-3xl,.assistant-response,.agent-trace{max-width:62rem!important}}
.markdown-content hr{margin:1.1rem 0 .6rem!important}.markdown-content hr~p,.markdown-content hr~p *{font-size:.86em;font-style:normal;opacity:.85}.markdown-content hr~p *{font-size:1em;opacity:1}
#xsay{position:fixed;left:50%;transform:translateX(-50%);bottom:110px;z-index:40;font:13px system-ui;max-width:320px;padding:6px 10px;border-radius:8px;background:#222;color:#fff;display:none}`;
  document.head.append(css);
  const el = (t, id, text) => { const e = document.createElement(t); if (id) e.id = id; if (text) e.textContent = text; return e; };
  const tip = el('div', 'xtip'), say = el('div', 'xsay'); document.body.append(tip, say);
  // the two buttons live in the message box; the page redraws them, so find them fresh each time
  const paint = () => { for (const [n, on] of [['share', !!stream], ['live', live]]) document.querySelectorAll(`[data-x=${n}]`).forEach((b) => b.classList.toggle('xon', on)); };
  document.addEventListener('click', (e) => { const b = e.target.closest?.('[data-x]'); if (!b) return; e.preventDefault(); b.dataset.x === 'share' ? share() : talk(); }, true);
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

  // 3. Screen share: a still picture is added when you press Enter or the send button
  let video = null, passing = false;
  const stopShare = () => { stream?.getTracks().forEach((t) => t.stop()); stream = null; paint(); };
  const share = async () => {
    if (stream) return stopShare();
    try { stream = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: false }); } catch { return; }
    video = document.createElement('video'); video.srcObject = stream; video.muted = true; await video.play();
    stream.getVideoTracks()[0].onended = stopShare; paint(); note('Sharing: a picture of it goes with each message'); setTimeout(() => note(''), 4000);
  };
  const snap = async () => {
    const k = Math.min(1, 1600 / video.videoWidth), c = document.createElement('canvas'); c.width = video.videoWidth * k; c.height = video.videoHeight * k;
    c.getContext('2d').drawImage(video, 0, 0, c.width, c.height);
    const b = await new Promise((r) => c.toBlob(r, 'image/jpeg', 0.85)); attach(new File([b], 'screen.jpg', { type: 'image/jpeg' })); await wait(700);
  };
  document.addEventListener('keydown', async (e) => {
    if (!stream || passing || e.key !== 'Enter' || e.shiftKey || e.isComposing || !box()?.contains(e.target) || !box().innerText.trim()) return;
    e.preventDefault(); e.stopImmediatePropagation(); await snap(); passing = true; enter(); passing = false;
  }, true);

  // 4. Live talk: listen, send, read the answer aloud, listen again
  let mic = null;
  const hear = async () => {
    const ac = new AudioContext(), an = ac.createAnalyser(), buf = new Float32Array(1024); an.fftSize = 1024; ac.createMediaStreamSource(mic).connect(an);
    const rec = new MediaRecorder(mic), parts = []; rec.ondataavailable = (e) => parts.push(e.data); const ended = new Promise((r) => (rec.onstop = r));
    const level = () => { an.getFloatTimeDomainData(buf); return Math.sqrt(buf.reduce((s, x) => s + x * x, 0) / buf.length); };
    let floor = 1; for (let i = 0; i < 6; i++) { await wait(50); floor = Math.min(floor, level() || 1); }
    const bar = Math.max(0.012, Math.min(0.06, floor * 3)); rec.start(); let spoke = 0, quiet = 0; const t0 = Date.now();
    while (live && Date.now() - t0 < 60000) { await wait(50); if (level() > bar) { spoke++; quiet = 0; } else quiet++; if (spoke > 5 && quiet > 24) break; if (spoke <= 5 && quiet > 400) break; }
    rec.stop(); await ended; ac.close(); return spoke > 5 ? new Blob(parts, { type: rec.mimeType }) : null;
  };
  const speak = (t) => new Promise((done) => {
    t = t.replace(/```[\s\S]*?```/g, ' code, shown on screen. ').replace(/[*_#`|>]/g, ' ').trim(); if (!t) return done();
    const hi = /[\u0900-\u097F]/.test(t), vs = speechSynthesis.getVoices().filter((v) => v.localService);   // Windows voices only, never online ones
    const v = vs.find((v) => v.lang.startsWith(hi ? 'hi' : 'en-IN')) || vs.find((v) => v.lang.startsWith('en')) || vs[0];
    if (!v) { note('No Windows voice found'); return done(); }
    const bits = t.match(/[^.!?।\n]+[.!?।\n]*/g) || [t]; let left = bits.length;
    for (const b of bits) { const u = new SpeechSynthesisUtterance(b); u.voice = v; u.lang = v.lang; u.onend = u.onerror = () => { if (--left <= 0) done(); }; speechSynthesis.speak(u); }
  });
  const replies = () => [...document.querySelectorAll('[aria-label^="Assistant message"]')];
  const stopLive = () => { live = false; speechSynthesis.cancel(); mic?.getTracks().forEach((t) => t.stop()); mic = null; paint(); };
  const talk = async () => {
    if (live) { stopLive(); return note(''); }
    try { mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } }); } catch { return note('The browser did not allow the microphone'); }
    live = true; paint(); speechSynthesis.getVoices();
    while (live) {
      note('Listening...'); const clip = await hear(); if (!live) break; if (!clip) continue;
      note('Writing down what you said...'); const f = new FormData(); f.append('file', clip, 'talk.webm');
      const r = await fetch('/v1/audio/transcriptions', { method: 'POST', body: f }).then((x) => x.json()).catch((e) => ({ error: { message: String(e) } }));
      if (r.error) { stopLive(); return note(r.error.message); } if (!r.text || !live) continue;
      const before = replies().length; type(r.text); await wait(150); if (stream) await snap(); passing = true; enter(); passing = false; note('Thinking...');
      let last = '', same = 0; const t0 = Date.now();
      while (live && Date.now() - t0 < 600000) { await wait(300); const a = replies(); const m = a.length > before ? a[a.length - 1] : null; const t = m ? [...m.querySelectorAll('.markdown-content')].map((x) => x.innerText).join('\n').trim() : ''; same = t && t === last && m.querySelector('[aria-label=Regenerate]') ? same + 1 : 0; last = t; if (same > 4) break; }
      last = last.replace(/\n\s*(Checked against|Not checked against|Used):[\s\S]*$/, '').replace(/\n\s*Not checked against any source[\s\S]*$/, ''); if (live && last) { note('Speaking...'); await speak(last); }
    }
    note('');
  };
})();
