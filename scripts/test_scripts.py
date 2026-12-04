"""Offline unit tests for repository maintenance scripts (zero unittest.mock)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts import check_commit_msg, check_docs, doctor


class CheckCommitMsgTests(unittest.TestCase):
    def test_valid_subjects(self) -> None:
        valid = [
            "feat: add initial workspace",
            "fix(api): handle empty payload",
            "docs(prep/plan): claim frontend slice",
            "chore!: drop legacy config",
            'Revert "feat: add initial workspace"',
        ]
        for subject in valid:
            with self.subTest(subject=subject):
                self.assertEqual(check_commit_msg.validate_subject(subject), [])

    def test_invalid_subjects(self) -> None:
        invalid = [
            "",
            "Add something without type",
            "unknown: bad commit type",
            "feat(BAD_SCOPE): uppercase scope",
            "feat: " + ("x" * 100),
        ]
        for subject in invalid:
            with self.subTest(subject=subject):
                self.assertTrue(check_commit_msg.validate_subject(subject))

    def test_rejects_ai_banner_but_allows_human_coauthor(self) -> None:
        msg_with_banner = (
            "feat: add endpoint\n\n"
            "# comment ignored\n"
            "🤖 Generated with Claude Code\n"
        )
        self.assertTrue(check_commit_msg.validate_commit_message(msg_with_banner))

        msg_with_human = (
            "feat: add endpoint\n\n"
            "Co-authored-by: Anna Nowak <anna@example.com>\n"
        )
        self.assertEqual(check_commit_msg.validate_commit_message(msg_with_human), [])


class CheckDocsTests(unittest.TestCase):
    def _write(self, root: Path, rel: str, content: str) -> Path:
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return target

    def test_valid_links_anchors_and_code_block_ignoring(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(root, "AGENTS.md", "# AGENTS\n\nSee [plan](prep/plan.md#tasks-1).\n")
            self._write(
                root,
                "prep/plan.md",
                "# Plan\n\n## Tasks\n\n## Tasks\n\n```markdown\n[broken](missing.md#nope)\n```\n"
                "Inline `[also-ignored](missing2.md)`.\n",
            )
            self.assertEqual(check_docs.run_checks(root), [])

    def test_detects_broken_link_and_anchor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(
                root,
                "README.md",
                "# Repo\n\n- [Missing](nope.md)\n- [Bad anchor](README.md#nonexistent)\n",
            )
            errors = check_docs.run_checks(root)
            self.assertEqual(len(errors), 2)

    def test_detects_line_budget_violations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(root, "AGENTS.md", "\n".join(["line"] * 36) + "\n")
            self._write(root, "CONTRIBUTING.md", "\n".join(["line"] * 31) + "\n")
            self._write(root, "prep/AGENTS.md", "\n".join(["line"] * 13) + "\n")
            errors = check_docs.run_checks(root)
            self.assertEqual(len(errors), 3)

    def test_data_ledger_enforcement_and_opt_out(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(root, "submission/data-ledger.md", "| Source |\n|---|\n| https://api.ok.dev |\n")
            self._write(
                root,
                "solution/app.py",
                'OK_URL = "https://api.ok.dev/v1"\n'
                'LOCAL = "http://localhost:8000/health"\n'
                'IGNORED = "https://example.invalid/doc"  # ledger-ignore\n'
                'MISSING = "https://unlisted.example.net/data"\n',
            )
            errors = check_docs.run_checks(root)
            self.assertEqual(len(errors), 1)
            self.assertIn("unlisted.example.net", errors[0])

    def test_strict_placeholders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(root, "submission/team.md", "| Name |\n|---|\n| [placeholder] |\n")
            self.assertEqual(check_docs.run_checks(root, strict_placeholders=False), [])
            self.assertEqual(len(check_docs.run_checks(root, strict_placeholders=True)), 1)


class DoctorHelpersTests(unittest.TestCase):
    def test_parse_mise_tools_and_env_keys(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mise_toml = root / "mise.toml"
            mise_toml.write_text('[tools]\npython = "3.14.10"\nruff = "0.17.6"\n', encoding="utf-8")
            self.assertEqual(
                doctor.parse_mise_tools(mise_toml),
                {"python": "3.14.10", "ruff": "0.17.6"},
            )

            env_example = root / ".env.example"
            env_example.write_text("# COMMENTED_KEY=\nACTIVE_KEY=\n", encoding="utf-8")
            self.assertEqual(doctor.parse_env_example_keys(env_example), ["ACTIVE_KEY"])

            dotenv = root / ".env"
            dotenv.write_text("ACTIVE_KEY=secret-value\nEMPTY_KEY=\n", encoding="utf-8")
            self.assertEqual(
                doctor.parse_dotenv_keys(dotenv),
                {"ACTIVE_KEY": True, "EMPTY_KEY": False},
            )


if __name__ == "__main__":
    unittest.main()
