"""Measure the law search on labelled questions.

    python -m scripts.evaluate_search                 # dev questions
    python -m scripts.evaluate_search --split test    # held-back questions
    python -m scripts.evaluate_search --misses        # also list the questions it misses

hit@k = share of questions with a right passage in the first k results.
MRR   = mean of 1/rank of the first right passage in the top 10 (0 if there is none).
The baseline ranks passages by how many different question words they contain.
"""

import argparse
from collections.abc import Callable
from pathlib import Path

import yaml

from src.corpus import load_corpus
from src.search import SearchIndex, tokenize
from src.semantic import Embedder, SemanticIndex, model_available

QUESTIONS = Path(__file__).resolve().parents[1] / "evaluation" / "search_questions.yaml"
Ranker = Callable[[str], list[str]]


def load_questions(split: str) -> list[dict]:
    questions = yaml.safe_load(QUESTIONS.read_text(encoding="utf-8"))["questions"]
    return [q for q in questions if q["split"] == split]


def bm25(index: SearchIndex) -> Ranker:
    return lambda question: [h.passage.id for h in index.search(question, limit=10)]


def by_meaning(index: SemanticIndex) -> Ranker:
    return lambda question: [h.passage.id for h in index.search(question, limit=10)]


def word_overlap(index: SearchIndex) -> Ranker:
    def rank(question: str) -> list[str]:
        words = set(tokenize(question))
        overlap = {i: len(words & c.keys()) for i, c in index.counts.items()}
        return sorted((i for i in overlap if overlap[i]), key=lambda i: (-overlap[i], i))[:10]

    return rank


def first_right_rank(ranked: list[str], relevant: list[str]) -> int | None:
    return next((n for n, i in enumerate(ranked, start=1) if i in relevant), None)


def measure(rank: Ranker, questions: list[dict]) -> dict:
    ranks = {q["id"]: first_right_rank(rank(q["question"]), q["relevant"]) for q in questions}
    total = len(questions)
    return {
        "hit@1": sum(r == 1 for r in ranks.values()) / total,
        "hit@5": sum(r is not None and r <= 5 for r in ranks.values()) / total,
        "mrr": sum(1 / r for r in ranks.values() if r) / total,
        "ranks": ranks,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--split", choices=["dev", "test", "final"], default="dev")
    parser.add_argument("--misses", action="store_true")
    args = parser.parse_args()
    corpus = load_corpus()
    questions, index = load_questions(args.split), SearchIndex(corpus)
    rankers = {"word overlap": word_overlap(index), "BM25": bm25(index)}
    if model_available():
        rankers["by meaning"] = by_meaning(SemanticIndex(corpus, Embedder()))
    else:
        print("search by meaning skipped: run python scripts/download_model.py first")
    print(f"{args.split}: {len(questions)} questions, {len(index.passages)} passages")
    for name, rank in rankers.items():
        m = measure(rank, questions)
        print(f"{name:13} hit@1 {m['hit@1']:.2f}  hit@5 {m['hit@5']:.2f}  MRR {m['mrr']:.2f}")
    if args.misses:
        for q in questions:
            if (r := m["ranks"][q["id"]]) is None or r > 5:
                print(f"  {q['id']} rank {r}: {q['question']} -> {rank(q['question'])[:3]}")


if __name__ == "__main__":
    main()
