"""RKspeaky – lokális magyar TTS asztali program (pywebview UI + külön motor-folyamatok)."""
import datetime
import json
import mimetypes
import os
import re
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

APP = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(APP)
sys.path.insert(0, APP)

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402

import audio_tools as at  # noqa: E402
from engine_host import ENGINES, EngineHost  # noqa: E402
from normalize_hu import build_units, parse_dictionary  # noqa: E402

UI_DIR = os.path.join(APP, "ui")
CACHE = os.path.join(ROOT, "cache")
VOICES = os.path.join(ROOT, "voices")
OUTPUTS = os.path.join(ROOT, "outputs")
LOGS = os.path.join(ROOT, "logs")
SETTINGS = os.path.join(ROOT, "settings.json")
DICT_FILE = os.path.join(ROOT, "pronunciation.txt")
for d in (CACHE, VOICES, OUTPUTS, LOGS):
    os.makedirs(d, exist_ok=True)

DEFAULT_DICT = """# Kiejtési szótár – soronként: szó=ahogy kiejtendő
# Példák (töröld a #-ot a használathoz):
# YouTube=júcsúb
# Windows=vindous
# RTX=ár té ix
# Nvidia=envidia
"""
AUDIO_EXT = (".wav", ".flac", ".ogg", ".mp3")
if not os.path.exists(DICT_FILE):
    with open(DICT_FILE, "w", encoding="utf-8") as _f:
        _f.write(DEFAULT_DICT)


def _crash(exc_type, exc, tb):
    with open(os.path.join(LOGS, "app.log"), "a", encoding="utf-8") as f:
        f.write(time.strftime("%F %T ") + "".join(traceback.format_exception(exc_type, exc, tb)) + "\n")


sys.excepthook = _crash


# ------------------------------------------------------------------ helyi HTTP szerver (UI + hang, Range-támogatással)
class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _resolve(self):
        p = unquote(urlparse(self.path).path)
        if p in ("", "/"):
            p = "/index.html"
        base, rel = (CACHE, p[len("/audio/"):]) if p.startswith("/audio/") else (UI_DIR, p.lstrip("/"))
        full = os.path.realpath(os.path.join(base, rel))
        if not full.startswith(os.path.realpath(base)) or not os.path.isfile(full):
            return None
        return full

    def do_GET(self):
        full = self._resolve()
        if not full:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        size = os.path.getsize(full)
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        start, end, code = 0, size - 1, 200
        rng = self.headers.get("Range")
        if rng:
            m = re.match(r"bytes=(\d*)-(\d*)", rng)
            if m:
                if m.group(1):
                    start = int(m.group(1))
                    end = int(m.group(2)) if m.group(2) else size - 1
                elif m.group(2):
                    start = max(0, size - int(m.group(2)))
                end = min(end, size - 1)
                code = 206
        length = end - start + 1
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-store")
        if code == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        try:
            with open(full, "rb") as f:
                f.seek(start)
                left = length
                while left > 0:
                    chunk = f.read(min(65536, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (ConnectionError, OSError):
            pass


def start_server():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv.server_address[1]


# ------------------------------------------------------------------ JS API
class Api:
    """Csak a publikus metódusok látszanak a JS oldalon; az állapot _-es attribútumokban van."""

    def __init__(self):
        self._window = None
        self._hosts = {}
        self._lock = threading.Lock()
        self._cancel = threading.Event()
        self._state = {"state": "idle", "pct": 0, "msg": "Kész", "url": None, "duration": 0, "error": None}
        self._last = None
        self._maxed = False
        self._cur = None
        self._t0 = 0.0

    # ---- segédek
    def _set(self, **kw):
        with self._lock:
            self._state.update(kw)

    def _host(self, key):
        if key not in self._hosts:
            self._hosts[key] = EngineHost(ROOT, key, on_log=lambda m: self._set(msg=m))
        return self._hosts[key]

    def _clones(self):
        out = []
        for fn in sorted(os.listdir(VOICES)):
            stem, ext = os.path.splitext(fn)
            if ext.lower() in AUDIO_EXT:
                txt = os.path.join(VOICES, stem + ".txt")
                text = ""
                if os.path.exists(txt):
                    with open(txt, encoding="utf-8-sig") as f:
                        text = f.read().strip()
                out.append({"name": stem, "wav": os.path.join(VOICES, fn), "text": text})
        return out

    def _dialog(self, kind, **kw):
        import webview
        fd = getattr(webview, "FileDialog", None)
        const = getattr(fd, kind) if fd else getattr(webview, kind + "_DIALOG")
        return self._window.create_file_dialog(const, **kw)

    # ---- indulás
    def init(self):
        s = {}
        if os.path.exists(SETTINGS):
            try:
                with open(SETTINGS, encoding="utf-8") as f:
                    s = json.load(f)
            except Exception:
                s = {}
        if not os.path.exists(DICT_FILE):
            with open(DICT_FILE, "w", encoding="utf-8") as f:
                f.write(DEFAULT_DICT)
        with open(DICT_FILE, encoding="utf-8") as f:
            dic = f.read()
        engines = []
        for k, v in ENGINES.items():
            engines.append({"id": k, "label": v["label"], "note": v["note"], "online": v["online"],
                            "clone": v["clone"], "available": self._host(k).available()})
        return {"engines": engines, "settings": s, "dictionary": dic}

    def save_settings(self, d):
        with open(SETTINGS, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        return True

    def save_dictionary(self, raw):
        with open(DICT_FILE, "w", encoding="utf-8") as f:
            f.write(raw)
        return True

    def get_voices(self, engine):
        try:
            h = self._host(engine)
            if not h.available():
                return {"ok": False, "error": "A motor nincs telepítve (install.bat)."}
            r = h.call({"cmd": "voices", "clones": self._clones()})
            return {"ok": True, "voices": r["voices"]}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    # ---- generálás
    def generate(self, p):
        with self._lock:
            if self._state["state"] == "running":
                return {"ok": False, "error": "Már folyamatban van egy generálás."}
        text = (p.get("text") or "").strip()
        if not text:
            return {"ok": False, "error": "Írj be vagy tölts be szöveget."}
        eng = p.get("engine")
        if eng not in ENGINES or not self._host(eng).available():
            return {"ok": False, "error": "Ez a motor nincs telepítve (futtasd az install.bat-ot)."}
        self._cancel.clear()
        self._cur, self._t0 = eng, time.time()
        self._set(state="running", pct=0, msg="Szöveg előkészítése…", error=None, url=None, dl=None)
        threading.Thread(target=self._job, args=(p,), daemon=True).start()
        return {"ok": True}

    def _job(self, p):
        try:
            o = p.get("opts", {})
            eng = p["engine"]
            spec = ENGINES[eng]
            dic = parse_dictionary(self._read(DICT_FILE))
            units = build_units(p["text"], spec["max_chars"], normalize=bool(o.get("normalize", True)),
                                dictionary=dic, join_lines=bool(o.get("join_lines", False)),
                                pause_sentence=int(o.get("pause_sentence", 250)),
                                pause_para=int(o.get("pause_para", 700)))
            if not units:
                raise RuntimeError("Nincs felolvasható szöveg.")
            host = self._host(eng)
            clones = self._clones()
            tmpdir = os.path.join(CACHE, "tmp")
            os.makedirs(tmpdir, exist_ok=True)
            parts, timings, sr0, t = [], [], None, 0.0
            self._set(msg="Modell betöltése…")
            for i, u in enumerate(units):
                if self._cancel.is_set():
                    self._set(state="idle", msg="Megszakítva", pct=0)
                    return
                out = os.path.join(tmpdir, f"u{i}.wav")
                host.call({"cmd": "synth", "text": u["tts"], "voice": p.get("voice"),
                           "speed": float(p.get("speed", 1.0)), "style": p.get("style", "default"),
                           "seed": int(o.get("seed", -1)), "out": out, "clones": clones})
                x, sr = at.read_mono(out)
                if sr0 is None:
                    sr0 = sr
                x = at.resample(x, sr, sr0)
                x = at.fade(at.trim_silence(x, sr0), sr0)
                parts.append(x)
                dur = x.size / sr0
                timings.append({"start": t, "end": t + dur, "text": u["orig"]})
                gap = u["pause_after"] / 1000.0
                if gap > 0:
                    parts.append(np.zeros(int(gap * sr0), dtype=np.float32))
                t += dur + gap
                try:
                    os.remove(out)
                except OSError:
                    pass
                self._set(pct=int(100 * (i + 1) / len(units)),
                          msg=f"Generálás: {i + 1}/{len(units)} mondat")
            master = np.concatenate(parts)
            name = f"gen_{int(time.time())}.wav"
            sf.write(os.path.join(CACHE, name), master, sr0, subtype="PCM_16")
            for fn in sorted(f for f in os.listdir(CACHE) if f.startswith("gen_"))[:-3]:
                try:
                    os.remove(os.path.join(CACHE, fn))
                except OSError:
                    pass
            self._last = {"master": master, "sr": sr0, "timings": timings}
            self._set(state="done", pct=100, msg=f"Kész – {t:.1f} mp hang", url=f"/audio/{name}", duration=t)
        except Exception as e:
            self._set(state="error", error=str(e), msg="Hiba")

    @staticmethod
    def _read(path):
        with open(path, encoding="utf-8") as f:
            return f.read()

    def _download_pct(self):
        """A motor stderr-naplójából kiolvassa a legutóbbi tqdm letöltési százalékot (ha éppen tölt)."""
        try:
            path = os.path.join(LOGS, f"{self._cur}.log")
            if not self._cur or time.time() - os.path.getmtime(path) > 6:
                return None
            with open(path, "rb") as f:
                f.seek(0, 2)
                f.seek(max(0, f.tell() - 4000))
                tail = f.read().decode("utf-8", "replace")
            m = re.findall(r"(\d{1,3})%\|", tail)
            return int(m[-1]) if m else None
        except OSError:
            return None

    def progress(self):
        with self._lock:
            st = dict(self._state)
        if st["state"] == "running":
            st["elapsed"] = int(time.time() - self._t0)
            if st["pct"] == 0:
                st["dl"] = self._download_pct()
        return st

    def get_log(self, which=None):
        """Napló-ablak: környezeti adatok + a motor naplójának vége (a tqdm-sorok tömörítve)."""
        key = which or self._cur or "xtts"
        out = []
        try:
            sp = os.path.join(ROOT, "env", "main", "Lib", "site-packages")
            vers = []
            if os.path.isdir(sp):
                for d in sorted(os.listdir(sp)):
                    m = re.match(r"(torch|torchaudio|transformers|coqui_tts|huggingface_hub|tokenizers|six|piper_tts|numpy)-([\d.]+.*)\.dist-info$", d, re.I)
                    if m:
                        vers.append(f"{m.group(1)} {m.group(2)}")
            marks = [m for m in (".torch28", ".deps3") if os.path.exists(os.path.join(ROOT, "env", m))]
            out.append("== Környezet ==")
            out.append("csomagok: " + (", ".join(vers) or "?"))
            out.append("javítás-jelölők: " + (", ".join(marks) or "NINCS (a javítás nem futott le)"))
        except Exception as e:
            out.append(f"(környezet olvasása sikertelen: {e})")
        with self._lock:
            st = dict(self._state)
        if st.get("error"):
            out.append("\n== Utolsó hiba ==\n" + str(st["error"]))
        out.append(f"\n== {key}.log (vége) ==")
        try:
            path = os.path.join(LOGS, f"{key}.log")
            with open(path, "rb") as f:
                f.seek(0, 2)
                f.seek(max(0, f.tell() - 14000))
                raw = f.read().decode("utf-8", "replace")
            lines = [ln.split("\r")[-1] for ln in raw.split("\n")]
            out.append("\n".join(lines[-120:]))
        except OSError:
            out.append("(még nincs napló)")
        return {"ok": True, "name": key, "text": "\n".join(out)}

    def cancel(self):
        self._cancel.set()
        return True

    # ---- mentés
    def save_audio(self, o):
        if not self._last:
            return {"ok": False, "error": "Még nincs legenerált hang."}
        fmt = o.get("format", "wav")
        stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        r = self._dialog("SAVE", directory=OUTPUTS, save_filename=f"rkspeaky_{stamp}.{fmt}",
                         file_types=(f"{fmt.upper()} (*.{fmt})",))
        if not r:
            return {"ok": False, "error": "Mégse"}
        path = r if isinstance(r, str) else r[0]
        if not path.lower().endswith("." + fmt):
            path += "." + fmt
        try:
            L = self._last
            at.export_audio(L["master"], L["sr"], path, fmt, int(o.get("sample_rate", 0)), o.get("norm", "off"))
            if o.get("srt"):
                at.write_srt(L["timings"], os.path.splitext(path)[0] + ".srt")
            return {"ok": True, "path": path}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    # ---- szöveg
    def load_text(self):
        r = self._dialog("OPEN", file_types=("Szöveg (*.txt;*.md;*.srt)", "Minden fájl (*.*)"))
        if not r:
            return {"ok": False}
        path = r if isinstance(r, str) else r[0]
        raw = open(path, "rb").read()
        for enc in ("utf-8-sig", "cp1250"):
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        if path.lower().endswith(".srt"):
            text = re.sub(r"^\d+\s*$|^\d\d:\d\d:\d\d[,.]\d+ --> .*$", "", text, flags=re.M)
            text = re.sub(r"\n{3,}", "\n\n", text)
        return {"ok": True, "text": text.strip(), "name": os.path.basename(path)}

    def read_clipboard(self):
        try:
            import tkinter
            r = tkinter.Tk()
            r.withdraw()
            t = r.clipboard_get()
            r.destroy()
            return {"ok": True, "text": t}
        except Exception:
            return {"ok": False}

    # ---- hangminták / mappák / memória
    def add_voice_sample(self):
        r = self._dialog("OPEN", file_types=("Hang (*.wav;*.mp3;*.flac;*.ogg)",))
        if not r:
            return {"ok": False}
        path = r if isinstance(r, str) else r[0]
        try:
            x, sr = at.read_mono(path)
            x = x[: sr * 20]
            name = re.sub(r"[^\w\- ]", "_", os.path.splitext(os.path.basename(path))[0])
            sf.write(os.path.join(VOICES, name + ".wav"), x, sr, subtype="PCM_16")
            return {"ok": True, "name": name}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def open_folder(self, which):
        d = {"voices": VOICES, "outputs": OUTPUTS, "logs": LOGS}.get(which, ROOT)
        try:
            os.startfile(d)  # Windows
        except Exception:
            pass
        return True

    def free_vram(self):
        for h in self._hosts.values():
            h.stop()
        self._set(msg="Modellek felszabadítva")
        return True

    # ---- ablakkezelés (keret nélküli ablak)
    def win_minimize(self):
        self._window.minimize()

    def win_maximize(self):
        try:
            if self._maxed:
                self._window.restore()
            else:
                self._window.maximize()
            self._maxed = not self._maxed
        except Exception:
            self._window.toggle_fullscreen()

    def win_close(self):
        self.free_vram()
        self._window.destroy()


def _set_window_icon():
    """Windows: tálcaikon + ablakikon beállítása (keret nélküli ablaknál is)."""
    if os.name != "nt":
        return
    try:
        import ctypes
        ico = os.path.join(ROOT, "assets", "icon.ico")
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("rknoise.rkspeaky")
        user32 = ctypes.windll.user32
        for _ in range(40):
            hwnd = user32.FindWindowW(None, "RKspeaky")
            if hwnd:
                break
            time.sleep(0.25)
        else:
            return
        for size, which in ((32, 0), (16, 0), (48, 1), (256, 1)):
            h = user32.LoadImageW(None, ico, 1, size, size, 0x10)  # IMAGE_ICON, LR_LOADFROMFILE
            if h:
                user32.SendMessageW(hwnd, 0x0080, 1 if which else 0, h)  # WM_SETICON
    except Exception:
        pass


def ensure_env():
    """Önjavítás indításkor (az asztali parancsikonnal indítva is lefut): hiányzó csomag-javítások pótlása."""
    if os.name != "nt":
        return
    import subprocess
    for marker, script in ((".torch28", "fix_torch.bat"), (".deps3", "fix_deps.bat")):
        if not os.path.exists(os.path.join(ROOT, "env", marker)) and os.path.exists(os.path.join(ROOT, script)):
            subprocess.run(["cmd", "/c", os.path.join(ROOT, script), "auto"], cwd=ROOT,
                           creationflags=0x00000010)  # CREATE_NEW_CONSOLE: látható konzol a telepítéshez


def main():
    ensure_env()
    import webview
    port = start_server()
    api = Api()
    w = webview.create_window("RKspeaky", f"http://127.0.0.1:{port}/index.html", js_api=api,
                              width=1280, height=760, min_size=(980, 620), frameless=True,
                              easy_drag=False, background_color="#050605")
    api._window = w
    threading.Thread(target=_set_window_icon, daemon=True).start()
    webview.start(storage_path=os.path.join(ROOT, "cache", "webview"))


if __name__ == "__main__":
    main()
