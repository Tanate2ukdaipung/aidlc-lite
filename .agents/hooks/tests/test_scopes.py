"""Drift tests: scope frontmatter, scope matrix membership, and stage counts."""
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
WORKFLOWS = REPO_ROOT / ".agents" / "workflows"
COLUMNS = ["bugfix", "classic", "enterprise", "express", "feature", "infra", "mvp", "poc", "refactor", "security-patch", "workshop"]
EXPECTED_STAGES = {
    "bugfix": 9, "classic": 18, "enterprise": 33, "express": 10, "feature": 33, "infra": 15,
    "mvp": 23, "poc": 8, "refactor": 10, "security-patch": 10, "workshop": 26,
}
# guard_policy, sensors, learnings, summary_confirmation, plan_approval, collaborators
EXPECTED_CEREMONY = {
    "express": ("off", "off", "off", "off", "off", "off"),
    "bugfix": ("off", "on", "off", "off", "on", "off"),
    "poc": ("off", "off", "off", "off", "off", "off"),
    "classic": ("off", "on", "on", "off", "on", "off"),
    "mvp": ("off", "on", "on", "off", "on", "off"),
    "enterprise": ("strict", "on", "on", "on", "on", "on"),
}
DEFAULT_CEREMONY = ("off", "on", "on", "on", "on", "off")
KEYS = ("guard_policy", "sensors", "learnings", "summary_confirmation", "plan_approval", "collaborators")


def frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    block = re.match(r"---\n(.*?)\n---\n", text, re.S).group(1)
    return dict(re.findall(r"^([a-z_]+):\s*(.+?)\s*$", block, re.M))


def matrix_counts() -> dict:
    counts = {name: 0 for name in COLUMNS}
    for line in (WORKFLOWS / "scope-matrix.md").read_text(encoding="utf-8").splitlines():
        if not re.match(r"\| \d\.\d \|", line):
            continue
        cells = [c.strip() for c in line.split("|")]
        marks = cells[-12:-1]
        for name, mark in zip(COLUMNS, marks):
            if mark == "✓":
                counts[name] += 1
    return counts


class TestScopes(unittest.TestCase):
    def test_matrix_stage_counts(self) -> None:
        self.assertEqual(matrix_counts(), EXPECTED_STAGES)

    def test_overview_table_counts_match_matrix(self) -> None:
        text = (WORKFLOWS / "scope-matrix.md").read_text(encoding="utf-8")
        for name, count in EXPECTED_STAGES.items():
            m = re.search(rf"\| `{re.escape(name)}` \| \w+ \| \w+ \| (\d+) \|", text)
            self.assertIsNotNone(m, name)
            self.assertEqual(int(m.group(1)), count, name)

    def test_scope_ceremony_frontmatter(self) -> None:
        for name in COLUMNS:
            fm = frontmatter(WORKFLOWS / "scopes" / f"aidlc-{name}.md")
            got = tuple(fm.get(k) for k in KEYS)
            self.assertEqual(got, EXPECTED_CEREMONY.get(name, DEFAULT_CEREMONY), name)

    def test_existing_code_scopes(self) -> None:
        for name in COLUMNS:
            fm = frontmatter(WORKFLOWS / "scopes" / f"aidlc-{name}.md")
            expected = "true" if name in {"bugfix", "refactor", "security-patch"} else None
            self.assertEqual(fm.get("existing_code"), expected, name)

    def test_state_template_lists_ceremony_fields(self) -> None:
        text = (WORKFLOWS / "knowledge" / "aidlc-shared" / "state-template.md").read_text(encoding="utf-8")
        for label in ("Guard Policy", "Sensors", "Learnings", "Summary Confirmation", "Plan Approval", "Collaborators"):
            self.assertIn(f"**{label}**", text)

    def test_scope_skeleton_matches_matrix_and_poc_skill_exists(self) -> None:
        matrix = (WORKFLOWS / "scope-matrix.md").read_text(encoding="utf-8")
        for name in COLUMNS:
            m = re.search(rf"\| `{re.escape(name)}` \| \w+ \| (on|off) \| \d+ \|", matrix)
            self.assertIsNotNone(m, name)
            fm = frontmatter(WORKFLOWS / "scopes" / f"aidlc-{name}.md")
            self.assertEqual(fm.get("skeleton"), m.group(1), f"skeleton mismatch for {name}")
        poc_skill = REPO_ROOT / ".agents" / "skills" / "aidlc-poc" / "SKILL.md"
        self.assertTrue(poc_skill.is_file(), "Missing /aidlc-poc shortcut skill")
        poc_text = poc_skill.read_text(encoding="utf-8")
        self.assertIn("aidlc-poc.md", poc_text)
        self.assertIn("Promote", poc_text)
        self.assertIn("Archive", poc_text)

    def test_readme_skill_count_matches_disk(self) -> None:
        actual = len(list((REPO_ROOT / ".agents" / "skills").glob("*/SKILL.md")))
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        m = re.search(r"#\s+(\d+)\s+Agent Skills", readme)
        self.assertIsNotNone(m, "README.md missing '# <N> Agent Skills' line")
        self.assertEqual(int(m.group(1)), actual, f"README.md claims {m.group(1)} Agent Skills, disk has {actual}")

    def test_poc_promote_and_scope_change_reapply_ceremony(self) -> None:
        poc_text = (WORKFLOWS / "scopes" / "aidlc-poc.md").read_text(encoding="utf-8")
        self.assertIn("re-apply", poc_text.lower())
        self.assertIn("CEREMONY_CHANGED", poc_text)
        self.assertIn("Scope Configuration", poc_text)
        self.assertIn("Invalidated Downstream Artifacts", poc_text)

        skill_text = (REPO_ROOT / ".agents" / "skills" / "aidlc" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("re-apply the new scope's frontmatter defaults", skill_text)
        self.assertIn("CEREMONY_CHANGED", skill_text)

    def test_v060_mode_routing_propose_first_and_templates(self) -> None:
        skill_text = (REPO_ROOT / ".agents" / "skills" / "aidlc" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Mode-only confirmation rule", skill_text)
        self.assertIn("mode-routing-only structured question", skill_text)
        self.assertIn("aidlc_cli.py context-pack", skill_text)
        self.assertIn("aidlc_cli.py check", skill_text)

        proto_text = (WORKFLOWS / "protocols" / "stage-protocol.md").read_text(encoding="utf-8")
        self.assertIn("Risk-Gated Propose-First", proto_text)
        self.assertIn("High-impact / Irreversible", proto_text)
        self.assertIn("Accept all recommended defaults", proto_text)
        self.assertIn("Targeted Drill-Down", proto_text)

        rev_text = (WORKFLOWS / "protocols" / "stage-protocol-reviewer.md").read_text(encoding="utf-8")
        self.assertIn("[ASSUMED]", rev_text)

        self.assertTrue((WORKFLOWS / "knowledge" / "aidlc-shared" / "brief-template.md").is_file())
        self.assertTrue((WORKFLOWS / "knowledge" / "aidlc-shared" / "decisions-template.md").is_file())
        audit_fmt = (WORKFLOWS / "knowledge" / "aidlc-shared" / "audit-format.md").read_text(encoding="utf-8")
        self.assertIn("DECISION_PROMOTED", audit_fmt)

    def test_v061_five_core_modes_mockup_parity_and_always_on_cli(self) -> None:
        skill_text = (REPO_ROOT / ".agents" / "skills" / "aidlc" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("5 Core Modes", skill_text)
        self.assertIn("6 Specialized Scopes", skill_text)
        self.assertIn("PoC-First Hint", skill_text)
        self.assertIn("Continuous Execution Until Next Gate", skill_text)

        core_text = (REPO_ROOT / ".agents" / "rules" / "aidlc-core.md").read_text(encoding="utf-8")
        self.assertIn("aidlc_cli.py context-pack", core_text)
        self.assertIn("aidlc_cli.py check", core_text)

        const_text = (WORKFLOWS / "protocols" / "stage-protocol-construction.md").read_text(encoding="utf-8")
        self.assertIn("Mockup Element Checklist", const_text)
        self.assertIn("## Mockup Parity", const_text)

        proj_mem = (REPO_ROOT / "aidlc" / "spaces" / "default" / "memory" / "project.md").read_text(encoding="utf-8")
        self.assertIn("## UI & Design System", proj_mem)


if __name__ == "__main__":
    unittest.main()
