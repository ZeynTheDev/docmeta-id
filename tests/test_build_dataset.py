from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_dataset import (  # noqa: E402
    load_and_validate_records,
    normalize_subject_source_field,
    write_jsonl,
)

SCHEMA = json.loads((ROOT / "schemas" / "document_record.schema.json").read_text(encoding="utf-8"))
SOURCE_FIELD_MAP = {"PERIHAL": ["perihal", "prihal", "hal"], "TENTANG": ["tentang"], "JUDUL": ["judul"]}
FAMILY_TYPES = {
    "correspondence": {"document_types": ["surat_undangan"]},
    "regulation": {"document_types": ["undang_undang"]},
    "decision": {"document_types": ["keputusan", "keputusan_bersama"]},
}


def make_record(document_id: str = "DOC-0001", file_name: str = "images/DOC-0001.jpeg") -> dict:
    return {
        "schema_version": "1.1",
        "document_id": document_id,
        "file_name": file_name,
        "document_family": "correspondence",
        "document_type": "surat_undangan",
        "document_numbers": ["045/SMPLH/XI/2026"],
        "document_subject": "UNDANGAN RAPAT KOORDINASI",
        "subject_source_field": "PERIHAL",
        "subject_source_field_raw": "Prihal",
        "document_number_details": [
            {"ordinal": 1, "source_line": "Nomor: 045/SMPLH/XI/2026", "issuer_label": None}
        ],
        "image_metadata": {"page_number": 1, "width": 1200, "height": 1600, "format": "jpeg"},
        "annotation": {
            "annotator_id": "A01",
            "verification_status": "human_verified",
            "guideline_version": "1.1",
        },
    }


def write_annotations(root: Path, records: list[dict], relative: str = "annotations/surat_dinas/batch.json") -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def setup_image(root: Path, relative: str = "images/DOC-0001.jpeg") -> None:
    image_path = root / "data" / relative
    image_path.parent.mkdir(parents=True, exist_ok=True)
    image_path.write_bytes(b"test-image")


def test_subject_source_field_normalization() -> None:
    mapping = {"PERIHAL": ["perihal", "prihal", "hal"], "TENTANG": ["tentang"], "JUDUL": ["judul"]}
    assert normalize_subject_source_field("Prihal", mapping) == "PERIHAL"
    assert normalize_subject_source_field("HAL:", mapping) == "PERIHAL"
    assert normalize_subject_source_field("perihal.", mapping) == "PERIHAL"
    assert normalize_subject_source_field("Tentang", mapping) == "TENTANG"
    assert normalize_subject_source_field("Judul", mapping) == "JUDUL"
    assert normalize_subject_source_field("Hal", mapping) == "PERIHAL"
    assert normalize_subject_source_field("Subject", mapping) == "OTHER"
    assert normalize_subject_source_field(None, mapping) == "UNKNOWN"


def test_loads_nested_annotations_and_validates_image(tmp_path: Path) -> None:
    setup_image(tmp_path)
    write_annotations(tmp_path, [make_record()])

    records, errors, skipped = load_and_validate_records(
        annotations_dir=tmp_path / "annotations",
        data_dir=tmp_path / "data",
        schema=SCHEMA,
        family_types=FAMILY_TYPES,
        included_statuses={"human_verified", "adjudicated"},
        source_field_mapping=SOURCE_FIELD_MAP,
    )

    assert errors == []
    assert skipped == 0
    assert len(records) == 1
    assert records[0]["document_id"] == "DOC-0001"


def test_duplicate_document_ids_are_rejected(tmp_path: Path) -> None:
    setup_image(tmp_path)
    write_annotations(tmp_path, [make_record(), make_record("DOC-0001", "images/DOC-0001.jpeg")])

    records, errors, _ = load_and_validate_records(
        tmp_path / "annotations", tmp_path / "data", SCHEMA, FAMILY_TYPES,
        {"human_verified", "adjudicated"}, source_field_mapping=SOURCE_FIELD_MAP
    )

    assert len(records) == 1  # the overall build is still blocked by the duplicate error
    assert any("duplicate document_id" in error for error in errors)


def test_missing_image_is_rejected(tmp_path: Path) -> None:
    write_annotations(tmp_path, [make_record()])

    records, errors, _ = load_and_validate_records(
        tmp_path / "annotations", tmp_path / "data", SCHEMA, FAMILY_TYPES,
        {"human_verified", "adjudicated"}, source_field_mapping=SOURCE_FIELD_MAP
    )

    assert records == []
    assert any("image not found" in error for error in errors)


def test_path_traversal_is_rejected(tmp_path: Path) -> None:
    record = make_record(file_name="../outside.jpeg")
    write_annotations(tmp_path, [record])

    records, errors, _ = load_and_validate_records(
        tmp_path / "annotations", tmp_path / "data", SCHEMA, FAMILY_TYPES,
        {"human_verified", "adjudicated"}, source_field_mapping=SOURCE_FIELD_MAP
    )

    assert records == []
    assert any("relative path inside data" in error or "escapes the data directory" in error for error in errors)


def test_family_and_document_type_must_match(tmp_path: Path) -> None:
    setup_image(tmp_path)
    record = make_record()
    record["document_family"] = "regulation"
    write_annotations(tmp_path, [record])

    records, errors, _ = load_and_validate_records(
        tmp_path / "annotations", tmp_path / "data", SCHEMA, FAMILY_TYPES,
        {"human_verified", "adjudicated"}, source_field_mapping=SOURCE_FIELD_MAP
    )

    assert records == []
    assert any("not registered under document_family" in error for error in errors)


def test_number_details_must_align_with_numbers(tmp_path: Path) -> None:
    setup_image(tmp_path)
    record = make_record()
    record["document_numbers"] = ["A/1", "B/2"]
    write_annotations(tmp_path, [record])

    records, errors, _ = load_and_validate_records(
        tmp_path / "annotations", tmp_path / "data", SCHEMA, FAMILY_TYPES,
        {"human_verified", "adjudicated"}, source_field_mapping=SOURCE_FIELD_MAP
    )

    assert records == []
    assert any("length must match" in error for error in errors)


def test_pending_records_are_excluded_by_default(tmp_path: Path) -> None:
    setup_image(tmp_path)
    record = make_record()
    record["annotation"]["verification_status"] = "pending"
    write_annotations(tmp_path, [record])

    records, errors, skipped = load_and_validate_records(
        tmp_path / "annotations", tmp_path / "data", SCHEMA, FAMILY_TYPES,
        {"human_verified", "adjudicated"}, source_field_mapping=SOURCE_FIELD_MAP
    )

    assert errors == []
    assert records == []
    assert skipped == 1


def test_raw_and_canonical_subject_source_fields_must_match(tmp_path: Path) -> None:
    setup_image(tmp_path)
    record = make_record()
    record["subject_source_field_raw"] = "Tentang"
    record["subject_source_field"] = "PERIHAL"
    write_annotations(tmp_path, [record])

    records, errors, _ = load_and_validate_records(
        tmp_path / "annotations", tmp_path / "data", SCHEMA, FAMILY_TYPES,
        {"human_verified", "adjudicated"}, source_field_mapping=SOURCE_FIELD_MAP
    )

    assert records == []
    assert any("does not match the canonical value" in error for error in errors)


def test_jsonl_writer_creates_utf8_json_lines(tmp_path: Path) -> None:
    output = tmp_path / "data" / "metadata.jsonl"
    records = [make_record()]
    write_jsonl(records, output)

    line = output.read_text(encoding="utf-8").strip()
    assert json.loads(line)["document_subject"] == "UNDANGAN RAPAT KOORDINASI"
    assert "\n" not in line


def test_image_metadata_format_must_match_file_extension(tmp_path: Path) -> None:
    setup_image(tmp_path)
    record = make_record()
    record["image_metadata"]["format"] = "png"
    write_annotations(tmp_path, [record])

    records, errors, _ = load_and_validate_records(
        tmp_path / "annotations", tmp_path / "data", SCHEMA, FAMILY_TYPES,
        {"human_verified", "adjudicated"}, source_field_mapping=SOURCE_FIELD_MAP
    )

    assert records == []
    assert any("does not match file extension" in error for error in errors)
