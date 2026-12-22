#!/usr/bin/env python3
"""Cross-platform helpers shared by the skills-registry scripts.

Portability contract (Windows + Linux, identical integrity semantics):

* Paths resolve from the script location / user home — never from a hardcoded
  absolute Linux path. The registry directory is the parent of ``scripts/``.
* Line endings: the integrity pins (expected SHA-256 values embedded in the
  scripts and inventory JSON files) were captured on the Linux host, but NOT
  all of them are canonical-LF hashes: a few were taken from CRLF working-tree
  bytes (e.g. playwright/LICENSE.txt). With ``core.autocrlf=true`` a Windows
  checkout materialises CRLF bytes, so raw hashes differ from LF pins even when
  the content is identical. ``sha256_lf`` / ``sha256_file_lf`` normalise
  CRLF -> LF before hashing, and ``pin_matches`` accepts EITHER the raw byte
  hash or the LF-normalised hash — a file matches its pin whether the pin was
  captured from CRLF or LF bytes, on both platforms. Content drift (any byte
  other than line endings) alters both hashes and still fails.
* Cline-managed runtime state (``.skill-lock.json`` and the three skills Cline
  itself installs/updates — see ``CLINE_MANAGED_SKILLS``) is excluded from the
  additive-only proof: Cline rewrites it independently of our installer, so the
  proof covers exactly the files OUR installer owns. The exclusion set is
  drift-guarded by test_registry.py against the live lock file.
* Writes use ``write_text_lf`` so installed files are byte-identical on every
  platform (deterministic LF output), instead of inheriting ``os.linesep``.

Deployment scope: the three research skills (research-discovery,
365signal-research, idle-research) have canonical sources that exist only in
the Linux/Hermes 365signal-research workspace. On Windows they are reported
as ``SKIPPED — PLATFORM EXCLUDED`` (a deliberate deployment-scope decision,
never a validation failure). On Linux their existing registration and
validation behaviour is unchanged.
"""
import hashlib
import os
import sys

IS_WINDOWS = os.name == "nt"

# Pinned upstream revision of the openai/skills vendor clone
# (~/.codex/vendor_imports/skills). Single source of truth: scripts that
# reference the pin should import this constant rather than re-defining it.
VENDOR_COMMIT = "49f948faa9258a0c61caceaf225e179651397431"

# Skills whose canonical source is Linux/Hermes-only (deployment scope).
# On Windows these are SKIPPED — PLATFORM EXCLUDED, not missing sources.
PLATFORM_EXCLUDED = ("research-discovery", "365signal-research", "idle-research")


def registry_dir():
    """Absolute path of the skills-registry directory (parent of scripts/)."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def scripts_dir():
    """Absolute path of the scripts/ directory."""
    return os.path.dirname(os.path.abspath(__file__))


def home():
    """Current user's home directory (portable: %USERPROFILE% / $HOME)."""
    return os.path.expanduser("~")


def crlf_to_lf(data: bytes) -> bytes:
    """Normalise CRLF line endings to LF (idempotent; no-op on LF input)."""
    return data.replace(b"\r\n", b"\n")


def is_binary(data: bytes) -> bool:
    """Content-based binary detection (git-style: presence of a NUL byte).

    CRLF->LF normalisation is only safe for text: applying it to binary
    payloads (PNG, etc.) corrupts bytes that legitimately contain 0x0D 0x0A
    pairs, which would make sha256_file_lf disagree with raw pinned hashes.
    Detection is content-based, never extension-based, so it works for any
    file type on both platforms.
    """
    return b"\x00" in data


def sha256_lf(data: bytes) -> str:
    """SHA-256 of CRLF-normalised bytes — the canonical form of every pin."""
    return hashlib.sha256(crlf_to_lf(data)).hexdigest()


def sha256_file_lf(path) -> str:
    """SHA-256 of a file's bytes with CRLF normalised to LF (text only).

    Compared against the *existing* pinned hashes (never regenerated), so
    integrity checking is preserved exactly: only the platform's line-ending
    translation is undone before comparison. Binary files (NUL byte present)
    are hashed raw — normalisation would corrupt them.
    """
    with open(path, "rb") as f:
        data = f.read()
    if is_binary(data):
        return hashlib.sha256(data).hexdigest()
    return sha256_lf(data)


def sha256_file_raw(path) -> str:
    """SHA-256 of a file's exact bytes — no normalisation of any kind."""
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def pin_matches(path, pin) -> bool:
    """Dual pin comparison: accept the raw byte hash OR the LF-normalised hash.

    Some integrity pins were captured from CRLF working-tree bytes (e.g.
    playwright/LICENSE.txt on a host with core.autocrlf=true); others are
    canonical LF hashes computed on Linux. Accepting either form preserves
    integrity — any content change other than line endings alters BOTH hashes
    — while remaining platform-agnostic: a file matches its pin whether the
    pin was captured from CRLF or LF bytes. Binary files (NUL byte present)
    are only ever compared raw, since normalisation would corrupt them.
    """
    with open(path, "rb") as f:
        data = f.read()
    if is_binary(data):
        return hashlib.sha256(data).hexdigest() == pin
    return (hashlib.sha256(data).hexdigest() == pin
            or sha256_lf(data) == pin)


# Cline-managed runtime state: skills Cline itself installs and updates
# (recorded in ~/.agents/.skill-lock.json, sourceType "github"). Cline
# rewrites these independently of our installer, so they are excluded from
# the additive-only proof — the proof covers files OUR installer owns.
# The set is static and drift-guarded by test_registry.py against the live
# lock file: if Cline manages a new skill, the test forces a policy review.
CLINE_MANAGED_SKILLS = ("building-pydantic-ai-agents", "cline-sdk",
                        "math-olympiad")
CLINE_MANAGED_FILES = (".skill-lock.json",)


def is_runtime_state(rel) -> bool:
    """True for Cline-managed runtime state (excluded from additive proof).

    ``rel`` is a snapshot-relative path with forward slashes, e.g.
    ``skills/cline-sdk/SKILL.md`` or ``.skill-lock.json``.
    """
    parts = rel.replace("\\", "/").split("/")
    if parts[0] == "skills" and len(parts) > 1 and parts[1] in CLINE_MANAGED_SKILLS:
        return True
    return rel in CLINE_MANAGED_FILES


def read_text_lf(path):
    """Read a text file with CRLF normalised to LF (universal newlines)."""
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read().replace("\r\n", "\n")


def write_text_lf(path, text):
    """Write text with LF newlines on every platform (deterministic bytes)."""
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text.replace("\r\n", "\n"))


def is_platform_excluded(name):
    """True when the named research skill is out of deployment scope here.

    On Windows the three research skills are excluded (their canonical sources
    live in the Linux/Hermes workspace only); callers must report
    ``SKIPPED — PLATFORM EXCLUDED`` rather than treating them as failures.
    On Linux nothing is excluded and behaviour is unchanged.
    """
    return IS_WINDOWS and name in PLATFORM_EXCLUDED


def skip_report(name):
    """Print the standard SKIPPED — PLATFORM EXCLUDED line for a research skill."""
    print(f"SKIPPED — PLATFORM EXCLUDED: {name} "
          "(canonical source is Linux/Hermes-only; deployment scope)")


def git_head(clone_dir):
    """HEAD commit of a git clone, or None when git/the clone is unavailable."""
    try:
        import subprocess
        out = subprocess.run(
            ["git", "-C", clone_dir, "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=15)
        if out.returncode == 0:
            return out.stdout.strip()
    except Exception:
        pass
    return None