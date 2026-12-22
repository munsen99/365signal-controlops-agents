#!/usr/bin/env python3
"""Regression tests for the skills-registry tooling.

Run from anywhere:  python -m pytest scripts/test_registry.py -q
                      (or: python scripts/test_registry.py)

Covers the cross-platform remediation (2026-12-22):
  * CRLF-normalised SHA-256 pins reproduce the canonical LF hashes on Windows
    (core.autocrlf=true materialises CRLF working-tree bytes; pins are LF).
  * Linux-only skills (research-discovery / 365signal-research / idle-research)
    are reported as SKIPPED — PLATFORM EXCLUDED on Windows, never as missing
    sources or validation failures.
  * Existing registration and validation behaviour is preserved on Linux.
  * ``_portable.pin_matches`` dual comparison: accepts pins captured from
    either CRLF or LF bytes, rejects genuine content drift; binary files are
    compared raw-only (normalisation would corrupt them).
  * The Cline-managed runtime-state exclusion set matches the live
    ``~/.agents/.skill-lock.json`` (drift guard: if Cline starts managing a
    new skill, this test forces a policy review).
  * The six OpenAI skills missing on Windows are resolved against the vendor
    clone pinned at 49f948f: imagegen is registered; openai-docs,
    playwright-interactive and skill-installer exist in the pinned tree but
    are a reviewed DEFER decision (REVIEW-MATRIX.md — hard Codex-runtime
    assumptions); create-statusline and match-settings-to-the-task do not ship
    in the pinned upstream revision at all (Codex TUI/runtime-internal).
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS)

import _portable

VENDOR_COMMIT = _portable.VENDOR_COMMIT
VENDOR_CLONE = os.path.join(_portable.home(), ".codex", "vendor_imports", "skills")
OPENAI_SKILLS = ["create-statusline", "imagegen", "match-settings-to-the-task",
                  "openai-docs", "playwright-interactive", "skill-installer"]
# Present in the pinned openai/skills tree (skills/.curated or skills/.system):
IN_PINNED_TREE_CURATED = ["openai-docs", "playwright-interactive"]
IN_PINNED_TREE_SYSTEM = ["imagegen", "skill-installer"]
# Not shipped by openai/skills at the pinned revision (Codex-runtime-internal):
NOT_IN_PINNED_TREE = ["create-statusline", "match-settings-to-the-task"]


class TestNormalisedHashing(unittest.TestCase):
    def test_crlf_and_lf_hash_identically(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "f.txt")
            text = "line one\nline two\nline three\n"
            with open(p, "wb") as f:
                f.write(text.replace("\n", "\r\n").encode())
            self.assertEqual(_portable.sha256_file_lf(p),
                             hashlib.sha256(text.encode()).hexdigest())
            with open(p, "wb") as f:
                f.write(text.encode())
            self.assertEqual(_portable.sha256_file_lf(p),
                             hashlib.sha256(text.encode()).hexdigest())

    def test_real_content_drift_still_fails(self):
        # integrity checking is preserved: a genuine content change must alter
        # the normalised hash (the guard must not be silently disabled).
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "f.txt")
            with open(p, "wb") as f:
                f.write(b"hello\n")
            a = _portable.sha256_file_lf(p)
            # line-ending drift is normalised away: identical hash
            for content in (b"hello\r\n", b"hello\n"):
                with open(p, "wb") as f:
                    f.write(content)
                self.assertEqual(_portable.sha256_file_lf(p), a)
            # real content drift must alter the hash
            with open(p, "wb") as f:
                f.write(b"hello WORLD\n")
            self.assertNotEqual(_portable.sha256_file_lf(p), a)
            with open(p, "wb") as f:
                f.write(b"hellO\n")  # case-only drift is still real drift
            self.assertNotEqual(_portable.sha256_file_lf(p), a)


class TestPlatformScope(unittest.TestCase):
    def test_excluded_set_is_declared(self):
        self.assertEqual(set(_portable.PLATFORM_EXCLUDED),
                         {"research-discovery", "365signal-research", "idle-research"})

    def test_is_platform_excluded(self):
        self.assertTrue(_portable.is_platform_excluded("research-discovery"))
        self.assertTrue(_portable.is_platform_excluded("idle-research"))
        self.assertFalse(_portable.is_platform_excluded("pdf"))
        self.assertFalse(_portable.is_platform_excluded("not-a-skill"))


class TestVendorCloneResolution(unittest.TestCase):
    """The six OpenAI skills must be resolved against the pinned upstream
    revision (openai/skills @ 49f948f) — meaning their disposition is known
    and consistent with the pinned tree, not silently missing."""

    def test_vendor_commit_pin_is_consistent(self):
        import register_codex_skills as r
        self.assertEqual(r.VENDOR_COMMIT, VENDOR_COMMIT)
        self.assertEqual(len(VENDOR_COMMIT), 40)

    def test_vendor_clone_on_pinned_commit(self):
        if not os.path.isdir(VENDOR_CLONE):
            self.skipTest("vendor clone not present on this host")
        head = _portable.git_head(VENDOR_CLONE)
        if head is None:
            self.skipTest("git unavailable")
        self.assertEqual(head, VENDOR_COMMIT)

    @staticmethod
    def _pinned_tree_paths():
        """Paths in the vendor clone's pinned git tree (HEAD). Queried via
        git ls-tree rather than the working tree, because the clone uses
        sparse-checkout (skills/.curated, skills/.experimental) and may not
        materialise skills/.system on disk."""
        out = subprocess.run(
            ["git", "-C", VENDOR_CLONE, "ls-tree", "-r", "--name-only", "HEAD"],
            capture_output=True, text=True, check=True)
        return set(out.stdout.splitlines())

    def test_pinned_tree_membership_matches_classification(self):
        """Where each of the six skills lives in the pinned tree must match the
        reviewed classification (REVIEW-MATRIX.md). Checked against the git
        tree at HEAD so sparse-checkout exclusions do not mask membership."""
        if not os.path.isdir(VENDOR_CLONE):
            self.skipTest("vendor clone not present on this host")
        try:
            paths = self._pinned_tree_paths()
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("git unavailable")
        head = _portable.git_head(VENDOR_CLONE)
        if head != VENDOR_COMMIT:
            self.skipTest(f"vendor clone not on pinned commit (HEAD={head})")
        for name in IN_PINNED_TREE_CURATED:
            self.assertIn(f"skills/.curated/{name}/SKILL.md", paths,
                          f"{name}: expected in skills/.curated at {VENDOR_COMMIT[:7]}")
        for name in IN_PINNED_TREE_SYSTEM:
            self.assertIn(f"skills/.system/{name}/SKILL.md", paths,
                          f"{name}: expected in skills/.system at {VENDOR_COMMIT[:7]}")
        for name in NOT_IN_PINNED_TREE:
            leaked = sorted(p for p in paths
                            if f"/{name}/" in p or p.startswith(f"{name}/"))
            self.assertFalse(leaked,
                             f"{name}: unexpectedly present in the pinned tree — "
                             f"update the classification if upstream added it ({leaked})")

    def test_disposition_of_six_openai_skills(self):
        """imagegen is registered; the other five are the reviewed DEFER set
        (hard Codex-runtime assumptions) and must NOT be registered."""
        import register_codex_skills as r
        self.assertIn("imagegen", r.REGISTRY,
                      "imagegen is registered against the pinned revision")
        for name in ("openai-docs", "playwright-interactive",
                     "skill-installer", "create-statusline",
                     "match-settings-to-the-task"):
            self.assertNotIn(name, r.REGISTRY,
                             f"{name} is a reviewed DEFER decision "
                             "(REVIEW-MATRIX.md); it must not be registered")

    def test_defer_set_documented_in_review_matrix(self):
        """The DEFER decision for all six skills is documented in REVIEW-MATRIX.md
        (drift guard: if the matrix changes, this test forces a re-review)."""
        matrix = os.path.join(_portable.registry_dir(), "REVIEW-MATRIX.md")
        self.assertTrue(os.path.isfile(matrix), "REVIEW-MATRIX.md must exist")
        with open(matrix, "r", encoding="utf-8") as f:
            text = f.read()
        for name in ("create-statusline", "match-settings-to-the-task",
                     "skill-installer", "openai-docs",
                     "playwright-interactive"):
            self.assertIn(name, text,
                          f"{name}: deferral must stay documented in REVIEW-MATRIX.md")


class TestLinuxBehaviourPreserved(unittest.TestCase):
    """On Linux the original registration/validation behaviour must be intact."""

    def test_research_discovery_registered_on_linux(self):
        import register_codex_skills as r
        if _portable.IS_WINDOWS:
            self.assertNotIn("research-discovery", r.REGISTRY,
                             "research-discovery is SKIPPED (platform excluded) on Windows")
        else:
            self.assertIn("research-discovery", r.REGISTRY,
                          "research-discovery must stay registered on Linux")

    def test_canonical_paths_on_linux(self):
        import register_codex_skills as r
        if _portable.IS_WINDOWS:
            self.assertIsNone(r.CANONICAL_RD)
            self.assertIsNone(r.CANONICAL_RD_DRIVER)
        else:
            self.assertEqual(r.CANONICAL_RD,
                             "/mnt/Storage/AI/Hermes/workspace/365signal-research/skills/research/research-discovery/SKILL.md")
            self.assertEqual(r.CANONICAL_RD_DRIVER,
                             "/mnt/Storage/AI/Hermes/workspace/365signal-research/tools/research_catalogue.py")


class TestPinMatching(unittest.TestCase):
    """``_portable.pin_matches`` — the dual raw-or-normalised comparison used
    by the additive-only proofs. Some integrity pins were captured from CRLF
    working-tree bytes; others are canonical LF hashes. Both must be accepted;
    genuine content drift must still fail."""

    def test_accepts_raw_and_lf_pins(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "f.txt")
            lf = b"hello\nworld\n"
            crlf = b"hello\r\nworld\r\n"
            lf_pin = hashlib.sha256(lf).hexdigest()
            crlf_pin = hashlib.sha256(crlf).hexdigest()
            self.assertNotEqual(lf_pin, crlf_pin)  # the two forms really differ
            # a CRLF working-tree file matches BOTH pin forms: raw bytes hash to
            # crlf_pin, normalised bytes hash to lf_pin — this is the dual
            # acceptance that makes CRLF-captured pins work on any checkout.
            with open(p, "wb") as f:
                f.write(crlf)
            self.assertTrue(_portable.pin_matches(p, crlf_pin))
            self.assertTrue(_portable.pin_matches(p, lf_pin))
            # an LF file's only true hash is lf_pin; the CRLF pin value simply
            # does not correspond to it (pin_matches normalises the file, not
            # the pin), so it must be rejected.
            with open(p, "wb") as f:
                f.write(lf)
            self.assertTrue(_portable.pin_matches(p, lf_pin))
            self.assertFalse(_portable.pin_matches(p, crlf_pin))

    def test_rejects_content_drift(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "f.txt")
            with open(p, "wb") as f:
                f.write(b"hello\nworld\n")
            lf_pin = hashlib.sha256(b"hello\nworld\n").hexdigest()
            crlf_pin = hashlib.sha256(b"hello\r\nworld\r\n").hexdigest()
            for content in (b"hello WORLD\n", b"hellO\nworld\n", b"hello\nworld"):
                with open(p, "wb") as f:
                    f.write(content)
                # drift alters BOTH hashes: no pin form matches any more
                self.assertFalse(_portable.pin_matches(p, lf_pin))
                self.assertFalse(_portable.pin_matches(p, crlf_pin))

    def test_binary_files_compared_raw_only(self):
        # normalising a binary payload would corrupt legitimate 0x0D 0x0A
        # pairs, so binary files must be compared raw only.
        data = b"\x89PNG\r\x00\x00\r\n\x00\x00\x00\r\nIHDR"
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "f.bin")
            with open(p, "wb") as f:
                f.write(data)
            raw_pin = hashlib.sha256(data).hexdigest()
            lf_pin = hashlib.sha256(_portable.crlf_to_lf(data)).hexdigest()
            self.assertNotEqual(raw_pin, lf_pin)  # normalisation changes bytes
            self.assertTrue(_portable.pin_matches(p, raw_pin))
            # the LF-normalised hash of a binary file is NOT a valid pin
            self.assertFalse(_portable.pin_matches(p, lf_pin))
            # and sha256_file_lf hashes binaries raw (guard is active)
            self.assertEqual(_portable.sha256_file_lf(p), raw_pin)


class TestRuntimeStatePolicy(unittest.TestCase):
    """Cline-managed runtime state is excluded from the additive-only proof.
    The exclusion set is drift-guarded against the live lock file."""

    def test_is_runtime_state_matching(self):
        self.assertTrue(_portable.is_runtime_state(".skill-lock.json"))
        self.assertTrue(_portable.is_runtime_state("skills/cline-sdk/SKILL.md"))
        # backslash-separated snapshot keys must also be recognised
        self.assertTrue(_portable.is_runtime_state("skills\\cline-sdk\\SKILL.md"))
        self.assertTrue(_portable.is_runtime_state(
            "skills/building-pydantic-ai-agents/SKILL.md"))
        self.assertTrue(_portable.is_runtime_state(
            "skills/math-olympiad/references/x.md"))
        # everything else is proof-covered
        self.assertFalse(_portable.is_runtime_state("skills/pdf/SKILL.md"))
        self.assertFalse(_portable.is_runtime_state("skills/cline-sdk-extra/SKILL.md"))
        self.assertFalse(_portable.is_runtime_state("manifest.yaml"))

    def test_exclusion_set_matches_live_lock_file(self):
        """Drift guard: if Cline starts (or stops) managing skills, the live
        lock file and CLINE_MANAGED_SKILLS must be reconciled deliberately."""
        lock = os.path.join(_portable.home(), ".agents", ".skill-lock.json")
        if not os.path.isfile(lock):
            self.skipTest("no Cline lock file on this host")
        with open(lock, "r", encoding="utf-8") as f:
            data = json.load(f)
        live = set(data.get("skills", {}))
        self.assertEqual(live, set(_portable.CLINE_MANAGED_SKILLS),
                         "Cline-managed skill set drifted from the exclusion "
                         "policy — update _portable.CLINE_MANAGED_SKILLS "
                         "after review")


class TestScriptsCompile(unittest.TestCase):
    def test_all_scripts_compile(self):
        import py_compile
        for fn in sorted(os.listdir(SCRIPTS)):
            if fn.endswith(".py"):
                py_compile.compile(os.path.join(SCRIPTS, fn), doraise=True)


class TestRegisterRuns(unittest.TestCase):
    def test_check_source_pins_passes(self):
        if not os.path.isdir(VENDOR_CLONE):
            self.skipTest("vendor clone not present on this host")
        import register_codex_skills as r
        # check_source_pins exits non-zero on failure; calling it directly must
        # not raise SystemExit on a correctly pinned host.
        r.check_source_pins()


if __name__ == "__main__":
    unittest.main(verbosity=2)