from __future__ import annotations

import json
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schemas" / "document_record.schema.json").read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA)


def valid_record() -> dict:
    return {
        "schema_version": "1.1",
        "document_id": "DOC-0001",
        "file_name": "images/DOC-0001.jpeg",
        "document_family": "correspondence",
        "document_type": "surat_undangan",
        "document_numbers": ["045/SMPLH/XI/2026"],
        "document_subject": "UNDANGAN RAPAT KOORDINASI",
        "subject_source_field": "PERIHAL",
        "subject_source_field_raw": "Prihal",
        "annotation": {
            "annotator_id": "A01",
            "verification_status": "human_verified",
            "guideline_version": "1.1",
        },
    }


def test_valid_record_passes_schema() -> None:
    assert list(VALIDATOR.iter_errors(valid_record())) == []


def test_template_group_id_is_not_part_of_schema() -> None:
    record = valid_record()
    record["template_group_id"] = "TPL-001"
    errors = list(VALIDATOR.iter_errors(record))
    assert any("Additional properties are not allowed" in error.message for error in errors)


def test_raw_and_canonical_source_labels_are_required() -> None:
    record = valid_record()
    record.pop("subject_source_field_raw")
    errors = list(VALIDATOR.iter_errors(record))
    assert any("subject_source_field_raw" in error.message for error in errors)


def test_only_canonical_source_label_values_are_allowed() -> None:
    record = valid_record()
    record["subject_source_field"] = "Prihal"
    errors = list(VALIDATOR.iter_errors(record))
    assert any("is not one of" in error.message for error in errors)


def test_document_type_is_controlled() -> None:
    record = valid_record()
    record["document_type"] = "surat_biasa"
    errors = list(VALIDATOR.iter_errors(record))
    assert any("is not one of" in error.message for error in errors)
