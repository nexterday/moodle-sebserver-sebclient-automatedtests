"""Writes state/e2e-course.json (what Moodle should create) from config/settings.yaml. (c) 2026 nexterday, MIT."""
import json
from pathlib import Path
import yaml
root = Path(__file__).resolve().parent.parent
c = yaml.safe_load((root / "config" / "settings.yaml").read_text(encoding="utf-8"))
(root / "state").mkdir(exist_ok=True)
(root / "state" / "e2e-course.json").write_text(json.dumps({"course": c["course"], "users": c["users"]}, indent=1), encoding="utf-8")
print("wrote state/e2e-course.json")
