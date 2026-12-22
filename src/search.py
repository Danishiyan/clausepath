"""Keyword search over the legal-text corpus, using BM25 written from scratch.

BM25 scores a passage for a question by adding up, for every question word it contains:
  rarity  - a word found in few passages tells us more than a common one (IDF);
  repeats - more mentions help, but each extra one helps less (K1);
  length  - long passages contain more words by chance, so they are toned down (B).

Search never decides a result. It only helps a person find the text of the law.
"""

import math
import re
from collections import Counter

from pydantic import BaseModel

from src.corpus import Passage

K1 = 1.2  # how quickly repeated words stop adding score
B = 0.75  # how strongly long passages are toned down (0 = not at all, 1 = fully)
TITLE_WEIGHT = 1  # a title word counts as this many extra mentions

WORD = re.compile(r"[a-z0-9]+")
STOPWORDS = frozenset(
    "a an and any are as at be been being but by can could do does for from had has have how i if "
    "in into is it its may me must my need of on or our shall should so such than that the their "
    "them there these they this those to was we were what when where which who whom will with "
    "would you your".split()
)
SUFFIXES = (
    "ations",
    "ation",
    "ions",
    "ion",
    "ings",
    "ing",
    "ied",
    "ies",
    "ed",
    "es",
    "s",
    "e",
    "y",
)


def stem(word: str) -> str:
    """Cut common endings so "processing" and "processed" match. Crude on purpose."""
    for suffix in SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            return word[: -len(suffix)]
    return word


def tokenize(text: str) -> list[str]:
    return [stem(w) for w in WORD.findall(text.lower()) if w not in STOPWORDS]


class SearchHit(BaseModel):
    score: float
    passage: Passage


class SearchIndex:
    """Word counts for every passage, built once at start-up."""

    def __init__(
        self,
        passages: dict[str, Passage],
        k1: float = K1,
        b: float = B,
        title_weight: int = TITLE_WEIGHT,
    ) -> None:
        self.passages = passages
        self.k1, self.b = k1, b
        self.counts = {
            i: Counter(tokenize(p.text) + tokenize(p.title) * title_weight)
            for i, p in passages.items()
        }
        self.lengths = {i: c.total() for i, c in self.counts.items()}
        self.average_length = sum(self.lengths.values()) / max(len(passages), 1)
        self.passages_with = Counter(word for c in self.counts.values() for word in c)

    def rarity(self, word: str) -> float:
        n, total = self.passages_with[word], len(self.passages)
        return math.log(1 + (total - n + 0.5) / (n + 0.5))

    def score(self, words: list[str], passage_id: str) -> float:
        counts = self.counts[passage_id]
        length = 1 - self.b + self.b * self.lengths[passage_id] / self.average_length
        return sum(
            self.rarity(w) * counts[w] * (self.k1 + 1) / (counts[w] + self.k1 * length)
            for w in words
            if w in counts
        )

    def search(
        self, question: str, limit: int = 5, source_ids: set[str] | None = None
    ) -> list[SearchHit]:
        """Best passages first. Passages sharing no word with the question are left out."""
        words = list(dict.fromkeys(tokenize(question)))
        scored = [
            (self.score(words, i), i)
            for i, p in self.passages.items()
            if source_ids is None or p.source_id in source_ids
        ]
        # Equal scores are ordered by ID, so the same question always gives the same list.
        best = sorted((s for s in scored if s[0] > 0), key=lambda s: (-s[0], s[1]))[:limit]
        return [SearchHit(score=round(s, 3), passage=self.passages[i]) for s, i in best]
