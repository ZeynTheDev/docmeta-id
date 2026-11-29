#!/usr/bin/env python3
"""Migrate annotation JSON files to schema 1.1 source-label fields.

Default mode is a dry run. Add --write to modify the annotation JSON files.
The migration preserves the previous subject_source_field value in
subject_source_field_raw, converts subject_source_field to a canonical value,
updates schema_version, and removes the retired template_group_id field.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

# Running this file directly adds its own directory to sys.path.
from build_dataset import load_config, normalize_subject_source_field

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def atomic_write_json(path: Path, payload: Any) -> None:
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            json.dump(payload, temporary_file, ensure_ascii=False, indent=2)
            temporary_file.write("\n")
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink(missing_ok=True)


def migrate_record(record: dict[str, Any], schema_version: str, mapping: dict[str, list[str]]) -> bool:
    """Update a record in place and return whether it changed."""
    before = json.dumps(record, ensure_ascii=False, sort_keys=True)

    if "subject_source_field_raw" not in record:
        # In schema 1.0 this field held the only available source-label value.
        raw_value = record.get("subject_source_field")
        if raw_value is not None and not isinstance(raw_value, str):
            raise ValueError("subject_source_field must be a string or null during migration")
        record["subject_source_field_raw"] = raw_value
    else:
        raw_value = record["subject_source_field_raw"]
        if raw_value is not None and not isinstance(raw_value, str):
            raise ValueError("subject_source_field_raw must be a string or null during migration")

    record["subject_source_field"] = normalize_subject_source_field(raw_value, mapping)
    record["schema_version"] = schema_version

    # Template grouping was intentionally deferred and is not part of schema 1.1.
    record.pop("template_group_id", None)

    after = json.dumps(record, ensure_ascii=False, sort_keys=True)
    return before != after


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Normalize source-field labels and migrate annotation JSON files.")
    parser.add_argument("--annotations-dir", type=Path, default=Path("annotations"))
    parser.add_argument("--config", type=Path, default=PROJECT_ROOT / "configs" / "dataset.yaml")
    parser.add_argument("--write", action="store_true", help="Write migrated JSON files. Without this flag, run a dry run.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        config = load_config(args.config.resolve())
        schema_version = str(config["schema_version"])
        mapping = config.get("subject_source_field_normalization", {})
        annotations_dir = args.annotations_dir.resolve()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    if not annotations_dir.is_dir():
        print(f"Annotation directory not found: {annotations_dir}", file=sys.stderr)
        return 2

    json_files = sorted(annotations_dir.rglob("*.json"))
    if not json_files:
        print(f"No annotation JSON files found recursively in {annotations_dir}", file=sys.stderr)
        return 1

    planned_updates: list[tuple[Path, list[dict[str, Any]], int]] = []
    errors: list[str] = []
    total_changed = 0

    for json_file in json_files:
        try:
            payload = json.loads(json_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{json_file}: cannot read valid JSON: {exc}")
            continue

        if not isinstance(payload, list):
            errors.append(f"{json_file}: top-level JSON value must be an array")
            continue

        changed_count = 0
        try:
            for index, record in enumerate(payload):
                if not isinstance(record, dict):
                    raise ValueError(f"item #{index + 1} is not a JSON object")
                if migrate_record(record, schema_version, mapping):
                    changed_count += 1
        except ValueError as exc:
            errors.append(f"{json_file}: {exc}")
            continue

        total_changed += changed_count
        planned_updates.append((json_file, payload, changed_count))

    if errors:
        print(f"Migration stopped; {len(errors)} file(s) have errors:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        print("No files were written.", file=sys.stderr)
        return 1

    for path, _payload, changed_count in planned_updates:
        print(f"{path}: {changed_count} record(s) to update")

    if not args.write:
        print(f"\nDRY RUN: {total_changed} record(s) would be updated across {len(planned_updates)} file(s).")
        print("Review the report, then rerun with --write to apply the migration.")
        return 0

    try:
        for path, payload, _changed_count in planned_updates:
            atomic_write_json(path, payload)
    except OSError as exc:
        print(f"Write failed: {exc}", file=sys.stderr)
        return 2

    print(f"\nMIGRATION COMPLETE: updated {total_changed} record(s) across {len(planned_updates)} file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
