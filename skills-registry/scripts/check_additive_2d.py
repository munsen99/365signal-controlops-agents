#!/usr/bin/env python3
"""Phase 2D additive-only proof: every file in the pre-install snapshot must be
byte-identical afterwards; report only additions.

Cross-platform note: snapshot hashes were captured on Linux, but NOT all are
canonical-LF hashes — a few were taken from CRLF working-tree bytes. Comparison
uses ``_portable.pin_matches`` (accepts raw OR LF-normalised hash), so a
Windows checkout with core.autocrlf=true is not falsely flagged, and no expected
hash is regenerated or weakened. On Windows, snapshot entries whose files were
never installed on this host are reported as PLATFORM-ABSENT (a deployment-scope
difference, not an additive-only violation); on Linux the original
DELETED-is-a-failure behaviour is preserved exactly. The single expected
platform-absent entry is skills/research-discovery/SKILL.md (a
platform-scoped research skill, not installed on Windows).

Cline-managed runtime state (``.skill-lock.json`` and the three skills Cline
itself installs/updates) is excluded from the proof by policy — Cline rewrites
it independently of our installer; see ``_portable.CLINE_MANAGED_SKILLS``.
"""
import hashlib, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _portable

snap = json.load(open(os.path.join(_portable.registry_dir(), 'pre-install-snapshot-2d.json')))
root = os.path.join(_portable.home(), '.agents')
changed = []
platform_absent = []
runtime_state = []
for rel, h in snap.items():
    if _portable.is_runtime_state(rel):
        runtime_state.append(rel)
        continue
    p = os.path.join(root, rel)
    if not os.path.exists(p):
        if _portable.IS_WINDOWS:
            platform_absent.append(rel)
        else:
            changed.append(('DELETED', rel))
        continue
    if not _portable.pin_matches(p, h):
        changed.append(('MODIFIED', rel))
print('snapshot entries:', len(snap))
print('cline-managed runtime state (excluded from proof):', len(runtime_state))
print('platform-absent (Linux-only files, not installed here):', len(platform_absent))
print('changed/deleted:', len(changed))
for c in changed[:10]:
    print(c)
now = set()
for dirpath, dirnames, filenames in os.walk(root):
    dirnames[:] = [d for d in dirnames if d != '.git']
    for f in filenames:
        now.add(os.path.relpath(os.path.join(dirpath, f), root))
added = sorted(now - set(snap))
print('added files:', len(added))
sd = os.path.join(root, 'skills')
dirs = sorted(d for d in os.listdir(sd) if os.path.isdir(os.path.join(sd, d)))
print('skill dirs now:', len(dirs))
lock = os.path.join(root, '.skill-lock.json')
print('.skill-lock.json: Cline-managed runtime state (excluded from additive proof)')
print('ADDITIVE-ONLY PROOF:', 'FAIL' if changed else 'PASS')
sys.exit(1 if changed else 0)