from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = yaml.safe_load((ROOT / "configs" / "dataset.yaml").read_text(encoding="utf-8"))["dataset"]
SCHEMA = json.loads((ROOT / "schemas" / "document_record.schema.json").read_text(encoding="utf-8"))


def test_taxonomy_matches_schema_document_type_enum() -> None:
    configured_types = {
        document_type
        for family in CONFIG["document_families"].values()
        for document_type in family["document_types"]
    }
    schema_types = set(SCHEMA["properties"]["document_type"]["enum"])
    assert configured_types == schema_types


def test_family_names_match_schema_enum() -> None:
    configured_families = set(CONFIG["document_families"])
    schema_families = set(SCHEMA["properties"]["document_family"]["enum"])
    assert configured_families == schema_families


def test_pilot_and_final_quotas_match_planned_totals() -> None:
    pilot = CONFIG["quota_profiles"]["pilot"]
    final = CONFIG["quota_profiles"]["final"]
    assert sum(item["target"] for item in pilot["targets"]) == 200
    assert pilot["expected_total"] == 200
    assert sum(item["target"] for item in final["targets"]) == 500
    assert final["expected_total"] == 500


def test_pilot_assignment_order_group_is_explicitly_excluded() -> None:
    group = next(
        item for item in CONFIG["quota_profiles"]["pilot"]["targets"]
        if item["id"] == "correspondence_assignment_order"
    )
    assert group["target"] == 0
