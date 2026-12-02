import os


def find_clone(voice_id, clones):
    """voice_id: 'clone:<név>' ; clones: [{name, wav, text}]"""
    name = voice_id.split(":", 1)[1] if voice_id and voice_id.startswith("clone:") else None
    for c in clones:
        if c["name"] == name:
            return c
    return None


def set_seed(seed):
    if seed is None or seed < 0:
        return
    try:
        import random
        random.seed(seed)
        import numpy as np
        np.random.seed(seed % (2 ** 32))
        import torch
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    except Exception:
        pass


def read_text(path):
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    return ""
