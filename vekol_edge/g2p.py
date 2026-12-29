"""Sorani (Central Kurdish) text -> Kokoro-compatible IPA phoneme string.

Pipeline (deterministic, offline):
  1. ckb-textify normalization: numbers, dates, money, units, web text, Latin words
     -> spoken Sorani (MIT, pip `ckb-textify`).
  2. Old-orthography repair: word-final ه / ه+ZWNJ used for the vowel ە (common in DB1
     and older web text: «له», «که») -> ە, except real /h/ words.
  3. Word G2P with the vendored ckb-g2p (MIT): glottal onset, grapheme parsing,
     ی/و vowel-vs-glide resolution, and the unwritten short /ɪ/ (bizroke) epenthesis.
     Its dialectal k/g -> t͡ʃ/d͡ʒ PALATALIZER IS DISABLED: it is a regional realization,
     not a phoneme; labelling it would teach the model one dialect's allophony.
  4. Map every ckb phoneme onto ONE symbol in Kokoro-82M's 178-token vocab so all Sorani
     contrasts stay distinct (unused Kokoro slots are repurposed for ڵ ح ع; training
     relearns those embeddings).
  5. Real punctuation is kept ( . , ? ! ; : ) so questions keep question intonation
     (ckb-g2p alone flattens ؟ and . to the same pause token).

Usage:
    from vekol_edge.g2p import SoraniG2P
    g2p = SoraniG2P()
    g2p("ئایا دەتوانیت یارمەتیم بدەیت؟")  # -> 'ʔɑjɑ dætwɑniːt jɑɾmætiːm bɪdæjt?'
"""
from __future__ import annotations

import csv
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from ._vendor.ckb_g2p.core.epenthesizer import Epenthesizer
from ._vendor.ckb_g2p.core.evaluator import Evaluator
from ._vendor.ckb_g2p.core.generator import Generator
from ._vendor.ckb_g2p.core.grapheme_parser import GraphemeParser
from ._vendor.ckb_g2p.core.preprocessor import Preprocessor

# ckb phoneme token -> Kokoro symbol(s). Every Sorani contrast maps to a DISTINCT output.
PHONEME_MAP = {
    # vowels
    "ä": "ɑ",        # ا  (long open a)
    "aː": "ɑ",       # ا  variant spelling in the rules file
    "ʔä": "ʔɑ",
    "laː": "lɑ",     # لا digraph in the rules file
    "a": "æ",        # ە
    "ɛ": "e",        # ێ  (ê)
    "o̞": "o",        # ۆ
    "uː": "uː",      # وو
    "u": "ʊ",        # short و
    "iː": "iː",      # ی (vowel)
    "ɪ": "ɪ",        # unwritten short i (bizroke)
    "ʊʔ": "ʊʔ",
    "ẅ": "y",        # ۊ (rare)
    # glides / liquids / nasals
    "w": "w", "j": "j",
    "l": "l",
    "ɫ": "ʎ",        # ڵ dark L -> repurposed slot (kept distinct from ل)
    "r": "r",        # ڕ trilled
    "ɾ": "ɾ",        # ر tap
    "m": "m", "n": "n",
    # fricatives
    "f": "f", "v": "v", "s": "s", "z": "z", "ʃ": "ʃ", "ʒ": "ʒ",
    "x": "x", "ɣ": "ɣ", "h": "h",
    "ħ": "χ",        # ح -> repurposed slot
    "ʕ": "ʁ",        # ع -> repurposed slot
    "θ": "s", "ð": "z", "sˤ": "s", "ðˤ": "z",   # Arabic loan letters: Sorani realization
    # affricates (palatalizer off, so these are only real چ / ج)
    "t͡ʃ": "ʧ", "t̪͡ʃ̟": "ʧ", "d͡ʒ": "ʤ", "d̪͡ʒ̟": "ʤ",
    # stops
    "p": "p", "b": "b", "t": "t", "d": "d", "k": "k", "g": "ɡ", "q": "q", "ʔ": "ʔ",
    "tˤ": "t", "dˤ": "d",
}

PUNCT_MAP = {"،": ",", ",": ",", "؛": ";", ";": ";", ":": ":", ".": ".", "!": "!",
             "؟": "?", "?": "?", "…": "…", "—": ",", "–": ","}
_PUNCT_RE = re.compile(r"([.,!?;:،؛؟…—–]+)")
_WORD_RE = re.compile(r"[؀-ۿݐ-ݿﭐ-﻿‌]+")
_INVISIBLE = re.compile(r"[‍​‎‏﻿ـ]")
# real /h/ words that end in ه (do NOT turn their final ه into ە)
_H_FINAL_WORDS = {"شاه", "پادشاه", "گوناه", "ئاگاه", "ڕاه", "کوه", "ماه", "نوێژگاه"}


def _repair_heh(word: str) -> str:
    """Old orthography: ه+ZWNJ and word-final ه stand for the vowel ە."""
    word = word.replace("ه‌", "ە")              # heh + ZWNJ  -> ە
    word = word.replace("‌", "")                 # leftover ZWNJ carries no sound
    if len(word) > 1 and word.endswith("ه") and word not in _H_FINAL_WORDS:
        word = word[:-1] + "ە"
    return word


def repair_old_orthography(text: str) -> str:
    """Whole-sentence old spelling: modern Sorani text always contains ە; a sentence with ه
    but NO ە writes the vowel ە as ه except word-initially («که خاکهکهی» -> «کە خاکەکەی»).
    Word-initial ه stays /h/ («هات»), and so does ه before a vowel letter."""
    if "ه" not in text or "ە" in text:
        return text
    # ...but ه followed by a vowel letter is a real /h/ («نههێنرێت» = نە + هێنرێت).
    fix = lambda w: w[0] + re.sub(r"ه(?![اێۆ])", "ە", w[1:])
    return _WORD_RE.sub(lambda m: fix(m.group()), text)


class SoraniG2P:
    def __init__(self, normalize: bool = True):
        self.pre = Preprocessor()
        self.parser = GraphemeParser()
        self.gen = Generator()
        self.evaluator = Evaluator()
        self.epen = Epenthesizer()
        self.exceptions = self._load_exceptions()
        self.unknown: dict[str, int] = {}
        self.normalizer = None
        if normalize:
            from ckb_textify.core.pipeline import Pipeline
            from ckb_textify.core.types import NormalizationConfig
            self.normalizer = Pipeline(NormalizationConfig(
                enable_numbers=True, enable_web=True, enable_phone=True,
                enable_date_time=True, enable_units=True, enable_currency=True,
                enable_math=True, enable_technical=True, enable_symbols=True,
                enable_linguistics=True, enable_transliteration=True,
                enable_diacritics=True, diacritics_mode="convert", shadda_mode="double",
                decode_ali_k=False, emoji_mode="remove",
                enable_pause_markers=True, pause_token="،"))

    @staticmethod
    def _load_exceptions() -> dict[str, tuple]:
        p = Path(__file__).parent / "_vendor" / "ckb_g2p" / "data" / "exceptions.csv"
        out = {}
        if p.exists():
            with open(p, encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    out[row["Word"].strip()] = tuple(
                        t for t in row["IPA"].split() if t != ".")
        return out

    @lru_cache(maxsize=200_000)
    def word(self, w: str) -> str:
        w = _repair_heh(w)
        if not w:
            return ""
        if w in self.exceptions:
            toks = self.exceptions[w]
        else:
            w2 = self.pre.normalize_initial_vowel(w)
            cands = self.gen.generate_candidates(self.parser.tokenize(w2))
            toks = self.epen.apply(self.evaluator.select_best(cands))   # NO palatalizer
        out = []
        for t in toks:
            m = PHONEME_MAP.get(t)
            if m is None:
                self.unknown[t] = self.unknown.get(t, 0) + 1
                continue
            out.append(m)
        return "".join(out)

    def __call__(self, text: str) -> str:
        text = unicodedata.normalize("NFC", text)
        text = _INVISIBLE.sub("", text)
        # Repair old ه-for-ە spelling BEFORE normalizing: ckb-textify reads "ه " as a broken
        # ە and glues the two words together («له باوکی» -> one word).
        text = repair_old_orthography(text)
        text = _WORD_RE.sub(lambda m: _repair_heh(m.group()), text)
        if self.normalizer:
            text = self.normalizer.normalize(text)
        # و as a standalone conjunction attaches to the previous word (ckb rule)
        text = re.sub(r"(\S)\s+(و)(?=\s|$)", r"\1\2", text)
        parts = []
        for chunk in _PUNCT_RE.split(text):
            if not chunk.strip():
                continue
            if _PUNCT_RE.fullmatch(chunk.strip()):
                p = PUNCT_MAP.get(chunk.strip()[-1], ",")
                if parts and parts[-1] == " ":
                    parts.pop()
                parts.append(p)
                parts.append(" ")
                continue
            for w in _WORD_RE.findall(chunk):
                ph = self.word(w)
                if ph:
                    parts.append(ph)
                    parts.append(" ")
        s = "".join(parts).strip()
        return re.sub(r"\s+", " ", s)
