"""Verify local environment, mise tool pins, secret ignores, Git LFS, hooks, and .env keys."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

TOOL_VERSION_CMDS: dict[str, list[str]] = {
    "python": ["python", "--version"],
    "uv": ["uv", "--version"],
    "ruff": ["ruff", "--version"],
    "git-lfs": ["git-lfs", "--version"],
    "gitleaks": ["gitleaks", "version"],
    "lefthook": ["lefthook", "version"],
}

SECRET_PROBE_PATHS = [
    ".env",
    "solution/demo-data/test.key",
    "solution/demo-data/.env",
    "solution/demo-data/credentials.json",
]

ENV_KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$")


def parse_mise_tools(mise_toml: Path) -> dict[str, str]:
    """Read exact string tool pins from root mise.toml [tools]."""
    data = tomllib.loads(mise_toml.read_text(encoding="utf-8"))
    raw_tools = data.get("tools", {})
    return {k: str(v) for k, v in raw_tools.items()}


def parse_env_example_keys(env_example: Path) -> list[str]:
    """Return active (uncommented) variable names declared in .env.example."""
    if not env_example.is_file():
        return []
    keys: list[str] = []
    for raw_line in env_example.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = ENV_KEY_RE.match(line)
        if match:
            keys.append(match.group(1))
    return keys


def parse_dotenv_keys(dotenv_path: Path) -> dict[str, bool]:
    """Return mapping of key -> has_non_empty_value from .env without exposing secret values."""
    result: dict[str, bool] = {}
    if not dotenv_path.is_file():
        return result
    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = ENV_KEY_RE.match(line)
        if match:
            result[match.group(1)] = bool(match.group(2).strip())
    return result


def check_tool_pins(tools: dict[str, str]) -> list[str]:
    """Verify each pinned tool is on PATH and matches the pinned version."""
    errors: list[str] = []
    for tool, expected in tools.items():
        cmd = TOOL_VERSION_CMDS.get(tool, [tool, "--version"])
        resolved = shutil.which(cmd[0])
        if resolved is None:
            errors.append(f"missing tool on PATH: {tool} (expected {expected}). Run: mise install")
            continue
        proc = subprocess.run([resolved, *cmd[1:]], capture_output=True, text=True, check=False)
        output = f"{proc.stdout}\n{proc.stderr}".strip()
        if proc.returncode != 0 or expected not in output:
            errors.append(f"tool {tool} version mismatch: expected {expected!r}, got {output!r}")
    return errors


def check_git_ignore_secrets(root: Path) -> list[str]:
    """Verify .gitignore rejects secret files even under negated demo-data directories."""
    proc = subprocess.run(
        ["git", "check-ignore", "--no-index", *SECRET_PROBE_PATHS],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    ignored = {line.strip().replace("\\", "/") for line in proc.stdout.splitlines() if line.strip()}
    errors: list[str] = []
    for probe in SECRET_PROBE_PATHS:
        if probe not in ignored:
            errors.append(f"security: {probe!r} is NOT ignored by .gitignore!")
    return errors


def check_git_lfs(root: Path, is_ci: bool) -> list[str]:
    """Check Git LFS filter setup and warn if tracked LFS pointers are unhydrated."""
    warnings: list[str] = []
    proc = subprocess.run(
        ["git", "config", "--get", "filter.lfs.clean"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0 and not is_ci:
        warnings.append("Git LFS filter not installed. Run: mise exec -- git lfs install")

    ls_proc = subprocess.run(
        ["git", "lfs", "ls-files", "--name-only"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if ls_proc.returncode == 0:
        for rel in ls_proc.stdout.splitlines():
            rel = rel.strip()
            if not rel:
                continue
            target = root / rel
            if target.is_file():
                head = target.read_bytes()[:64]
                if head.startswith(b"version https://git-lfs.github.com/spec/v1"):
                    warnings.append(
                        f"LFS pointer not hydrated: {rel}. Run: mise exec -- git lfs pull"
                    )
    return warnings


def check_hooks(root: Path, is_ci: bool) -> list[str]:
    """Remind local developers to install lefthook Git hooks when missing."""
    if is_ci:
        return []
    hooks_dir = root / ".git" / "hooks"
    missing = [name for name in ("pre-commit", "commit-msg") if not (hooks_dir / name).is_file()]
    if missing:
        return [f"Git hooks not installed ({', '.join(missing)}). Run: mise run hooks"]
    return []


def check_env_keys(root: Path, is_ci: bool) -> list[str]:
    """Check active keys in .env.example against .env without printing secret values."""
    if is_ci:
        return []
    expected = parse_env_example_keys(root / ".env.example")
    if not expected:
        return []
    dotenv = root / ".env"
    if not dotenv.is_file():
        return ["No .env found; copy .env.example to .env if you need local API keys."]
    present = parse_dotenv_keys(dotenv)
    warnings: list[str] = []
    for key in expected:
        if not present.get(key, False):
            warnings.append(f".env key {key!r} is missing or empty.")
    return warnings


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    is_ci = os.environ.get("CI", "").lower() == "true"

    errors: list[str] = []
    warnings: list[str] = []

    git_proc = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if git_proc.returncode != 0:
        errors.append("Not inside a Git worktree.")
    else:
        errors.extend(check_git_ignore_secrets(root))
        warnings.extend(check_git_lfs(root, is_ci))
        warnings.extend(check_hooks(root, is_ci))

    mise_toml = root / "mise.toml"
    if not mise_toml.is_file():
        errors.append("Root mise.toml not found.")
    else:
        errors.extend(check_tool_pins(parse_mise_tools(mise_toml)))

    warnings.extend(check_env_keys(root, is_ci))

    for warn in warnings:
        print(f"warn: {warn}", file=sys.stderr)
    for err in errors:
        print(f"error: {err}", file=sys.stderr)

    if errors:
        return 1
    print("doctor: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
