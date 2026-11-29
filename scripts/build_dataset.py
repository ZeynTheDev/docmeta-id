#!/usr/bin/env python3
"""Validate annotation JSON files and build data/metadata.jsonl.

Run from the code repository, with a local clone of the Hugging Face dataset:

    python scripts/build_dataset.py --dataset-root /path/to/docmeta-id-dataset --phase pilot --check
    python scripts/build_dataset.py --dataset-root /path/to/docmeta-id-dataset --phase pilot --build

The script never edits annotation JSON files. Use normalize_annotations.py for
an explicit, separately reviewed schema migration.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Iterable

try:
    import yaml
    from jsonschema import Draft202012Validator
except ImportError as exc:  # pragma: no cover - environment-specific message
    raise SystemExit(
        "Missing dependency. Install project requirements with: pip install -r requirements.txt"
    ) from exc


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def load_config(config_path: Path) -> dict[str, Any]:
    """Load the dataset YAML configuration."""
    try:
        config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Dataset config not found: {config_path}") from exc
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in {config_path}: {exc}") from exc

    if not isinstance(config, dict) or not isinstance(config.get("dataset"), dict):
        raise ValueError(f"{config_path} must contain a top-level 'dataset' mapping.")
    return config["dataset"]


def normalize_subject_source_field(
    raw_value: str | None,
    normalization_config: dict[str, list[str]],
) -> str:
    """Map a visible raw label to its controlled canonical category.

    Comparison is case-insensitive and ignores surrounding whitespace and
    trailing colon/period punctuation. The raw value itself is never modified.
    """
    if raw_value is None or not str(raw_value).strip():
        return "UNKNOWN"

    def key(value: str) -> str:
        value = value.casefold().strip()
        value = re.sub(r"[:：.。]+$", "", value).strip()
        value = re.sub(r"\s+", " ", value)
        return value

    raw_key = key(str(raw_value))
    for canonical, aliases in normalization_config.items():
        candidates = [canonical, *(aliases or [])]
        if raw_key in {key(str(candidate)) for candidate in candidates}:
            return canonical
    return "OTHER"


def _resolve_path(base: Path, value: str | Path) -> Path:
    path = Path(value)
    return path.resolve() if path.is_absolute() else (base / path).resolve()


def _format_schema_error(error: Any) -> str:
    location = ".".join(str(part) for part in error.absolute_path) or "<root>"
    return f"{location}: {error.message}"


def _validate_relative_image_path(file_name: str, data_dir: Path, doc_id: str) -> str | None:
    """Return an error string if file_name is unsafe or the image is missing."""
    if "\\" in file_name:
        return f"[{doc_id}] file_name must use forward slashes: {file_name!r}"

    relative_path = Path(file_name)
    if relative_path.is_absolute() or ".." in relative_path.parts:
        return f"[{doc_id}] file_name must be a relative path inside data/: {file_name!r}"

    data_root = data_dir.resolve()
    image_path = (data_root / relative_path).resolve()
    try:
        image_path.relative_to(data_root)
    except ValueError:
        return f"[{doc_id}] file_name escapes the data directory: {file_name!r}"

    if not image_path.is_file():
        return f"[{doc_id}] image not found: {image_path}"
    return None


def load_and_validate_records(
    annotations_dir: Path,
    data_dir: Path,
    schema: dict[str, Any],
    family_types: dict[str, dict[str, Any]],
    included_statuses: set[str],
    include_pending: bool = False,
    source_field_mapping: dict[str, list[str]] | None = None,
) -> tuple[list[dict[str, Any]], list[str], int]:
    """Load nested annotation JSON files and validate each record.

    Returns (eligible_records, errors, skipped_pending_count). No files are
    modified. A record with any validation error is excluded from the result.
    """
    if not annotations_dir.is_dir():
        return [], [f"Annotation directory not found: {annotations_dir}"], 0

    json_files = sorted(annotations_dir.rglob("*.json"))
    if not json_files:
        return [], [f"No annotation JSON files found recursively in {annotations_dir}"], 0

    validator = Draft202012Validator(schema)
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    seen_ids: dict[str, Path] = {}
    skipped_pending = 0
    allowed_statuses = included_statuses | ({"pending"} if include_pending else set())

    for json_file in json_files:
        try:
            payload = json.loads(json_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{json_file}: cannot read valid JSON: {exc}")
            continue

        if not isinstance(payload, list):
            errors.append(f"{json_file}: top-level JSON value must be an array.")
            continue

        for index, record in enumerate(payload):
            location = f"{json_file} item #{index + 1}"
            if not isinstance(record, dict):
                errors.append(f"{location}: each annotation item must be an object.")
                continue

            record_errors: list[str] = []
            doc_id = record.get("document_id")
            if isinstance(doc_id, str) and doc_id:
                previous = seen_ids.get(doc_id)
                if previous is not None:
                    record_errors.append(
                        f"duplicate document_id {doc_id!r}; first seen in {previous}"
                    )
                else:
                    seen_ids[doc_id] = json_file

            for validation_error in sorted(
                validator.iter_errors(record), key=lambda err: list(err.absolute_path)
            ):
                record_errors.append(f"schema error: {_format_schema_error(validation_error)}")

            family = record.get("document_family")
            doc_type = record.get("document_type")
            family_config = family_types.get(family) if isinstance(family, str) else None
            if family_config is not None:
                allowed_types = set(family_config.get("document_types", []))
                if doc_type not in allowed_types:
                    record_errors.append(
                        f"document_type {doc_type!r} is not registered under document_family {family!r}"
                    )

            if source_field_mapping is not None:
                expected_source_field = normalize_subject_source_field(
                    record.get("subject_source_field_raw"), source_field_mapping
                )
                if record.get("subject_source_field") != expected_source_field:
                    record_errors.append(
                        "subject_source_field does not match the canonical value derived from subject_source_field_raw "
                        f"(expected {expected_source_field!r})"
                    )

            details = record.get("document_number_details")
            numbers = record.get("document_numbers")
            if isinstance(details, list) and isinstance(numbers, list):
                if len(details) != len(numbers):
                    record_errors.append(
                        "document_number_details length must match document_numbers length"
                    )
                expected_ordinals = list(range(1, len(details) + 1))
                actual_ordinals = [
                    item.get("ordinal") if isinstance(item, dict) else None
                    for item in details
                ]
                if actual_ordinals != expected_ordinals:
                    record_errors.append(
                        "document_number_details ordinal values must be consecutive from 1 in array order"
                    )

            file_name = record.get("file_name")
            if isinstance(file_name, str) and file_name:
                image_error = _validate_relative_image_path(
                    file_name, data_dir, str(doc_id or f"item #{index + 1}")
                )
                if image_error:
                    record_errors.append(image_error)

                image_metadata = record.get("image_metadata")
                if isinstance(image_metadata, dict) and image_metadata.get("format"):
                    extension = Path(file_name).suffix.lower().lstrip(".")
                    stored_format = str(image_metadata["format"]).lower().lstrip(".")
                    equivalent_jpeg = {extension, stored_format} <= {"jpg", "jpeg"}
                    if extension and stored_format != extension and not equivalent_jpeg:
                        record_errors.append(
                            f"image_metadata.format {stored_format!r} does not match file extension {extension!r}"
                        )

            annotation = record.get("annotation")
            status = annotation.get("verification_status") if isinstance(annotation, dict) else None
            if status == "pending" and not include_pending:
                skipped_pending += 1
            elif status not in allowed_statuses:
                record_errors.append(
                    f"verification_status {status!r} is not eligible for this build"
                )

            if record_errors:
                errors.extend(f"{location}: {message}" for message in record_errors)
                continue

            if status in allowed_statuses:
                records.append(record)

    records.sort(key=lambda item: item["document_id"])
    return records, errors, skipped_pending


def print_quota_report(
    records: list[dict[str, Any]],
    quota_profile: dict[str, Any],
) -> bool:
    """Print quota progress and return True if every target is met."""
    print(f"\n=== Dataset quota report: {quota_profile.get('description', 'No description')} ===")
    all_met = True

    for quota in quota_profile.get("targets", []):
        family = quota["document_family"]
        allowed_types = quota.get("document_types")
        count = sum(
            1
            for record in records
            if record.get("document_family") == family
            and (allowed_types is None or record.get("document_type") in allowed_types)
        )
        target = int(quota["target"])
        if target == 0:
            status = "EXCLUDED"
        elif count < target:
            status = f"{target - count} remaining"
            all_met = False
        elif count == target:
            status = "COMPLETE"
        else:
            status = f"OVER TARGET by {count - target}"
        print(f"  {quota['label']:<58} {count:>3}/{target:<3}  {status}")

    expected_total = quota_profile.get("expected_total")
    if expected_total is not None:
        print(f"  {'TOTAL':<58} {len(records):>3}/{int(expected_total):<3}")
        if len(records) < int(expected_total):
            all_met = False
    return all_met


def write_jsonl(records: Iterable[dict[str, Any]], output_path: Path) -> None:
    """Atomically write UTF-8 JSON Lines without overwriting on failed validation."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=output_path.parent,
            prefix=f".{output_path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            for record in records:
                temporary_file.write(
                    json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
                )
        os.replace(temporary_path, output_path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink(missing_ok=True)


def _default_schema_path() -> Path:
    candidates = [
        PROJECT_ROOT / "schemas" / "document_record.schema.json",
        PROJECT_ROOT / "docs" / "schema.json",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return candidates[0]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate DocMeta-ID annotation JSON files and build metadata.jsonl."
    )
    parser.add_argument(
        "--dataset-root",
        type=Path,
        default=Path.cwd(),
        help="Root of the local Hugging Face dataset clone (default: current directory).",
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Validate and report only; do not write files.")
    mode.add_argument("--build", action="store_true", help="Validate and write metadata.jsonl if valid.")
    parser.add_argument("--phase", choices=["pilot", "final"], default="pilot")
    parser.add_argument("--include-pending", action="store_true", help="Include pending records (not recommended for training).")
    parser.add_argument("--require-complete", action="store_true", help="Fail unless every quota and total target is met.")
    parser.add_argument("--config", type=Path, default=PROJECT_ROOT / "configs" / "dataset.yaml")
    parser.add_argument("--schema", type=Path, default=_default_schema_path())
    parser.add_argument("--annotations-dir", type=Path, help="Override configured annotation directory.")
    parser.add_argument("--data-dir", type=Path, help="Override configured data directory.")
    parser.add_argument("--output", type=Path, help="Override configured JSONL output path.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    dataset_root = args.dataset_root.resolve()

    try:
        config = load_config(args.config.resolve())
        schema = json.loads(args.schema.resolve().read_text(encoding="utf-8"))
        family_types = config.get("document_families", {})
        paths = config.get("paths", {})
        annotations_dir = _resolve_path(
            dataset_root, args.annotations_dir or paths.get("annotations_dir", "annotations")
        )
        data_dir = _resolve_path(dataset_root, args.data_dir or paths.get("data_dir", "data"))
        output_path = _resolve_path(
            dataset_root, args.output or paths.get("manifest", "data/metadata.jsonl")
        )
        profile = config.get("quota_profiles", {}).get(args.phase)
        if not isinstance(profile, dict):
            raise ValueError(f"No quota profile named {args.phase!r} in {args.config}.")
        included_statuses = set(
            config.get("build", {}).get("include_verification_statuses", ["human_verified", "adjudicated"])
        )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    records, errors, skipped_pending = load_and_validate_records(
        annotations_dir=annotations_dir,
        data_dir=data_dir,
        schema=schema,
        family_types=family_types,
        included_statuses=included_statuses,
        include_pending=args.include_pending,
        source_field_mapping=config.get("subject_source_field_normalization", {}),
    )

    print(f"Dataset root : {dataset_root}")
    print(f"Annotations  : {annotations_dir}")
    print(f"Image root   : {data_dir}")
    print(f"Validated    : {len(records)} eligible records")
    print(f"Pending skip : {skipped_pending}")
    quota_complete = print_quota_report(records, profile)

    if errors:
        print(f"\nVALIDATION FAILED ({len(errors)} issue(s)):", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        print("\nNo metadata.jsonl was written.", file=sys.stderr)
        return 1

    if args.require_complete and not quota_complete:
        print("\nQuota requirement not met. No metadata.jsonl was written.", file=sys.stderr)
        return 1

    if args.check:
        print("\nVALIDATION PASSED. Check mode did not write or modify any files.")
        return 0

    try:
        write_jsonl(records, output_path)
    except OSError as exc:
        print(f"Could not write manifest: {exc}", file=sys.stderr)
        return 2

    print(f"\nBUILD PASSED. Wrote {len(records)} records to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
