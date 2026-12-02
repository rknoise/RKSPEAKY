"""Coqui XTTS-v2 (idiap/coqui-tts fork) – hivatalosan támogatja a magyart, klónozással."""
import os
from common import find_clone, set_seed

FEMALE = ["Claribel Dervla", "Daisy Studious", "Gracie Wise", "Tammie Ema", "Alison Dietlinde",
          "Ana Florence", "Annmarie Nele", "Asya Anara", "Brenda Stern"]
MALE = ["Andrew Chipper", "Badr Odhiambo", "Dionisio Schuyler", "Royston Min", "Viktor Eka",
        "Abrahan Mack", "Adde Michal", "Baldur Sanjin", "Craig Gutsy", "Damien Black",
        "Gilberto Mathias", "Ilkin Urbano", "Kazuhiko Atallah", "Ludvig Milivoj", "Suad Qasim"]
STYLES = {
    "default": dict(temperature=0.65, top_p=0.85, top_k=50, repetition_penalty=5.0),
    "stable": dict(temperature=0.35, top_p=0.8, top_k=30, repetition_penalty=5.0),
    "calm": dict(temperature=0.5, top_p=0.85, top_k=40, repetition_penalty=5.0),
    "lively": dict(temperature=0.9, top_p=0.9, top_k=60, repetition_penalty=4.0),
}


class Engine:
    def __init__(self, root, log):
        self.root, self.log, self.tts = root, log, None
        os.environ["COQUI_TOS_AGREED"] = "1"
        os.environ.setdefault("TTS_HOME", os.path.join(root, "models", "tts"))

    def voices(self, clones):
        v = [{"id": f"clone:{c['name']}", "label": f"🎙 {c['name']} (klón – a legjobb kiejtés)"} for c in clones]
        v += [{"id": f"spk:{n}", "label": f"Női – {n}"} for n in FEMALE]
        v += [{"id": f"spk:{n}", "label": f"Férfi – {n}"} for n in MALE]
        return v

    def load(self):
        if self.tts is not None:
            return
        self.log("XTTS-v2 betöltése (első indításnál letöltés ~1,9 GB)…")
        import torch
        from TTS.api import TTS
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        self.tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(dev)
        self.log(f"XTTS-v2 kész ({dev})")

    def synth(self, text, voice, speed, style, seed, out, clones):
        import numpy as np
        import soundfile as sf
        self.load()
        set_seed(seed)
        kw = dict(text=text, language="hu", speed=speed)
        c = find_clone(voice, clones)
        if c:
            kw["speaker_wav"] = c["wav"]
        else:
            name = voice.split(":", 1)[1] if voice and ":" in voice else FEMALE[0]
            speakers = getattr(self.tts, "speakers", None) or []
            if speakers and name not in speakers:
                name = speakers[0]
            kw["speaker"] = name
        params = STYLES.get(style, STYLES["default"])
        try:
            wav = self.tts.tts(**kw, **params)
        except TypeError:
            wav = self.tts.tts(**kw)
        sf.write(out, np.asarray(wav, dtype=np.float32), 24000)
        return 24000
