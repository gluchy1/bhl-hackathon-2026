"""Verify Markdown links/anchors, agent-doc line budgets, and data-ledger coverage."""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

SKIP_DIRS = {
    ".git",
    ".claude",
    ".venv",
    "node_modules",
    "data",
    "dist",
    "build",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
}

BENIGN_HOSTS = {
    "localhost",
    "127.0.0.1",
    "0.0.0.0",
    "example.com",
    "example.org",
    "www.w3.org",
    "json-schema.org",
    "schemas.openxmlformats.org",
}

ROOT_AGENTS_MAX_LINES = 35
CONTRIBUTING_MAX_LINES = 30
NESTED_AGENTS_MAX_LINES = 12

FENCE_RE = re.compile(r"^\s*(```+|~~~+)")
HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$")
LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
URL_RE = re.compile(r"https?://[^\s'\"`<>)\]}]+")
PLACEHOLDER_RE = re.compile(r"\[placeholder\]", re.IGNORECASE)

LFS_POINTER_MAX_BYTES = 256
LFS_VERSION_RE = re.compile(r"^version https://git-lfs\.github\.com/spec/v\d+$")
LFS_OID_RE = re.compile(r"^oid sha256:[0-9a-f]{64}$")
LFS_SIZE_RE = re.compile(r"^size [0-9]+$")

CODE_EXTENSIONS = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".mjs",
    ".cjs",
    ".sh",
    ".sql",
    ".yaml",
    ".yml",
    ".toml",
    ".json",
    ".html",
    ".css",
}


def is_lfs_pointer(text: str) -> bool:
    """Return True only for a valid 3-line Git LFS pointer (< 256 B), never arbitrary files."""
    if len(text.encode("utf-8")) >= LFS_POINTER_MAX_BYTES:
        return False
    lines = text.splitlines()
    if len(lines) != 3:
        return False
    return bool(
        LFS_VERSION_RE.match(lines[0])
        and LFS_OID_RE.match(lines[1])
        and LFS_SIZE_RE.match(lines[2])
    )


def strip_code_blocks_and_inline(text: str) -> list[str]:
    """Return lines with fenced code blocks blanked out and inline code spans removed."""
    cleaned: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for line in text.splitlines():
        match = FENCE_RE.match(line)
        if match:
            marker = match.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                cleaned.append("")
                continue
            if marker[0] == fence_char and len(marker) >= fence_len:
                in_fence = False
                cleaned.append("")
                continue
        if in_fence:
            cleaned.append("")
        else:
            cleaned.append(re.sub(r"`[^`]*`", "", line))
    return cleaned


def github_anchor(heading: str) -> str:
    """Convert a Markdown heading string into a GitHub-compatible anchor slug."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", heading).strip().lower()
    slug_chars: list[str] = []
    for ch in text:
        if ch.isalnum() or ch in {"-", " "}:
            slug_chars.append("-" if ch == " " else ch)
    return "".join(slug_chars)


def collect_anchors(md_path: Path) -> set[str]:
    """Collect all GitHub-style heading anchors from a Markdown file."""
    anchors: set[str] = set()
    counts: dict[str, int] = {}
    for line in strip_code_blocks_and_inline(md_path.read_text(encoding="utf-8")):
        match = HEADING_RE.match(line)
        if not match:
            continue
        base = github_anchor(match.group(1))
        if not base:
            continue
        idx = counts.get(base, 0)
        counts[base] = idx + 1
        anchors.add(base if idx == 0 else f"{base}-{idx}")
    return anchors


def iter_markdown_files(root: Path) -> list[Path]:
    """Return all Markdown files under root, skipping ignored/generated directories."""
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            if name.endswith(".md"):
                files.append(Path(dirpath) / name)
    return files


def check_markdown_links(root: Path, md_files: list[Path]) -> list[str]:
    """Verify relative Markdown links and #anchor fragments across all Markdown files."""
    errors: list[str] = []
    anchor_cache: dict[Path, set[str]] = {}

    for md_file in md_files:
        rel_src = md_file.relative_to(root)
        lines = strip_code_blocks_and_inline(md_file.read_text(encoding="utf-8"))
        for lineno, line in enumerate(lines, start=1):
            for match in LINK_RE.finditer(line):
                raw_target = match.group(1)
                if raw_target.startswith(("http://", "https://", "mailto:", "tel:")):
                    continue
                path_part, _, fragment = raw_target.partition("#")
                path_part = unquote(path_part)
                fragment = unquote(fragment)

                target = (
                    md_file
                    if not path_part
                    else (
                        (root / path_part.lstrip("/")).resolve()
                        if path_part.startswith("/")
                        else (md_file.parent / path_part).resolve()
                    )
                )

                if not target.exists():
                    errors.append(f"{rel_src}:{lineno}: broken link target {raw_target!r}")
                    continue

                if fragment:
                    if target.is_dir():
                        readme = target / "README.md"
                        if not readme.is_file():
                            errors.append(
                                f"{rel_src}:{lineno}: anchor #{fragment} targets dir without README.md"
                            )
                            continue
                        target = readme
                    if target.suffix == ".md":
                        if target not in anchor_cache:
                            anchor_cache[target] = collect_anchors(target)
                        if fragment not in anchor_cache[target]:
                            try:
                                target_disp = target.relative_to(root)
                            except ValueError:
                                target_disp = target
                            errors.append(
                                f"{rel_src}:{lineno}: broken anchor #{fragment} in {target_disp}"
                            )
    return errors


def check_line_budgets(root: Path, md_files: list[Path]) -> list[str]:
    """Enforce line budgets on root AGENTS.md, CONTRIBUTING.md, and nested AGENTS.md files."""
    errors: list[str] = []
    for md_file in md_files:
        rel = md_file.relative_to(root)
        line_count = len(md_file.read_text(encoding="utf-8").splitlines())
        if rel == Path("AGENTS.md") and line_count > ROOT_AGENTS_MAX_LINES:
            errors.append(
                f"AGENTS.md has {line_count} lines (max {ROOT_AGENTS_MAX_LINES}). Prune details."
            )
        elif rel == Path("CONTRIBUTING.md") and line_count > CONTRIBUTING_MAX_LINES:
            errors.append(
                f"CONTRIBUTING.md has {line_count} lines (max {CONTRIBUTING_MAX_LINES}). Prune details."
            )
        elif (
            rel.name == "AGENTS.md"
            and rel != Path("AGENTS.md")
            and line_count > NESTED_AGENTS_MAX_LINES
        ):
            errors.append(
                f"{rel} has {line_count} lines (max {NESTED_AGENTS_MAX_LINES}). Prune details."
            )
    return errors


def is_solution_test_or_doc(rel_path: Path) -> bool:
    """Return True if a file under solution/ is a test, doc, or lockfile."""
    parts = rel_path.parts
    if len(parts) >= 2 and parts[1] == "docs":
        return True
    if "tests" in parts or "test" in parts:
        return True
    name = rel_path.name
    if ".test." in name or ".spec." in name:
        return True
    if name in {"AGENTS.md", "README.md", "pnpm-lock.yaml", "uv.lock"}:
        return True
    return rel_path.suffix == ".md"


def check_data_ledger(root: Path) -> list[str]:
    """Verify every external URL host referenced in solution/ code appears in submission/data-ledger.md."""
    solution_dir = root / "solution"
    if not solution_dir.is_dir():
        return []

    ledger_path = root / "submission" / "data-ledger.md"
    ledger_text = ledger_path.read_text(encoding="utf-8").lower() if ledger_path.is_file() else ""

    errors: list[str] = []
    for dirpath, dirnames, filenames in os.walk(solution_dir):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            file_path = Path(dirpath) / name
            if file_path.suffix not in CODE_EXTENSIONS:
                continue
            rel = file_path.relative_to(root)
            if is_solution_test_or_doc(rel):
                continue
            text = file_path.read_text(encoding="utf-8", errors="ignore")
            if is_lfs_pointer(text):
                continue  # Valid Git LFS pointer (LFS not pulled): scanned once real file is present
            for lineno, line in enumerate(text.splitlines(), start=1):
                if "ledger-ignore" in line:
                    continue
                for match in URL_RE.finditer(line):
                    host = (urlparse(match.group(0)).hostname or "").lower()
                    if not host or host in BENIGN_HOSTS:
                        continue
                    if host not in ledger_text:
                        errors.append(
                            f"{rel}:{lineno}: external host {host!r} missing from submission/data-ledger.md"
                        )
    return errors


def check_placeholders(root: Path, md_files: list[Path]) -> list[str]:
    """Flag any remaining [placeholder] markers across Markdown files."""
    errors: list[str] = []
    for md_file in md_files:
        rel = md_file.relative_to(root)
        for lineno, line in enumerate(md_file.read_text(encoding="utf-8").splitlines(), start=1):
            if PLACEHOLDER_RE.search(line):
                errors.append(f"{rel}:{lineno}: unresolved [placeholder] marker")
    return errors


def run_checks(root: Path, *, strict_placeholders: bool = False) -> list[str]:
    """Run all documentation and ledger checks under root and return error messages."""
    root = root.resolve()
    md_files = iter_markdown_files(root)
    errors: list[str] = []
    errors.extend(check_markdown_links(root, md_files))
    errors.extend(check_line_budgets(root, md_files))
    errors.extend(check_data_ledger(root))
    if strict_placeholders:
        errors.extend(check_placeholders(root, md_files))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."), help="Repository root path.")
    parser.add_argument(
        "--strict-placeholders",
        action="store_true",
        help="Fail if any [placeholder] markers remain in Markdown files.",
    )
    args = parser.parse_args(argv)

    errors = run_checks(args.root.resolve(), strict_placeholders=args.strict_placeholders)
    if errors:
        for err in errors:
            print(f"error: {err}", file=sys.stderr)
        return 1
    print("docs check: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
