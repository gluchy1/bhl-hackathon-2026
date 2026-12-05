"""Example analysis pipeline showing step progress, validation, and disk caching."""

import hashlib
import json
import re
from collections import Counter
from collections.abc import Callable
from pathlib import Path
from typing import ClassVar

from demo_api.analyses.sample.models import SampleRequest, SampleResult, TermStat

WORD_RE = re.compile(r"[A-Za-z0-9ĄĆĘŁŃÓŚŹŻąćęłńóśźż]+")


class SamplePipeline:
    kind: ClassVar[str] = "sample"
    steps: ClassVar[dict[str, str]] = {
        "validate": "Validating input",
        "analyze": "Extracting terms and metrics",
        "summarize": "Building summary",
    }

    def run(
        self,
        request: SampleRequest,
        out_dir: Path,
        on_step: Callable[[str], None],
    ) -> SampleResult:
        on_step("validate")
        tokens = [w.lower() for w in WORD_RE.findall(request.text)]
        if not tokens:
            raise ValueError("Input must contain at least one alphanumeric word.")

        cache_key = hashlib.sha256(request.model_dump_json().encode()).hexdigest()[:16]
        cache_file = out_dir / f"{cache_key}.json"
        if cache_file.is_file():
            cached_payload = json.loads(cache_file.read_text(encoding="utf-8"))
            cached_payload["cached"] = True
            return SampleResult.model_validate(cached_payload)

        on_step("analyze")
        word_count = len(tokens)
        unique_words = len(set(tokens))
        lexical_diversity_pct = round((unique_words / word_count) * 100, 1)
        avg_word_length = round(sum(len(w) for w in tokens) / word_count, 2)

        filtered = [w for w in tokens if len(w) >= request.min_word_length]
        counts = Counter(filtered)
        limit = 8 if request.mode == "detailed" else 5
        denom = max(len(filtered), 1)
        top_terms = [
            TermStat(term=term, count=count, share_pct=round((count / denom) * 100, 1))
            for term, count in counts.most_common(limit)
        ]

        on_step("summarize")
        length_bonus = min(word_count, 40) / 40 * 35
        diversity_bonus = min(lexical_diversity_pct, 85) / 85 * 45
        term_bonus = min(len(top_terms), limit) / limit * 20
        readiness_score = round(min(100.0, length_bonus + diversity_bonus + term_bonus), 1)

        if top_terms:
            lead_terms = ", ".join(t.term for t in top_terms[:3])
            summary = (
                f"Analyzed {word_count} words ({unique_words} unique) in {request.mode} mode. "
                f"Dominant terms: {lead_terms}."
            )
        else:
            summary = (
                f"Analyzed {word_count} words ({unique_words} unique), but no terms reached "
                f"the minimum length of {request.min_word_length}."
            )

        result = SampleResult(
            readiness_score=readiness_score,
            word_count=word_count,
            unique_words=unique_words,
            lexical_diversity_pct=lexical_diversity_pct,
            avg_word_length=avg_word_length,
            top_terms=top_terms,
            summary=summary,
            cached=False,
        )
        cache_file.write_text(result.model_dump_json(indent=2), encoding="utf-8")
        return result
