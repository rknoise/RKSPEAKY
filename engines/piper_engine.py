"""Piper – gyors, CPU-n is futó magyar hangok (Anna, Berta, Imre)."""
import os
import wave
from common import set_seed

VOICES = {"anna": "Anna (női)", "berta": "Berta (női)", "imre": "Imre (férfi)"}
STYLES = {
    "default": (0.667, 0.8), "stable": (0.45, 0.6), "calm": (0.55, 0.7), "lively": (0.85, 0.95),
}


class Engine:
    def __init__(self, root, log):
        self.root, self.log, self.loaded = root, log, {}
        self.dir = os.path.join(root, "models", "piper")
        os.makedirs(self.dir, exist_ok=True)

    def voices(self, clones):
        return [{"id": f"piper:{k}", "label": v} for k, v in VOICES.items()]

    def _path(self, name):
        from huggingface_hub import hf_hub_download
        for q in ("medium", "high", "low", "x_low"):
            fn = f"hu/hu_HU/{name}/{q}/hu_HU-{name}-{q}"
            local = os.path.join(self.dir, f"hu_HU-{name}-{q}.onnx")
            if os.path.exists(local) and os.path.exists(local + ".json"):
                return local
            try:
                self.log(f"Piper hang letöltése: {name} ({q})")
                p = hf_hub_download("rhasspy/piper-voices", fn + ".onnx", local_dir=self.dir)
                hf_hub_download("rhasspy/piper-voices", fn + ".onnx.json", local_dir=self.dir)
                return p
            except Exception:
                continue
        raise RuntimeError(f"A(z) {name} Piper hang nem tölthető le")

    def _voice(self, name):
        if name not in self.loaded:
            from piper import PiperVoice
            self.loaded[name] = PiperVoice.load(self._path(name))
        return self.loaded[name]

    def synth(self, text, voice, speed, style, seed, out, clones):
        from piper import SynthesisConfig
        name = voice.split(":", 1)[1] if voice and ":" in voice else "anna"
        v = self._voice(name)
        ns, nw = STYLES.get(style, STYLES["default"])
        cfg = SynthesisConfig(length_scale=1.0 / max(0.3, speed), noise_scale=ns, noise_w_scale=nw)
        with wave.open(out, "wb") as wf:
            v.synthesize_wav(text, wf, syn_config=cfg)
        return v.config.sample_rate
