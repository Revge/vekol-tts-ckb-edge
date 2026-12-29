---
language:
- ckb
license: cc-by-nc-4.0
library_name: onnx
pipeline_tag: text-to-speech
base_model: hexgrad/Kokoro-82M
tags:
- text-to-speech
- tts
- kurdish
- sorani
- central-kurdish
- ckb
- onnx
- onnxruntime
- edge
- on-device
- kokoro
- styletts2
---

<p align="center">
  <img src="https://huggingface.co/RevgeAI/vekol-tts-ckb-edge/resolve/main/vekol-white.png" alt="Vekol" width="280"/>
</p>

# Vekol-TTS (Sorani, edge) — v4

Central Kurdish (Sorani) text-to-speech that runs offline on CPU. An ~87 MB ONNX model that
turns Sorani text into natural 24 kHz speech, about ten times faster than real time on a
laptop CPU. Part of [Vekol](https://vekol.krd) by Revge.

- Model: `vekol-tts-ckb-edge` v4
- Language: Central Kurdish / Sorani (`ckb`), Arabic script
- Voice: one male Sorani voice, neutral narration
- Architecture: Kokoro-82M (StyleTTS 2) fine-tuned on Sorani, exported to ONNX, int8
- Runtime: ONNX Runtime (CPU) + numpy

## Files

| File | What |
|---|---|
| `vekol-edge-v4.onnx` | the model, ~87 MB, 24 kHz |
| `vekol-edge-v4.json` | phoneme-to-id map |
| `vekol-edge-v4-voice.npy` | the voice style, `[510, 256]` float32 |
| `legacy/model.onnx`, `legacy/model.onnx.json` | the previous release (Piper / VITS, 22 kHz); its client is on the `legacy-piper` branch of the GitHub repo |

## Usage

The text front end (number reading, Sorani grapheme-to-phoneme) is in the GitHub repo, which
downloads these files on first run:

```bash
git clone https://github.com/Revge/vekol-tts-ckb-edge && cd vekol-tts-ckb-edge
pip install -r requirements.txt
python3 vekol_tts.py "ئەمڕۆ کەشوهەوا زۆر خۆشە." out.wav
```

```python
from vekol_edge import VekolEdge
tts = VekolEdge()
audio = tts.speak("سڵاو، چۆنی؟")      # float32 numpy @ 24 kHz
```

Running the graph directly: inputs `input_ids` (int64 `[1, n]`, ids from `vekol-edge-v4.json`
with id 0 at both ends), `style` (float32 `[1, 256]`, row `n_phonemes - 1` of the voice file),
`speed` (float32 `[1]`); output `waveform` at 24 kHz.

## Quality

On 147 test sentences that do not occur in the training text, read back by our Sorani speech
recognizer: character error rate 3.7%, word error rate 14.8%. The previous Piper release scored
8.5% and 32.5% on the same sentences.

## Training

Fine-tuned from Kokoro-82M in two stages on about 27 hours of open Central Kurdish speech
(SoraniTTS and Gigant-KTTS, CC BY 4.0), recordings of one Sorani speaker, and sentences spoken
in the same voice by the Vekol server model, including a few thousand short everyday phrases.

## Limitations

A small on-device model, not studio quality. One voice, neutral narration. Very short inputs
(one or two words) are its weakest area, and long numbers such as years are sometimes
mispronounced. Speed was measured on Apple M-series CPUs only.

## License

CC-BY-NC 4.0 (non-commercial). Part of the training audio was spoken by the Vekol server
model, which is released for non-commercial use, so this model inherits non-commercial terms.
See `NOTICE`. Commercial use needs a model retrained on permissively-licensed audio.

## Links

- Try it in your browser: https://huggingface.co/spaces/RevgeAI/vekol-tts-ckb-edge
- Higher-quality hosted version: https://vekol.krd
- Code: https://github.com/Revge/vekol-tts-ckb-edge
- Base model: https://huggingface.co/hexgrad/Kokoro-82M

## Citation

```bibtex
@software{vekol_tts_ckb_edge,
  title        = {Vekol-TTS: Sorani (Central Kurdish) on-device TTS},
  author       = {Shvan, Darvan},
  organization = {Revge},
  year         = {2026},
  url          = {https://github.com/Revge/vekol-tts-ckb-edge}
}
```

Built by Darvan Shvan at Revge, part of [Vekol](https://vekol.krd).
