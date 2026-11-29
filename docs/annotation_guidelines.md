# DocMeta-ID Annotation Guidelines

Version: 1.1  
Schema version: 1.1

## 1. Objective and unit of annotation

One record represents one selected document page/image. Annotate what is
visibly present on that image. Do not infer missing text from another page,
metadata catalogue, filename, or general knowledge. If a document spans
multiple pages, the collection protocol must identify which page is used; do
not silently combine fields from different pages into one record.

The model's primary target fields are `document_numbers` and
`document_subject`. Other fields describe document identity, provenance,
classification, image properties, or annotation quality.

## 2. Document classification

Assign exactly one `document_family` and one `document_type` from
`docs/document_taxonomy.md`. Use the most specific supported `document_type`.
Do not create ad hoc values or use quota-group names as document types.

## 3. Document numbers (`document_numbers`)

Record every official document number visible on the selected page, in visual
reading order (normally top to bottom). Each distinct number is one string in
the array.

Rules:

- Preserve leading zeros, punctuation, slashes, dots, hyphens, spacing within
  the number, and capitalization as printed.
- Exclude the label such as `NOMOR`, `NO.`, or `NUMBER` from the value.
- Do not normalize or reformat the number into a different style.
- For a joint instrument, record all corresponding official numbers in the
  same record, preserving their visual order.
- If the page contains no readable target number, do not fabricate one. Set
  the document aside for review; the current model-training schema requires at
  least one target number.

### `document_number_details`

When possible, provide one detail object for each item in `document_numbers`:

- `ordinal`: 1-based reading order.
- `source_line`: the complete visible line containing the number, including
  its label (for example, `NOMOR 5 TAHUN 2026`).
- `issuer_label`: the authority label associated with that number, if the
  document explicitly associates them; otherwise `null`.

If supplied, the number of detail objects must match the number of
`document_numbers`, and ordinals must run from 1 to N. The detail line is
supporting provenance and is not itself a model target.

## 4. Document subject (`document_subject`)

Transcribe the subject as printed. Common source labels include `PERIHAL`,
`PRIHAL`, `HAL`, `TENTANG`, and `JUDUL`.

Rules:

- Preserve the original words and capitalization in the subject value.
- Join a visual line wrap within the subject using one space, unless the
  line break represents a meaningful separator.
- Exclude the source-field label itself from `document_subject`.
- Do not paraphrase, summarize, correct spelling, or infer missing words.
- Do not copy a document title from a catalogue when it is absent from the
  selected image.

## 5. Subject source label: raw and canonical values

Store the label in two separate fields:

- `subject_source_field_raw`: the label as it appears on the image, preserving
  spelling and capitalization (for example, `Prihal`, `HAL`, or `Tentang`).
  Use `null` only when no explicit source label is visible or it cannot be
  identified.
- `subject_source_field`: the canonical category used for analysis. Apply the
  normalization table below.

| Raw label / variants | Canonical value |
|---|---|
| `Perihal`, `Prihal`, `Hal` (case-insensitive; optional trailing colon/period) | `PERIHAL` |
| `Tentang` | `TENTANG` |
| `Judul` | `JUDUL` |
| Another explicit label that introduces the subject | `OTHER` |
| No explicit label / cannot be identified | `UNKNOWN` |

The raw value must never be overwritten by the canonical value. Normalization
is metadata standardization, not text correction. For example:

```json
{
  "document_subject": "UNDANGAN RAPAT KOORDINASI",
  "subject_source_field_raw": "Prihal",
  "subject_source_field": "PERIHAL"
}
```

Do not include either source-label field in the model's target sequence unless
a separate experiment explicitly studies source-label prediction.

## 6. Issuing authorities and source reference

- `issuing_authorities`: record the issuing authority/authorities as written
  or unambiguously identified in the document. Preserve their order where it
  corresponds to multiple document numbers.
- `source_id`: optional identifier for the source item/reference in the
  collection log. Do not use it as a template identifier. It may be `null`
  when no stable source identifier exists.
- Do not add `template_group_id` or infer document-template clusters during
  this data-collection phase. Template analysis can be introduced separately
  if it becomes a defined research variable.

## 7. Image metadata

Record `page_number`, image `width`, `height`, and `format` when available.
Width and height may be `null` when they have not been measured. The format
must describe the stored image file, not the original source PDF.

## 8. Annotation quality and verification

Every record must contain:

- `annotator_id`: stable pseudonymous annotator code, not a person's full name.
- `guideline_version`: version applied during annotation.
- `verification_status`:
  - `pending`: not yet independently checked;
  - `human_verified`: checked against the source image and accepted;
  - `adjudicated`: a disagreement was reviewed and resolved.

Do not label a record `human_verified` merely because it was transcribed by a
human. It must have undergone the intended verification check. Keep unresolved
records pending and out of the default training manifest.

## 9. Missing, ambiguous, or unreadable values

Do not guess. Set aside records with missing/unreadable target fields for
review rather than inserting fabricated values or empty strings. Record the
issue in the collection/review log. The current schema intentionally requires
non-empty `document_numbers` and `document_subject` for training-ready records.

## 10. Final review checklist

- [ ] `document_id` is unique and stable.
- [ ] `file_name` points to the correct image under `data/`.
- [ ] Family and type follow the controlled taxonomy.
- [ ] All visible official numbers are transcribed in the correct order.
- [ ] Subject is copied faithfully and excludes its label.
- [ ] Raw and canonical subject-source labels are both recorded.
- [ ] Number details align with the number array when provided.
- [ ] Issuer, image metadata, and source reference are not guessed.
- [ ] Annotation status and guideline version are correct.
