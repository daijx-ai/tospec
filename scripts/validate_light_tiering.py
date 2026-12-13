#!/usr/bin/env python3
"""Verify that ToSpec's inline Light shortcut is no weaker than router §0."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


# Match whole phrases within their governing clause. A keyword elsewhere
# (including the router's guidance column) cannot establish an exclusion.
SKILL_EXCLUSIONS = {
    "confirmed_product_contract": {"confirmed product behavior or Contract"},
    "schema_shared_persisted_data": {"schema", "persisted/shared-data"},
    "authorization_security_boundary": {"authorization or security boundary"},
    "global_cross_runtime_rule": {"global or cross-runtime rule"},
    "production_ci_release_deployment_runtime": {"production/CI/release/deployment/runtime-configuration"},
    "external_system": {"external-system change"},
}
ROUTER_EXCLUSIONS = {
    "confirmed product/Contract": "confirmed_product_contract",
    "shared or persisted schema/data": "schema_shared_persisted_data",
    "authorization/security boundary": "authorization_security_boundary",
    "global/cross-runtime rule": "global_cross_runtime_rule",
    "production/CI/release/deployment/runtime configuration": "production_ci_release_deployment_runtime",
    "irreversible": "irreversible",
    "irreversible action": "irreversible",
    "material external-system change": "external_system",
}


def line_containing(text: str, marker: str, label: str) -> str:
    for line in text.splitlines():
        if marker in line:
            return line
    raise ValueError(f"{label}: missing marker {marker!r}")


def skill_boundaries(line: str, errors: list[str]) -> set[str]:
    sentence = " ".join(line.split(".", 1)[0].split()).replace("security-boundary", "security boundary")
    prefix = (
        "A clearly Light task has one requested behavior, a target discoverable "
        "in the current repository, local reversibility, and no "
    )
    if not sentence.startswith(prefix):
        errors.append("skill: expected local reversibility followed by 'and no' exclusions")
        return set()

    terms = set(re.split(r",\s*(?:or )?", sentence[len(prefix):]))
    if terms - set().union(*SKILL_EXCLUSIONS.values()):
        errors.append("skill: unclassified Light exclusion; check wording and polarity")
    return {"irreversible"} | {
        name for name, required in SKILL_EXCLUSIONS.items() if required <= terms
    }


def router_boundaries(line: str, errors: list[str]) -> set[str]:
    definition = line.split("| **Light** |", 1)[1].split("|", 1)[0]
    clauses = [part.strip() for part in definition.split(";")]
    # Only recognized work qualifiers may precede the first exclusion.
    qualifiers = {"bounded", "tightly coupled", "read-only", "locally reversible"}
    if clauses[0].endswith(" work") and set(re.split(r",\s*| or ", clauses[0][:-5])) <= qualifiers:
        clauses.pop(0)

    found = set()
    for clause in clauses:
        # A single 'no' governs a comma list, never the next semicolon clause.
        if not clause.startswith("no "):
            errors.append("router §0: unclassified clause; expected 'no' before each exclusion group")
            continue
        for term in re.split(r",\s*(?:or )?", clause[3:]):
            if term not in ROUTER_EXCLUSIONS:
                errors.append(f"router §0: unclassified boundary {term!r}; update validator aliases")
            else:
                found.add(ROUTER_EXCLUSIONS[term])
    return found


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--skill",
        default=str(Path(__file__).resolve().parents[1] / "SKILL.md"),
    )
    parser.add_argument("--router", required=True)
    parser.add_argument("--global-entry")
    args = parser.parse_args()

    skill_text = Path(args.skill).read_text(encoding="utf-8")
    router_text = Path(args.router).read_text(encoding="utf-8")
    skill_line = line_containing(skill_text, "A clearly Light task", "skill")
    router_line = line_containing(router_text, "| **Light** |", "router")

    errors: list[str] = []
    skill_set = skill_boundaries(skill_line, errors)
    router_set = router_boundaries(router_line, errors)
    missing = sorted(router_set - skill_set)

    if router_set != set(ROUTER_EXCLUSIONS.values()):
        errors.append("router normalization is incomplete; update validator aliases")
    if missing:
        errors.append("inline Light shortcut is weaker than router §0: " + ", ".join(missing))

    if args.global_entry:
        global_text = Path(args.global_entry).read_text(encoding="utf-8")
        global_line = line_containing(global_text, "若当前任务已加载", "global entry")
        required = ("不弱于 §0", "内联判 Light 必须蕴含 §0 判 Light", "非 Light")
        if "等价" in global_line:
            errors.append("global entry still claims exact equivalence")
        for marker in required:
            if marker not in global_line:
                errors.append(f"global entry missing invariant marker: {marker}")

    result = {
        "status": "pass" if not errors else "fail",
        "skill_boundaries": sorted(skill_set),
        "router_boundaries": sorted(router_set),
        "missing_from_skill": missing,
        "errors": errors,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
