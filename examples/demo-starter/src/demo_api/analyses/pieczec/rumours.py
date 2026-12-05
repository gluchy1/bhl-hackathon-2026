"""Rumour loop: offline report log (grow-only set CRDT) and keyword clustering at HQ.

Reports are keyed by (phone_id, counter), so merging replicas is set union: commutative,
associative and idempotent, i.e. any gossip order converges. Clustering is deliberately simple
(diacritic folding, 5-char prefix stems, Jaccard single-link) and has no cross-language lexicon.
"""

import unicodedata
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

STOPWORDS = frozenset(
    [
        "i",
        "w",
        "na",
        "z",
        "ze",
        "do",
        "o",
        "że",
        "to",
        "się",
        "nie",
        "jest",
        "są",
        "będą",
        "by",
        "od",
        "po",
        "za",
        "a",
        "ale",
        "bo",
        "jak",
        "już",
        "tak",
        "też",
        "the",
        "a",
        "is",
        "are",
        "will",
        "be",
        "to",
        "of",
        "in",
        "on",
        "at",
        "and",
        "that",
        "it",
    ]
)
STEM = 5
THRESHOLD = 0.3  # fixed before running the backtest; not tuned on the cases


@dataclass(frozen=True, slots=True, order=True)
class Report:
    phone: str
    counter: int
    gmina: int
    text: str


type Replica = frozenset[Report]


def merge(a: Replica, b: Replica) -> Replica:
    return a | b


def fold(text: str) -> str:
    text = text.lower().replace("ł", "l")
    return "".join(
        ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch)
    )


def stems(text: str) -> frozenset[str]:
    words = "".join(ch if ch.isalnum() else " " for ch in fold(text)).split()
    return frozenset(w[:STEM] for w in words if w not in STOPWORDS and len(w) > 2)


def jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    return len(a & b) / len(a | b) if a or b else 1.0


def _components(n: int, linked: Iterable[tuple[int, int]]) -> list[int]:
    parent = list(range(n))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, j in linked:
        parent[find(i)] = find(j)
    return [find(i) for i in range(n)]


def cluster(reports: Sequence[Report], threshold: float = THRESHOLD) -> list[int]:
    """Single-link clusters within a gmina; returns a label per report (input order)."""
    sig = [stems(r.text) for r in reports]
    pairs = (
        (i, j)
        for i in range(len(reports))
        for j in range(i + 1, len(reports))
        if reports[i].gmina == reports[j].gmina and jaccard(sig[i], sig[j]) >= threshold
    )
    return _components(len(reports), pairs)


def cluster_exact(reports: Sequence[Report]) -> list[int]:
    """Baseline: a spreadsheet groups only identical (case/whitespace-normalised) wording."""
    keys: dict[tuple[int, str], int] = {}
    return [
        keys.setdefault((r.gmina, " ".join(r.text.lower().split())), i)
        for i, r in enumerate(reports)
    ]


def pairwise_f1(pred: Sequence[int], truth: Sequence[int]) -> tuple[float, float, float]:
    tp = fp = fn = 0
    for i in range(len(truth)):
        for j in range(i + 1, len(truth)):
            same_p, same_t = pred[i] == pred[j], truth[i] == truth[j]
            tp += same_p and same_t
            fp += same_p and not same_t
            fn += same_t and not same_p
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1
