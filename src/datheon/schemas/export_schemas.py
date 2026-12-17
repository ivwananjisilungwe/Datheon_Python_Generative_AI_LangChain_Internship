"""Export Pydantic JSON Schemas for the Task 1 document types.

Generated files live in ``docs/schemas/`` and are regenerated with::

    python -m datheon.schemas.export_schemas [output_dir]
"""

import json
from pathlib import Path

from datheon.schemas.invoice import Invoice
from datheon.schemas.resume import Resume

SCHEMA_VERSION = "1.0"


def schema_documents() -> dict[str, dict]:
    """Return the JSON Schema document for each Task 1 document type."""
    return {
        "invoice": Invoice.model_json_schema(),
        "resume": Resume.model_json_schema(),
    }


def write_json_schemas(output_dir: str | Path) -> list[Path]:
    """Write ``invoice.schema.json`` / ``resume.schema.json``; return paths."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for name, document in schema_documents().items():
        path = out / f"{name}.schema.json"
        path.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> int:
    args = list(argv) if argv is not None else []
    target = args[0] if args else "docs/schemas"
    for path in write_json_schemas(target):
        print(f"wrote {path}")  # noqa: T201
    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main())
