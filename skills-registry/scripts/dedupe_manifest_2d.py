#!/usr/bin/env python3
"""Phase 2D: remove duplicate security-* entries from manifest.yaml, keeping the
first occurrence (the in-place upgraded one with priority 3, targets [cline, hermes])."""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _portable

MAN = os.path.join(_portable.registry_dir(), "manifest.yaml")
text = open(MAN).read()

for name in ("security-best-practices", "security-ownership-map", "security-threat-model"):
    pat = re.compile(r"  - name: " + re.escape(name) + r"\n(?: {4,6}\S[^\n]*\n)*")
    matches = list(pat.finditer(text))
    assert len(matches) == 2, (name, len(matches))
    # remove the later (block) occurrence
    m = matches[1]
    text = text[:m.start()] + text[m.end():]

open(MAN, "w").write(text)

import yaml
m = yaml.safe_load(open(MAN))
names = [s["name"] for s in m["skills"]]
dupes = sorted({n for n in names if names.count(n) > 1})
print("skills entries:", len(names), "| dupes:", dupes)
sec = [s for s in m["skills"] if s["name"].startswith("security")]
for s in sec:
    print(s["name"], "priority:", s["priority"], "targets:", s["targets"], "status:", s["status"])
print("YAML OK")