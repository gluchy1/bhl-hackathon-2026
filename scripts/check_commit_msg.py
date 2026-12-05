"""Validate Conventional Commit messages and PR titles."""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

SUBJECT_RE = re.compile(
    r"^(feat|fix|docs|perf|refactor|chore|ci|test|build)(\([a-z0-9][a-z0-9._/-]*\))?!?: [^\s].*$"
)
REVERT_RE = re.compile(r'^Revert ".+"$')
MAX_SUBJECT_LEN = 100

AI_TOOLS = (
    r"claude|anthropic|cursor|codex|openai|chatgpt|copilot|gemini|antigravity"
    r"|jules|devin|aider|windsurf|codeium|t3\s*code"
)
AI_BANNER_RE = re.compile(
    rf"(🤖|\b(generated|made|created|written)\s+(with|by)\s+.*\b({AI_TOOLS})\b"
    rf"|^\s*co-authored-by:.*\b({AI_TOOLS})\b)",
    re.IGNORECASE,
)


def validate_subject(subject: str) -> list[str]:
    """Validate a single commit subject or PR title line."""
    errors: list[str] = []
    stripped = subject.strip()
    if not stripped:
        return ["Commit subject / PR title cannot be empty."]
    if len(stripped) > MAX_SUBJECT_LEN:
        errors.append(
            f"Subject exceeds {MAX_SUBJECT_LEN} characters ({len(stripped)}): {stripped!r}"
        )
    if not (SUBJECT_RE.match(stripped) or REVERT_RE.match(stripped)):
        errors.append(
            "Subject must follow Conventional Commits: "
            "<type>(<scope>): <summary> where type is one of "
            "feat, fix, docs, perf, refactor, chore, ci, test, build."
        )
    return errors


def validate_commit_message(text: str) -> list[str]:
    """Validate a full git commit message (subject + body)."""
    lines = [line.rstrip("\r") for line in text.splitlines()]
    non_comment = [line for line in lines if not line.lstrip().startswith("#")]
    subject = ""
    subject_idx = -1
    for idx, line in enumerate(non_comment):
        if line.strip():
            subject = line
            subject_idx = idx
            break

    errors = validate_subject(subject)
    if subject_idx >= 0:
        for line in non_comment[subject_idx + 1 :]:
            if AI_BANNER_RE.search(line):
                errors.append(
                    f"Remove AI-tool promotional banner from commit message: {line.strip()!r}"
                )
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("commit_msg_file", nargs="?", help="Path to git commit message file.")
    group.add_argument("--title", help="PR title or subject string to validate.")
    group.add_argument(
        "--env",
        dest="env_var",
        help="Environment variable holding the PR title or subject string.",
    )
    args = parser.parse_args(argv)

    if args.title is not None:
        errors = validate_subject(args.title)
    elif args.env_var is not None:
        errors = validate_subject(os.environ.get(args.env_var, ""))
    else:
        msg_path = Path(args.commit_msg_file)
        if not msg_path.is_file():
            print(f"error: commit message file not found: {msg_path}", file=sys.stderr)
            return 1
        errors = validate_commit_message(msg_path.read_text(encoding="utf-8"))

    if errors:
        for err in errors:
            print(f"error: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
