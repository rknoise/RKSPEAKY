"""A fő alkalmazás oldali kliens: motor-munkafolyamatokat indít (külön venv-ekben) és kezeli őket."""
import json
import os
import queue
import subprocess
import sys
import threading

ENGINES = {
    "xtts": dict(label="XTTS-v2 – többhangos, klónozás", env="main", max_chars=200, clone=True, online=False,
                 note="Hivatalos magyar támogatás. A legjobb kiejtéshez magyar hangmintából klónozz."),
    "piper": dict(label="Piper – gyors (Anna, Berta, Imre)", env="main", max_chars=400, clone=False, online=False,
                  note="Villámgyors, CPU-n is fut, tiszta magyar kiejtés, egyszerűbb prozódia."),
    "f5": dict(label="F5-TTS magyar – klónozás", env="f5", max_chars=250, clone=True, online=False,
               note="Magyar finomhangolt F5. Hangminta (voices/) kell hozzá. Kísérleti."),
    "voxcpm": dict(label="VoxCPM2 magyar alfa – kísérleti", env="voxcpm", max_chars=300, clone=True, online=False,
                   note="2B modell, ~8 GB VRAM. Alfa állapot, a kiejtés még nem tökéletes."),
    "edge": dict(label="Edge Noémi/Tamás – ONLINE", env="main", max_chars=1200, clone=False, online=True,
                 note="Nem lokális! Internet kell. Referencia-minőség összehasonlításhoz."),
}


def env_python(root, env):
    base = os.path.join(root, "env", env)
    for rel in (("Scripts", "python.exe"), ("bin", "python")):
        p = os.path.join(base, *rel)
        if os.path.exists(p):
            return p
    return None


class EngineHost:
    def __init__(self, root, key, on_log=None):
        self.root, self.key, self.on_log = root, key, on_log or (lambda m: None)
        self.proc = None
        self.q = queue.Queue()
        self.lock = threading.Lock()
        self.log_path = os.path.join(root, "logs", f"{key}.log")
        os.makedirs(os.path.dirname(self.log_path), exist_ok=True)

    def available(self):
        return env_python(self.root, ENGINES[self.key]["env"]) is not None

    def alive(self):
        return self.proc is not None and self.proc.poll() is None

    def start(self):
        if self.alive():
            return
        py = env_python(self.root, ENGINES[self.key]["env"])
        if not py:
            raise RuntimeError("Ez a motor nincs telepítve (futtasd az install.bat-ot).")
        envv = dict(os.environ)
        envv.update({
            "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "COQUI_TOS_AGREED": "1",
            "HF_HOME": os.path.join(self.root, "models", "hf"),
            "TTS_HOME": os.path.join(self.root, "models", "tts"),
            "TORCH_HOME": os.path.join(self.root, "models", "torch"),
            "HF_HUB_DISABLE_SYMLINKS_WARNING": "1", "TOKENIZERS_PARALLELISM": "false",
        })
        flags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
        errf = open(self.log_path, "ab")
        self.q = queue.Queue()
        self.proc = subprocess.Popen(
            [py, "-u", os.path.join(self.root, "engines", "worker.py"), self.key],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errf, cwd=self.root, env=envv,
            creationflags=flags)
        threading.Thread(target=self._reader, args=(self.proc,), daemon=True).start()

    def _reader(self, proc):
        for raw in proc.stdout:
            try:
                msg = json.loads(raw.decode("utf-8", "replace"))
            except Exception:
                continue
            if msg.get("event") == "log":
                self.on_log(msg.get("msg", ""))
            elif msg.get("event") == "ready":
                continue
            else:
                self.q.put(msg)
        self.q.put({"ok": False, "error": "A motor leállt.\n" + self.log_tail(), "dead": True})

    def log_tail(self, n=1500):
        try:
            with open(self.log_path, "rb") as f:
                f.seek(0, 2)
                size = f.tell()
                f.seek(max(0, size - n))
                return f.read().decode("utf-8", "replace")
        except OSError:
            return ""

    def call(self, req):
        with self.lock:
            self.start()
            self.proc.stdin.write((json.dumps(req, ensure_ascii=False) + "\n").encode("utf-8"))
            self.proc.stdin.flush()
            while True:
                try:
                    msg = self.q.get(timeout=1.0)
                except queue.Empty:
                    if not self.alive():
                        raise RuntimeError("A motor váratlanul leállt.\n" + self.log_tail())
                    continue
                if msg.get("fatal") or msg.get("event") == "fatal":
                    raise RuntimeError(msg.get("error", "motor hiba"))
                if not msg.get("ok"):
                    raise RuntimeError(msg.get("error", "ismeretlen motor hiba"))
                return msg

    def stop(self):
        if self.alive():
            try:
                self.proc.stdin.write(b'{"cmd":"quit"}\n')
                self.proc.stdin.flush()
                self.proc.wait(timeout=3)
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass
        self.proc = None
