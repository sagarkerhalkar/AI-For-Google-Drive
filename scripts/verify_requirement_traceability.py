from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "config" / "requirement_traceability.json"
ALLOWED_STATUSES = {"implemented", "partial", "planned", "blocked"}


def main() -> None:
    payload = json.loads(REGISTER.read_text(encoding="utf-8"))
    requirements = payload.get("requirements") or []
    if not requirements:
        raise SystemExit("Traceability register is empty")

    seen: set[str] = set()
    errors: list[str] = []
    for item in requirements:
        requirement_id = str(item.get("id") or "").strip()
        if not requirement_id:
            errors.append("A requirement has no ID")
            continue
        if requirement_id in seen:
            errors.append(f"Duplicate requirement ID: {requirement_id}")
        seen.add(requirement_id)
        if item.get("status") not in ALLOWED_STATUSES:
            errors.append(f"{requirement_id}: invalid status")
        tests = item.get("tests") or []
        if not tests:
            errors.append(f"{requirement_id}: no automated evidence")

    mandatory_prefixes = {"ENG-PLATFORM", "ENG-BROWSER", "ENG-OS", "ENG-DEBUG", "ENG-CICD", "ENG-COVERAGE", "ENG-TRACE", "ENG-GIT"}
    for prefix in mandatory_prefixes:
        if not any(item.startswith(prefix) for item in seen):
            errors.append(f"Missing mandatory engineering requirement prefix: {prefix}")

    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Traceability verified: {len(requirements)} requirements")


if __name__ == "__main__":
    main()
