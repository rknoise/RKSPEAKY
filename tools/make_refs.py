"""Magyar referencia-hangminták készítése Piperrel (klónozó motorokhoz: XTTS, F5, VoxCPM).
Ezek natív magyar kiejtést adnak alapnak; saját hangminta (voices/) mindig jobb."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engines"))
from piper_engine import Engine  # noqa: E402

TEXT = ("A szövegfelolvasó program magyar mondatokat olvas fel természetes hangon, tisztán és érthetően. "
        "Ma kellemes az idő, a nap egész délután sütött.")
os.makedirs(os.path.join(ROOT, "voices"), exist_ok=True)
eng = Engine(ROOT, print)
for key, name in (("anna", "Anna_referencia"), ("imre", "Imre_referencia")):
    out = os.path.join(ROOT, "voices", name + ".wav")
    if os.path.exists(out):
        continue
    try:
        eng.synth(TEXT, f"piper:{key}", 1.0, "default", -1, out, [])
        with open(os.path.join(ROOT, "voices", name + ".txt"), "w", encoding="utf-8") as f:
            f.write(TEXT)
        print("kész:", out)
    except Exception as e:
        print("Nem sikerült:", key, e)
