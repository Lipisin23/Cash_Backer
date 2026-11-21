"""Export FastAPI OpenAPI schema to docs/openapi.json and docs/openapi.yaml."""

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT_DIR.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.main import app  # noqa: E402


def export_specs(output_dir: Path | None = None) -> tuple[Path, Path | None]:
    target_dir = output_dir or (REPO_ROOT / "docs")
    target_dir.mkdir(parents=True, exist_ok=True)

    schema = app.openapi()

    json_path = target_dir / "openapi.json"
    json_path.write_text(
        json.dumps(schema, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    yaml_path: Path | None = None
    try:
        import yaml

        yaml_path = target_dir / "openapi.yaml"
        yaml_path.write_text(
            yaml.safe_dump(schema, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
    except ImportError:
        pass

    return json_path, yaml_path


if __name__ == "__main__":
    json_out, yaml_out = export_specs()
    print(f"Exported: {json_out}")
    if yaml_out:
        print(f"Exported: {yaml_out}")
