#!/usr/bin/env python3
"""Set Hermes dashboard-managed skill enable/disable state.

Enablement in Hermes is PER-PROFILE: the disabled list lives in each profile's
``config.yaml`` under ``skills.disabled`` (written by the dashboard's
``PUT /api/skills/toggle`` endpoint via ``save_disabled_skills``). This script
uses the exact same write path the dashboard uses, so dashboard toggling keeps
working and remains the authoritative surface:

    config_write_scope(profile) -> load_config() -> save_disabled_skills() -> save_config()

Run INSIDE the hermes container (hermes_cli must be importable):

    docker exec hermes python3 /opt/data/workspace/skills-registry/scripts/set_skill_state.py \
        --profile controlops-msft-validator \
        --disable math-olympiad building-pydantic-ai-agents

    # re-enable via the same path (or simply use the dashboard UI):
    docker exec hermes python3 /opt/data/workspace/skills-registry/scripts/set_skill_state.py \
        --profile controlops-msft-validator --enable math-olympiad

Notes:
- ``ESSENTIAL_SKILLS`` (currently only ``hermes-agent``) can never be disabled
  from any surface; Hermes drops them silently, same as the dashboard does.
- Omit ``--profile`` to target the active profile (``data/active_profile``).
"""
import argparse
import sys

sys.path.insert(0, "/opt/hermes")

from hermes_cli.web_routers._common import config_write_scope
from hermes_cli.config import load_config
from hermes_cli.skills_config import get_disabled_skills, save_disabled_skills


def main() -> int:
    ap = argparse.ArgumentParser(description="Set Hermes skill enable/disable state (dashboard write path).")
    ap.add_argument("--profile", default=None, help="profile name (default: active profile)")
    ap.add_argument("--disable", nargs="*", default=[], help="skill names to disable")
    ap.add_argument("--enable", nargs="*", default=[], help="skill names to enable")
    args = ap.parse_args()

    with config_write_scope(args.profile):
        config = load_config()
        before = sorted(get_disabled_skills(config))
        disabled = set(before) | set(args.disable)
        disabled -= set(args.enable)
        save_disabled_skills(config, disabled)
        after = sorted(get_disabled_skills(config))

    print(f"profile: {args.profile or '(active)'}")
    print(f"before: {before}")
    print(f"after:  {after}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())