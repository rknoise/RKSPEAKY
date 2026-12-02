const $ = id => document.getElementById(id);
const MAXCHARS = 200000;
let api = null, engines = [], dirty = true, hasAudio = false, polling = null, busy = false;
let actx = null, analyser = null, freq = null;
const audio = $('player');

function toast(msg, err) {
  const t = $('toast'); t.textContent = msg; t.className = 'show' + (err ? ' err' : '');
  clearTimeout(toast._t); toast._t = setTimeout(() => t.className = '', err ? 7000 : 3500);
}
function setStatus(txt, kind) {
  $('stext').textContent = txt; $('dot').className = 'dot' + (kind ? ' ' + kind : '');
}
const fmt = s => { s = Math.max(0, s || 0); return Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0'); };

window.addEventListener('pywebviewready', init);

async function init() {
  api = window.pywebview.api;
  const r = await api.init();
  engines = r.engines;
  $('dict').value = r.dictionary;
  const s = r.settings || {};
  const sel = $('engine');
  engines.forEach(e => {
    const o = document.createElement('option');
    o.value = e.id; o.textContent = e.label + (e.available ? '' : '  (nincs telepítve)');
    sel.appendChild(o);
  });
  const first = engines.find(e => e.available);
  sel.value = (s.engine && engines.find(e => e.id === s.engine)) ? s.engine : (first ? first.id : engines[0].id);
  ['speed', 'volume', 'style', 'pause_sentence', 'pause_para', 'seed', 'format', 'srate', 'norm'].forEach(k => { if (s[k] !== undefined) $(k).value = s[k]; });
  ['normalize', 'join_lines', 'srt'].forEach(k => { if (s[k] !== undefined) $(k).checked = s[k]; });
  $('text').value = s.text || '';
  updSliders(); updCount();
  await loadVoices(s.voice);
  drawIdle();
}

async function loadVoices(want) {
  const e = $('engine').value;
  const meta = engines.find(x => x.id === e);
  $('enginenote').textContent = meta ? (meta.online ? '⚠ ' : 'ℹ ') + meta.note : '';
  const sel = $('voice'); sel.innerHTML = '';
  if (!meta || !meta.available) { sel.innerHTML = '<option>– nincs telepítve –</option>'; return; }
  setStatus('Hangok betöltése…', 'busy');
  const r = await api.get_voices(e);
  setStatus('Kész');
  if (!r.ok) { sel.innerHTML = '<option>–</option>'; toast(r.error, true); return; }
  r.voices.forEach(v => { const o = document.createElement('option'); o.value = v.id; o.textContent = v.label; sel.appendChild(o); });
  if (!r.voices.length) { sel.innerHTML = '<option value="">– tölts hozzá hangmintát –</option>'; }
  if (want && [...sel.options].some(o => o.value === want)) sel.value = want;
}

function collect() {
  return {
    engine: $('engine').value, voice: $('voice').value, speed: parseFloat($('speed').value),
    style: $('style').value, text: $('text').value,
    opts: {
      pause_sentence: +$('pause_sentence').value, pause_para: +$('pause_para').value, seed: +$('seed').value,
      normalize: $('normalize').checked, join_lines: $('join_lines').checked
    }
  };
}
function persist() {
  const p = collect();
  api && api.save_settings({
    engine: p.engine, voice: p.voice, speed: p.speed, volume: +$('volume').value, style: p.style,
    pause_sentence: p.opts.pause_sentence, pause_para: p.opts.pause_para, seed: p.opts.seed,
    normalize: p.opts.normalize, join_lines: p.opts.join_lines, srt: $('srt').checked,
    format: $('format').value, srate: $('srate').value, norm: $('norm').value, text: p.text.slice(0, 300000)
  });
}
const markDirty = () => { dirty = true; persist(); };

function updSliders() {
  $('speedv').textContent = parseFloat($('speed').value).toFixed(2).replace(/0$/, '') + 'x';
  $('volumev').textContent = $('volume').value + '%'; audio.volume = $('volume').value / 100;
}
function updCount() {
  const t = $('text'); if (t.value.length > MAXCHARS) t.value = t.value.slice(0, MAXCHARS);
  $('count').textContent = t.value.length.toLocaleString('hu-HU') + ' / ' + MAXCHARS.toLocaleString('hu-HU') + ' karakter';
}

$('engine').onchange = async () => { markDirty(); await loadVoices(); markDirty(); };
['voice', 'style', 'pause_sentence', 'pause_para', 'seed', 'normalize', 'join_lines'].forEach(k => $(k).addEventListener('change', markDirty));
['srt', 'format', 'srate', 'norm'].forEach(k => $(k).addEventListener('change', persist));
$('speed').oninput = () => { updSliders(); }; $('speed').onchange = markDirty;
$('volume').oninput = () => { updSliders(); persist(); };
$('text').oninput = () => { updCount(); dirty = true; clearTimeout(init._t); init._t = setTimeout(persist, 800); };
let dtm; $('dict').oninput = () => { dirty = true; clearTimeout(dtm); dtm = setTimeout(() => api.save_dictionary($('dict').value), 500); };
$('advbtn').onclick = () => { $('adv').classList.toggle('hidden'); $('advbtn').classList.toggle('open'); };
$('clear').onclick = () => { $('text').value = ''; updCount(); markDirty(); };
$('wmin').onclick = () => api.win_minimize(); $('wmax').onclick = () => api.win_maximize(); $('wclose').onclick = () => api.win_close();
$('openvoices').onclick = () => api.open_folder('voices'); $('openout').onclick = () => api.open_folder('outputs');
$('freevram').onclick = async () => { await api.free_vram(); toast('Modellek felszabadítva (VRAM üres).'); };
$('addvoice').onclick = async () => {
  const r = await api.add_voice_sample();
  if (r.ok) { toast('Hangminta hozzáadva: ' + r.name + '. Tipp: tegyél mellé egy ' + r.name + '.txt átiratot az F5/VoxCPM modellekhez.'); await loadVoices($('voice').value); }
  else if (r.error) toast(r.error, true);
};
$('loadtxt').onclick = async () => {
  const r = await api.load_text();
  if (r.ok) { $('text').value = r.text; updCount(); markDirty(); toast('Betöltve: ' + r.name); }
};
$('paste').onclick = async () => {
  const r = await api.read_clipboard();
  if (r.ok) { $('text').value = r.text; updCount(); markDirty(); } else toast('A vágólap üres vagy nem szöveg.', true);
};

// ---------- generálás
function startPolling(after) {
  busy = true; setStatus('Generálás…', 'busy'); $('bar').style.width = '0';
  $('progress').classList.remove('hidden'); $('progress').classList.add('indet'); $('plabel').textContent = 'Indítás…';
  clearInterval(polling);
  polling = setInterval(async () => {
    const p = await api.progress();
    if (p.state === 'running') {
      const el = p.elapsed ? ' (' + p.elapsed + ' mp)' : '';
      if (p.pct > 0) {
        $('progress').classList.remove('indet'); $('bar').style.width = p.pct + '%';
        $('plabel').textContent = p.pct + '% – ' + p.msg + el;
      } else if (p.dl != null) {
        $('progress').classList.remove('indet'); $('bar').style.width = p.dl + '%';
        $('plabel').textContent = 'Modell letöltése: ' + p.dl + '%' + el;
      } else {
        $('progress').classList.add('indet'); $('plabel').textContent = p.msg + el;
      }
      setStatus(p.msg, 'busy');
    } else {
      clearInterval(polling); busy = false;
      $('progress').classList.add('hidden'); $('progress').classList.remove('indet');
      if (p.state === 'done') {
        audio.src = p.url + '?t=' + Date.now(); hasAudio = true; dirty = false; setStatus(p.msg);
        $('time').textContent = '0:00 / ' + fmt(p.duration);
        after && after(true);
      } else if (p.state === 'error') { setStatus('Hiba', 'err'); toast(p.error, true); after && after(false); showLog(); }
      else { setStatus(p.msg); after && after(false); }
      $('bar').style.width = '0';
    }
  }, 350);
}
async function generate(after) {
  if (busy) return;
  const p = collect();
  if (!p.text.trim()) { toast('Írj be vagy tölts be szöveget.', true); return; }
  const r = await api.generate(p);
  if (!r.ok) { toast(r.error, true); return; }
  startPolling(after);
}
function ensureAudioCtx() {
  try {
    if (!actx) {
      actx = new (window.AudioContext || window.webkitAudioContext)();
      const src = actx.createMediaElementSource(audio);
      analyser = actx.createAnalyser(); analyser.fftSize = 128; freq = new Uint8Array(analyser.frequencyBinCount);
      src.connect(analyser); analyser.connect(actx.destination);
    }
    if (actx.state === 'suspended') actx.resume();
  } catch (e) { analyser = null; }
}
$('play').onclick = async () => {
  ensureAudioCtx();
  if (hasAudio && !dirty) { audio.play(); return; }
  generate(ok => { if (ok) { ensureAudioCtx(); audio.play(); } });
};
$('pause').onclick = () => audio.pause();
$('stop').onclick = () => { if (busy) api.cancel(); audio.pause(); try { audio.currentTime = 0; } catch (e) { } };
$('save').onclick = async () => {
  const doSave = async () => {
    const r = await api.save_audio({ format: $('format').value, sample_rate: +$('srate').value, norm: $('norm').value, srt: $('srt').checked });
    if (r.ok) toast('Mentve: ' + r.path); else if (r.error && r.error !== 'Mégse') toast(r.error, true);
  };
  if (hasAudio && !dirty) return doSave();
  generate(ok => { if (ok) doSave(); });
};
audio.onended = () => { try { audio.currentTime = 0; } catch (e) { } };
audio.ontimeupdate = () => { $('time').textContent = fmt(audio.currentTime) + ' / ' + fmt(audio.duration); };

// ---------- hullámforma
const cv = $('wave'), cx = cv.getContext('2d');
const BARS = 34, idle = Array.from({ length: BARS }, (_, i) => 0.18 + 0.7 * Math.abs(Math.sin(i * 0.55) * Math.cos(i * 0.21)));
function draw(vals) {
  const w = cv.width, h = cv.height, bw = w / BARS;
  cx.clearRect(0, 0, w, h); cx.fillStyle = '#5dff1a'; cx.shadowColor = '#5dff1a'; cx.shadowBlur = 6;
  vals.forEach((v, i) => { const bh = Math.max(3, v * h); cx.fillRect(i * bw + 1.5, (h - bh) / 2, bw - 3, bh); });
}
function drawIdle() { draw(idle); }
(function loop() {
  if (!audio.paused && analyser) {
    analyser.getByteFrequencyData(freq);
    draw(Array.from({ length: BARS }, (_, i) => Math.min(1, (freq[Math.floor(i * freq.length * 0.7 / BARS)] || 0) / 255 * 1.1)));
  } else if (!audio.paused) draw(idle.map(v => v * (0.5 + Math.random() * 0.8)));
  else if (!busy) drawIdle();
  requestAnimationFrame(loop);
})();

// ---------- napló ablak
async function showLog() {
  $('logwin').classList.remove('hidden');
  const r = await api.get_log($('engine').value);
  $('logtext').textContent = r.text; $('logtext').scrollTop = $('logtext').scrollHeight;
}
$('logbtn').onclick = showLog; $('logrefresh').onclick = showLog;
$('logclose').onclick = () => $('logwin').classList.add('hidden');
$('logcopy').onclick = async () => {
  try { await navigator.clipboard.writeText($('logtext').textContent); toast('Napló a vágólapra másolva.'); }
  catch (e) { const r = document.createRange(); r.selectNodeContents($('logtext')); const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r); document.execCommand('copy'); toast('Napló a vágólapra másolva.'); }
};
$('toast').onclick = () => { if ($('toast').classList.contains('err')) showLog(); };
$('toast').style.pointerEvents = 'auto'; $('toast').title = 'Kattints a részletes naplóért';
$('stext').onclick = () => { if ($('dot').classList.contains('err')) showLog(); };

$('savedict').onclick = async () => {
  await api.save_dictionary($('dict').value); dirty = true;
  const n = $('dict').value.split('\n').filter(l => l.includes('=') && !l.trim().startsWith('#')).length;
  toast('Szótár mentve – ' + n + ' szabály él a következő generálástól.');
};
