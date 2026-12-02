"""Microsoft Edge neurális hangok (Noémi, Tamás) – ONLINE, nem lokális! Opcionális referencia-minőség."""
import asyncio
import os
import tempfile

VOICES = {"hu-HU-NoemiNeural": "Noémi (női, online)", "hu-HU-TamasNeural": "Tamás (férfi, online)"}
STYLES = {"default": (0, 0), "stable": (-2, 0), "calm": (-6, -2), "lively": (4, 2)}


class Engine:
    def __init__(self, root, log):
        self.root, self.log = root, log

    def voices(self, clones):
        return [{"id": f"edge:{k}", "label": v} for k, v in VOICES.items()]

    def synth(self, text, voice, speed, style, seed, out, clones):
        import edge_tts
        import soundfile as sf
        name = voice.split(":", 1)[1] if voice and ":" in voice else "hu-HU-NoemiNeural"
        rate_add, pitch = STYLES.get(style, (0, 0))
        rate = int(round((speed - 1.0) * 100)) + rate_add
        tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
        tmp.close()
        try:
            async def run():
                c = edge_tts.Communicate(text, name, rate=f"{rate:+d}%", pitch=f"{pitch:+d}Hz")
                await c.save(tmp.name)
            asyncio.run(run())
            data, sr = sf.read(tmp.name, dtype="float32")
            sf.write(out, data, sr)
            return sr
        finally:
            try:
                os.remove(tmp.name)
            except OSError:
                pass
