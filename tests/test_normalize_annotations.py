from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from normalize_annotations import migrate_record  # noqa: E402


def test_migration_preserves_raw_normalizes_and_removes_template_id() -> None:
    record = {
        "schema_version": "1.0",
        "subject_source_field": "Prihal",
        "template_group_id": "TPL-001",
    }
    mapping = {"PERIHAL": ["perihal", "prihal", "hal"], "TENTANG": ["tentang"], "JUDUL": ["judul"]}

    changed = migrate_record(record, "1.1", mapping)

    assert changed is True
    assert record["schema_version"] == "1.1"
    assert record["subject_source_field_raw"] == "Prihal"
    assert record["subject_source_field"] == "PERIHAL"
    assert "template_group_id" not in record


def test_migration_is_idempotent() -> None:
    record = {
        "schema_version": "1.1",
        "subject_source_field_raw": "Tentang",
        "subject_source_field": "TENTANG",
    }
    mapping = {"PERIHAL": ["perihal", "prihal", "hal"], "TENTANG": ["tentang"], "JUDUL": ["judul"]}

    assert migrate_record(record, "1.1", mapping) is False


def test_explicit_null_raw_label_stays_unknown() -> None:
    record = {
        "schema_version": "1.0",
        "subject_source_field": "PERIHAL",
        "subject_source_field_raw": None,
    }
    mapping = {"PERIHAL": ["perihal", "prihal", "hal"], "TENTANG": ["tentang"], "JUDUL": ["judul"]}

    migrate_record(record, "1.1", mapping)

    assert record["subject_source_field_raw"] is None
    assert record["subject_source_field"] == "UNKNOWN"
