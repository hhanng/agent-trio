import json
from pathlib import Path


def write_json_report(base_dir, filename, payload):
    base = Path(base_dir).resolve()
    target = (base / filename).resolve()
    if not target.is_relative_to(base) or target == base:
        raise ValueError("Invalid report path")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return target
