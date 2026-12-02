"""Motor-munkafolyamat: JSON-sorokat olvas stdin-ről, JSON-sorokkal válaszol stdout-on.
A nyomtatások (print) a stderr-re mennek, így a protokoll tiszta marad."""
import io
import importlib
import json
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def main():
    name = sys.argv[1]
    proto = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
    sys.stdout = sys.stderr
    sys.stdin = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8")
    sys.path.insert(0, HERE)

    def send(obj):
        proto.write(json.dumps(obj, ensure_ascii=False) + "\n")
        proto.flush()

    def log(msg):
        send({"event": "log", "msg": str(msg)})

    try:
        mod = importlib.import_module(f"{name}_engine")
        engine = mod.Engine(ROOT, log)
    except Exception:
        send({"event": "fatal", "error": traceback.format_exc()})
        return
    send({"event": "ready"})

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            cmd = req.get("cmd")
            if cmd == "quit":
                break
            if cmd == "voices":
                send({"ok": True, "voices": engine.voices(req.get("clones", []))})
            elif cmd == "synth":
                sr = engine.synth(req["text"], req.get("voice"), float(req.get("speed", 1.0)),
                                  req.get("style", "default"), int(req.get("seed", -1)), req["out"],
                                  req.get("clones", []))
                send({"ok": True, "sr": sr})
            else:
                send({"ok": False, "error": f"ismeretlen parancs: {cmd}"})
        except Exception as e:
            traceback.print_exc()
            send({"ok": False, "error": f"{type(e).__name__}: {e}"})


if __name__ == "__main__":
    main()
