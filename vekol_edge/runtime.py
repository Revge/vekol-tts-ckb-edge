"""Vekol edge runtime — Sorani text -> 24 kHz speech with ONNX Runtime + numpy (no PyTorch).

    from vekol_edge import VekolEdge
    tts = VekolEdge()                         # downloads the model from Hugging Face once
    wav = tts.speak("سڵاو، بەخێربێن بۆ ڤەکۆڵ.")   # float32 numpy @ 24 kHz
    tts.save("out.wav", "ئەمڕۆ کەشوهەوا زۆر خۆشە.")
"""
from __future__ import annotations

import json
import os
import re
import wave

import numpy as np

from .g2p import SoraniG2P

SR = 24000
HF_REPO = "RevgeAI/vekol-tts-ckb-edge"
FILES = {"model": "vekol-edge-v4.onnx", "config": "vekol-edge-v4.json", "voice": "vekol-edge-v4-voice.npy"}
_SENT = re.compile(r"(?<=[.?!…])\s+")
_CLAUSE = re.compile(r"(?<=[,;:])\s+")


def _asset(name: str, model_dir: str | None) -> str:
    for d in filter(None, [model_dir, os.getcwd(), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    from huggingface_hub import hf_hub_download
    print(f"{name} not found locally - downloading from {HF_REPO} ...")
    return hf_hub_download(repo_id=HF_REPO, filename=name)


class VekolEdge:
    def __init__(self, model_dir: str | None = None, threads: int = 0, max_chars: int = 220):
        import onnxruntime as ort
        so = ort.SessionOptions()
        if threads:
            so.intra_op_num_threads = threads
        cfg = json.load(open(_asset(FILES["config"], model_dir), encoding="utf-8"))
        self.vocab = cfg["vocab"]
        # the model is exported with a short lead-in before the first word -> soften chunk edges
        self.soft_edges = bool(cfg.get("head_frames"))
        self.voice = np.load(_asset(FILES["voice"], model_dir))          # [510, 256] float32
        self.sess = ort.InferenceSession(_asset(FILES["model"], model_dir), so, providers=["CPUExecutionProvider"])
        self.g2p = SoraniG2P()
        self.max_chars = max_chars

    def _chunks(self, ipa: str):
        """Sentences; a long sentence is split at its commas so every piece fits the model."""
        for s in _SENT.split(ipa):
            if len(s) <= self.max_chars:
                yield s
                continue
            buf = ""
            for c in _CLAUSE.split(s):
                if buf and len(buf) + len(c) > self.max_chars:
                    yield buf.strip(); buf = ""
                buf += " " + c
            if buf.strip():
                yield buf.strip()

    def stream(self, text: str, speed: float = 1.0):
        """Yield one float32 chunk per sentence as soon as it is ready (first sound comes early)."""
        for chunk in self._chunks(self.g2p(text)):
            ids = [self.vocab[c] for c in chunk if c in self.vocab][:508]
            if not ids:
                continue
            style = self.voice[min(len(ids) - 1, len(self.voice) - 1)][None].astype(np.float32)
            wav = self.sess.run(None, {"input_ids": np.array([[0, *ids, 0]], dtype=np.int64), "style": style,
                                       "speed": np.array([speed], dtype=np.float32)})[0].astype(np.float32)
            if self.soft_edges:
                fi, fo = min(int(0.04 * SR), len(wav)), min(int(0.20 * SR), len(wav))
                wav[:fi] *= np.linspace(0, 1, fi, dtype=np.float32) ** 2
                wav[len(wav) - fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
            yield wav

    def speak(self, text: str, speed: float = 1.0) -> np.ndarray:
        out = []
        for wav in self.stream(text, speed):
            out += [wav, np.zeros(int(0.12 * SR), dtype=np.float32)]
        return np.concatenate(out[:-1]) if out else np.zeros(1, dtype=np.float32)

    def save(self, path: str, text: str, speed: float = 1.0) -> float:
        a = self.speak(text, speed)
        with wave.open(path, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())
        return len(a) / SR
