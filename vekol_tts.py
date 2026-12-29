#!/usr/bin/env python3
"""Vekol-TTS — Sorani (Central Kurdish, ckb) text-to-speech, edge build.

Offline voice that runs on CPU (no GPU, no internet after the model is local).
Model = vekol-edge-v4.onnx (~87 MB, 24 kHz). Part of Vekol (https://vekol.krd) by Revge.

Usage:
    python3 vekol_tts.py "ئەمڕۆ کەشوهەوا زۆر خۆشە." out.wav
    python3 vekol_tts.py            # interactive

Deps:  pip install -r requirements.txt

The model files are hosted on Hugging Face: RevgeAI/vekol-tts-ckb-edge. If they are not next
to this script, they are downloaded automatically on first run.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vekol_edge import VekolEdge  # noqa: E402

_tts = None


def speak(text, out="out.wav", speed=1.0):
    """Synthesize `text` to a 24 kHz mono WAV. Returns (path, seconds of audio)."""
    global _tts
    if _tts is None:
        _tts = VekolEdge()
    return out, _tts.save(out, text, speed)


if __name__ == "__main__":
    if len(sys.argv) >= 2:
        out = sys.argv[2] if len(sys.argv) > 2 else "out.wav"
        t0 = time.time(); path, dur = speak(sys.argv[1], out)
        print(f"wrote {path}  ({dur:.2f}s of audio in {time.time() - t0:.2f}s)")
    else:
        print("Vekol-TTS (Sorani). Type a line and press Enter; empty line quits.")
        n = 0
        while True:
            try:
                line = input("> ").strip()
            except EOFError:
                break
            if not line:
                break
            n += 1
            path, dur = speak(line, f"out{n}.wav")
            print(f"  wrote {path}  ({dur:.2f}s)")
