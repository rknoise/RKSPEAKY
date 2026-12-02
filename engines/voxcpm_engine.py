"""VoxCPM2 magyar alfa (sarpba/VoxCPM2_hun_alpha) – kísérleti, hangtervezés + klónozás."""
import os
from common import find_clone, set_seed

REPO = "sarpba/VoxCPM2_hun_alpha_2026.05.04"
DESIGN = {
    "design:female": "(Egy fiatal nő tiszta, természetes, nyugodt hangja)",
    "design:male": "(Egy férfi mély, tiszta, természetes, nyugodt hangja)",
}
STYLES = {"default": 2.0, "stable": 2.6, "calm": 2.2, "lively": 1.6}


class Engine:
    def __init__(self, root, log):
        self.root, self.log, self.model = root, log, None
        os.environ.setdefault("HF_HOME", os.path.join(root, "models", "hf"))

    def voices(self, clones):
        v = [{"id": "design:female", "label": "Női (tervezett, kísérleti)"},
             {"id": "design:male", "label": "Férfi (tervezett, kísérleti)"}]
        v += [{"id": f"clone:{c['name']}", "label": f"🎙 {c['name']}"} for c in clones]
        return v

    def load(self):
        if self.model is not None:
            return
        self.log("VoxCPM2 magyar modell betöltése (első indításnál nagy letöltés)…")
        from voxcpm import VoxCPM
        self.model = VoxCPM.from_pretrained(REPO)
        self.log("VoxCPM2 kész")

    def synth(self, text, voice, speed, style, seed, out, clones):
        import numpy as np
        import soundfile as sf
        self.load()
        set_seed(seed)
        kw = dict(cfg_value=STYLES.get(style, 2.0), inference_timesteps=10, normalize=False,
                  denoise=False, retry_badcase=True, retry_badcase_max_times=3,
                  retry_badcase_ratio_threshold=6.0)
        c = find_clone(voice, clones)
        if c:
            kw["prompt_wav_path"] = c["wav"]
            if c.get("text"):
                kw["prompt_text"] = c["text"]
            gen_text = text
        else:
            gen_text = DESIGN.get(voice, DESIGN["design:female"]) + text
        wav = self.model.generate(text=gen_text, **kw)
        wav = np.asarray(wav, dtype=np.float32)
        try:
            sr = int(self.model.tts_model.sample_rate)
        except Exception:
            sr = 48000
        if abs(speed - 1.0) > 0.02:
            try:
                import librosa
                wav = librosa.effects.time_stretch(wav, rate=speed)
            except Exception:
                pass
        sf.write(out, wav, sr)
        return sr
