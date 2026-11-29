# DocMeta-ID Dataset Collection Protocol

Version: 1.0

## 1. Scope and planned size

DocMeta-ID is a research dataset for image-based extraction of official
Indonesian document numbers and document subjects. The current plan is a
200-document pilot followed, subject to the research/proposal decision, by a
500-document final collection.

| Family | Pilot | Additional collection | Final target |
|---|---:|---:|---:|
| `correspondence` | 100 | 180 | 280 |
| `regulation` | 50 | 75 | 125 |
| `decision` | 50 | 45 | 95 |
| **Total** | **200** | **300** | **500** |

The machine-readable quota breakdown is maintained in `configs/dataset.yaml`.
That file is the source of truth for quota reports.

## 2. Collection eligibility

Prefer official, publicly accessible institutional sources. Before storing or
redistributing a document image, assess the source's terms, access conditions,
privacy implications, and the applicable research/ethics requirements.
Public accessibility alone does not automatically grant permission to
redistribute a copy.

Keep a collection log containing at least the source URL or repository
reference, institution/issuer, access or collection date, document identity,
relevant permission/terms notes, and any redaction decision. Do not put private
personal contact details or credentials in the public dataset.

## 3. Unit and image policy

The unit is one selected document page/image. Prefer the first page when it
contains the target number and subject. If a later page is needed, record its
actual page number and apply the same rule consistently. Do not combine
information from separate pages into a single image record.

Store image files under `data/images/`. Use the stable identifier in the
filename, for example `DOC-0001.jpeg`. The `file_name` annotation value is
relative to `data/`, for example `images/DOC-0001.jpeg`.

Preserve the source page's content and aspect ratio. Do not crop away target
fields. Any enhancement, conversion, deskewing, or redaction must be recorded
and must not alter the ground-truth text. Keep a clean source copy where
redistribution permissions allow it.

## 4. IDs and provenance

Assign each distinct document record one stable, never-reused ID in the form
`DOC-0001`, `DOC-0002`, and so on. A correction to an annotation does not
create a new ID. A genuinely different document does.

`source_id` is optional and refers to a stable source/collection-log entry.
Do not use template IDs or template clusters in this phase. Do not recycle IDs
when a document is removed; record the exclusion in the private collection log.

## 5. Annotation and verification

Follow `docs/annotation_guidelines.md` and
`docs/document_taxonomy.md`. Transcribe the two target fields from the image,
then verify the annotation against that image. Use `pending` until checked;
use `human_verified` after a successful check; use `adjudicated` when a
previous disagreement has been resolved.

The default `metadata.jsonl` build includes only `human_verified` and
`adjudicated` records. Pending records remain in annotation JSON files for
work-in-progress tracking but are excluded from the training manifest unless
an explicit override is requested.

## 6. Duplicate and leakage control

Do not include the same document under multiple IDs or families. Before
finalizing a new item, check its number/title/source against existing records.
When near-duplicate versions, amendments, or reissued documents exist, decide
whether they are genuinely distinct examples and record the rationale.

For train/validation/test splitting, documents derived from the same source
document or duplicate scan must not be split across different partitions.
If a reliable source grouping variable is available, use it for grouped
splitting. Do not use an unvalidated visual-template group as a required
annotation field at this stage.

## 7. Quota management

Quota counts are progress targets, not permission to misclassify a document.
Keep specific `document_type` values even where multiple types share one quota
group. A quota group is defined in `configs/dataset.yaml` and may aggregate
multiple canonical types.

The assignment/order letter group currently has a pilot target of zero; the
type values remain part of the taxonomy and may be included in the final
collection if the plan is revised.

## 8. Release readiness

Before creating a research release:

1. Validate all annotation JSON files against the schema.
2. Verify all referenced images exist and are inside the dataset image root.
3. Check unique IDs and number-detail alignment.
4. Review unresolved/pending annotations.
5. Reconcile the actual family/type counts with the declared quota profile.
6. Review source-document permissions, personal data, and dataset-card terms.
7. Record the exact code commit and dataset revision used for experiments.
