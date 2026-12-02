"""F5-TTS magyar finomhangolás (mp3pintyo/F5-TTS-Hun) – hangmintából klónoz (voices/ mappa)."""
import os
from common import find_clone, set_seed

CKPTS = [
    # (azonosító, HF repó, fájl, F5 modellnév)
    ("hun", "mp3pintyo/F5-TTS-Hun", "model_122000-hun.pt", "F5TTS_Base"),
]
STYLES = {  # (cfg_strength, nfe_step)
    "default": (2.0, 32), "stable": (2.5, 36), "calm": (2.2, 32), "lively": (1.6, 32),
}


class Engine:
    def __init__(self, root, log):
        self.root, self.log, self.model = root, log, None
        os.environ.setdefault("HF_HOME", os.path.join(root, "models", "hf"))

    def voices(self, clones):
        return [{"id": f"clone:{c['name']}", "label": f"🎙 {c['name']}"} for c in clones]

    def load(self):
        if self.model is not None:
            return
        self.log("F5-TTS magyar modell betöltése…")
        from huggingface_hub import hf_hub_download
        from f5_tts.api import F5TTS
        _, repo, fn, mname = CKPTS[0]
        ckpt = hf_hub_download(repo, fn)
        self.model = F5TTS(model=mname, ckpt_file=ckpt, vocab_file="", device=None)
        self.log("F5-TTS kész")

    def synth(self, text, voice, speed, style, seed, out, clones):
        c = find_clone(voice, clones)
        if not c:
            raise RuntimeError("Az F5 modellhez hangminta kell: válassz klón hangot (voices/ mappa).")
        self.load()
        cfg, nfe = STYLES.get(style, STYLES["default"])
        ref_text = ""
        if c.get("text"):
            ref_text = c["text"]
        self.model.infer(ref_file=c["wav"], ref_text=ref_text, gen_text=text, file_wave=out,
                         speed=speed, nfe_step=nfe, cfg_strength=cfg, remove_silence=False,
                         seed=seed if seed >= 0 else None)
        import soundfile as sf
        return sf.info(out).samplerate
