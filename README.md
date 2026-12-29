<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/vekol-white.svg">
  <img src="assets/vekol-black.svg" alt="Vekol" width="300">
</picture>

# Vekol&nbsp;·&nbsp;TTS

### Sorani speech, on every device.

Offline **Central Kurdish (Sorani)** text-to-speech that runs on plain **CPU** —
no GPU, no internet. An ~87 MB ONNX model that speaks natural Sorani at 24 kHz, about ten times faster than real time on a laptop.

[![Try it](https://img.shields.io/badge/try%20it-in%20your%20browser-171717)](https://huggingface.co/spaces/RevgeAI/vekol-tts-ckb-edge)
[![Higher quality](https://img.shields.io/badge/higher%20quality-vekol.krd-6f42c1)](https://vekol.krd)
[![License: CC BY-NC 4.0](https://img.shields.io/badge/license-CC--BY--NC--4.0-555)](LICENSE)
[![Model](https://img.shields.io/badge/Hugging%20Face-RevgeAI%2Fvekol--tts--ckb--edge-yellow)](https://huggingface.co/RevgeAI/vekol-tts-ckb-edge)
![Language](https://img.shields.io/badge/lang-ckb%20(Sorani)-1f6feb)
![Runtime](https://img.shields.io/badge/ONNX-CPU-2ea043)

This is the free, open-source **edge** model. For higher-quality Sorani speech, try the
hosted version at **[vekol.krd](https://vekol.krd)** · part of **[Vekol](https://vekol.krd)**, Revge's Kurdish AI platform.

</div>

---

> **Non-commercial (CC-BY-NC 4.0).** Part of the training audio was spoken by the Vekol server
> model, which is released for non-commercial use, so this model inherits non-commercial terms.
> See [`NOTICE`](NOTICE). Commercial use needs a model retrained on permissively-licensed audio.

## What it is

| | |
|---|---|
| Model | `vekol-tts-ckb-edge` v4 |
| Language | Central Kurdish / Sorani (`ckb`), Arabic script |
| Voice | one male Sorani voice, neutral narration |
| Output | 24 kHz mono WAV |
| Architecture | Kokoro-82M (StyleTTS 2), fine-tuned on Sorani, exported to ONNX, int8 |
| Size | `vekol-edge-v4.onnx`, ~87 MB |
| Speed | about 10x faster than real time on an Apple M-series laptop CPU |
| Weights | [RevgeAI/vekol-tts-ckb-edge](https://huggingface.co/RevgeAI/vekol-tts-ckb-edge) |

## Try it

No install: the model runs in your browser at
**[huggingface.co/spaces/RevgeAI/vekol-tts-ckb-edge](https://huggingface.co/spaces/RevgeAI/vekol-tts-ckb-edge)**.

## Install

```bash
git clone https://github.com/Revge/vekol-tts-ckb-edge && cd vekol-tts-ckb-edge
pip install -r requirements.txt
```

The model files live on Hugging Face. The script downloads them on first run, or grab them
yourself and put them next to `vekol_tts.py`:

```bash
huggingface-cli download RevgeAI/vekol-tts-ckb-edge \
    vekol-edge-v4.onnx vekol-edge-v4.json vekol-edge-v4-voice.npy --local-dir .
```

## Usage

```bash
# one sentence
python3 vekol_tts.py "ئەمڕۆ کەشوهەوا زۆر خۆشە." out.wav

# interactive — type lines, empty line to quit
python3 vekol_tts.py
```

From Python:

```python
from vekol_tts import speak
speak("ڕێڤگە کۆمپانیایەکی ژیریی دەستکردە لە شاری هەولێر لە هەرێمی کوردستانی عێراق.", "revge.wav")

# or the runtime directly
from vekol_edge import VekolEdge
tts = VekolEdge()
audio = tts.speak("سڵاو، چۆنی؟")            # float32 numpy @ 24 kHz
for chunk in tts.stream(long_text):          # one chunk per sentence, as soon as it is ready
    play(chunk)
```

`speed` (default `1.0`) makes the voice slower or faster: `tts.speak(text, speed=0.9)`.

## Samples

In [`samples/`](samples/). Two sentences also have a **hosted, higher-quality** version (from
[vekol.krd](https://vekol.krd)), so you can hear the difference:

| Text | Edge (this model) | Hosted — higher quality |
|------|------|------|
| ڕێڤگە کۆمپانیایەکی ژیریی دەستکردە لە شاری هەولێر… | `sample1.wav` | `sample1-hosted.wav` |
| کوردستانم وڵاتێکە و نابێت بە چوار. | `sample2.wav` | `sample2-hosted.wav` |
| بەخێربێن بۆ ڤەکۆڵ… (paragraph) | `sample3-long.wav` | — |
| سڵاو، چۆنی؟ زۆر سوپاس. بەڵێ. (short phrases) | `sample4-short.wav` | — |

The edge files run fully offline on CPU. Try your own text with the hosted voices at
**[vekol.krd](https://vekol.krd)**.

## How it was built

The base is [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), a small StyleTTS 2 model.
It was fine-tuned in the usual two stages (first the sound, then rhythm and melody) on about
27 hours of open Central Kurdish speech (SoraniTTS and Gigant-KTTS), recordings of one Sorani
speaker, and a larger set of sentences spoken in the same voice by the Vekol server model,
including a few thousand short everyday phrases so that greetings and one-word answers sound
right. The voice itself is a small style file (`vekol-edge-v4-voice.npy`) averaged over real
recordings of the speaker. The result is exported to ONNX and quantized to 8 bits.

On 147 test sentences that do not occur in the training text, read back by our Sorani speech
recognizer, the character error rate is 3.7% and the word error rate 14.8%.

## Text handling

Sorani text is turned into phonemes before it reaches the model (`vekol_edge/g2p.py`):

- numbers, dates, money, units and Latin words are read as spoken Sorani
  ([ckb-textify](https://pypi.org/project/ckb-textify/));
- older spelling that writes the vowel `ە` as `ه` is repaired;
- a rule-based Sorani grapheme-to-phoneme step
  ([ckb-g2p](https://pypi.org/project/ckb-g2p/), vendored) resolves `ی` / `و` as vowel or
  glide and inserts the unwritten short vowel (bizroke);
- `.` `,` `?` `!` are kept, so questions sound like questions.

Long text is split into sentences (and long sentences at their commas); each piece is spoken
on its own and joined with a short pause.

## Running it elsewhere

`vekol-edge-v4.onnx` is a plain ONNX graph: inputs `input_ids` (int64 `[1, n]`, phoneme ids
from `vekol-edge-v4.json`, with id 0 at both ends), `style` (float32 `[1, 256]`, row
`n_phonemes - 1` of the voice file) and `speed` (float32 `[1]`); output `waveform` at 24 kHz.
ONNX Runtime runs it from C++, Rust, Go, Java, C#, JavaScript, Android or iOS. The text front
end in this repo is Python; other platforms need to port it or send phonemes from a server.

## Limitations

A small on-device model, not studio quality. One voice, one language, neutral narration (no
acted emotion). Very short inputs (one or two words) are its weakest area. Long numbers such as
years are sometimes mispronounced. Speed was measured on Apple M-series CPUs only; phones and
older machines will be slower.

For studio-grade quality, more voices and expressive delivery, use the hosted version at
[vekol.krd](https://vekol.krd).

## Earlier version

The previous release (Piper / VITS, 22 kHz, ~77 MB) is kept on Hugging Face in the `legacy/`
folder (`legacy/model.onnx` + `legacy/model.onnx.json`). Its client is on the
[`legacy-piper`](https://github.com/Revge/vekol-tts-ckb-edge/tree/legacy-piper) branch of this repo.

## License & credits

CC-BY-NC 4.0 (non-commercial) — see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE). Built on
[Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) (Apache-2.0) with the
[kikiri-tts](https://github.com/semidark/kikiri-tts) fine-tuning recipe, the SoraniTTS and
Gigant-KTTS corpora (CC BY 4.0), ckb-g2p and ckb-textify (MIT).

```bibtex
@software{vekol_tts_ckb_edge,
  title        = {Vekol-TTS: Sorani (Central Kurdish) on-device TTS},
  author       = {Shvan, Darvan},
  organization = {Revge},
  year         = {2026},
  url          = {https://github.com/Revge/vekol-tts-ckb-edge}
}
```

<div align="center">

Built by **Darvan Shvan** · **[Revge](https://github.com/Revge)** · part of **[Vekol](https://vekol.krd)**

</div>
