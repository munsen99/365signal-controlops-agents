#!/usr/bin/env python3
"""Phase 3 (MS) additive-only proof: every file in the pre-install snapshot must
be byte-identical afterwards; report only additions. Expected skill dirs: 247
(42 pre-existing + 205 microsoft/skills)."""
import hashlib, json, os, sys

snap = json.load(open('/mnt/Storage/AI/Hermes/workspace/skills-registry/pre-install-snapshot-3ms.json'))
root = os.path.expanduser('~/.agents')
changed = []
for rel, h in snap.items():
    p = os.path.join(root, rel)
    if not os.path.exists(p):
        changed.append(('DELETED', rel)); continue
    cur = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    if cur != h:
        changed.append(('MODIFIED', rel))
print('snapshot entries:', len(snap))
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
print('skill dirs now:', len(dirs), '(expected 247)')
missing_skill_md = [d for d in dirs if not os.path.isfile(os.path.join(sd, d, 'SKILL.md'))]
print('skill dirs missing SKILL.md:', len(missing_skill_md))
lock = os.path.join(root, '.skill-lock.json')
print('.skill-lock.json unchanged:', snap.get('.skill-lock.json') == hashlib.sha256(open(lock, 'rb').read()).hexdigest())
ok = not changed and len(dirs) == 247 and not missing_skill_md
print('ADDITIVE-ONLY PROOF:', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
