# DocMeta-ID Document Taxonomy

Version: 1.0  
Applies to schema: 1.1

## 1. Purpose

This document defines the controlled values for `document_family` and
`document_type`. The taxonomy is used for dataset organization, quota tracking,
stratified analysis, and reporting. It is **not** a target that the model must
necessarily generate.

Classify a record by the document's formal instrument or administrative
function, not merely by its visual layout, issuer, or subject matter.

## 2. `document_family`

| Canonical value | Meaning | Included document types |
|---|---|---|
| `correspondence` | Official administrative correspondence | Invitation, notice, circular, application/request, assignment/order, forwarding/certificate/recommendation letters |
| `regulation` | A generally applicable regulatory instrument | Law, government regulation, presidential regulation, ministerial/agency regulation, regional regulation, regional-head regulation |
| `decision` | An official decision instrument, commonly called SK or SKB | Individual/ordinary decisions and joint decisions |

## 3. `document_type` values

### 3.1 Correspondence (`correspondence`)

| Canonical value | Indonesian label | Classification note |
|---|---|---|
| `surat_undangan` | Surat undangan | Invites a recipient to attend an event, meeting, or activity. |
| `surat_pemberitahuan` | Surat pemberitahuan | Communicates information or a notice to a recipient/group. |
| `surat_edaran` | Surat edaran | Circular communication distributed to multiple recipients or units. |
| `surat_edaran_bersama` | Surat edaran bersama | A circular formally issued jointly by two or more authorities. |
| `surat_permohonan` | Surat permohonan | Requests approval, assistance, permission, or consideration. |
| `surat_permintaan` | Surat permintaan | Requests information, action, materials, or fulfilment of a need. Use this only when the document's function is a request rather than an application for approval. |
| `surat_tugas` | Surat tugas | Assigns a person/team to perform a duty or activity. |
| `surat_perintah` | Surat perintah | Issues an instruction or command to perform an action. |
| `surat_pengantar` | Surat pengantar | Accompanies or formally forwards another document/person/item. |
| `surat_keterangan` | Surat keterangan | Certifies or states a fact/status. |
| `surat_rekomendasi` | Surat rekomendasi | Provides a formal recommendation or endorsement. |

The pilot quota groups `surat_pemberitahuan`, `surat_edaran`, and
`surat_edaran_bersama` together. They remain distinct `document_type` values.
The same principle applies to the other quota groups: grouping for sampling
must not erase the document's more specific type.

### 3.2 Regulations (`regulation`)

| Canonical value | Indonesian label | Classification note |
|---|---|---|
| `undang_undang` | Undang-Undang (UU) | Law enacted through the applicable legislative process. |
| `peraturan_pemerintah` | Peraturan Pemerintah (PP) | Government regulation. |
| `peraturan_presiden` | Peraturan Presiden (Perpres) | Presidential regulation. |
| `peraturan_menteri` | Peraturan Menteri | Regulation formally issued by a minister. |
| `peraturan_lembaga` | Peraturan Lembaga | Regulation formally issued by an agency/institution under its authority. |
| `peraturan_daerah` | Peraturan Daerah (Perda) | Regional regulation enacted by the relevant regional legislative/executive authorities. |
| `peraturan_kepala_daerah` | Peraturan Kepala Daerah (Perkada) | Regulation issued by a governor, regent, or mayor (for example Pergub, Perbup, or Perwali). |

The pilot groups ministerial and agency regulations together, and groups
Perda and Perkada together. Their canonical types remain separate.

### 3.3 Decisions (`decision`)

| Canonical value | Indonesian label | Classification note |
|---|---|---|
| `keputusan` | Keputusan / SK | A decision instrument issued by one authority. Includes documents commonly referred to as SK, even when the formal heading says `KEPUTUSAN`, not `SURAT KEPUTUSAN`. |
| `keputusan_bersama` | Keputusan Bersama / SKB | A decision instrument formally issued jointly by two or more authorities. |

Use the formal instrument name in the document. Do not classify a document as
`keputusan_bersama` merely because multiple officials sign it; the document
must be a joint decision instrument. Similarly, a jointly issued circular is
`surat_edaran_bersama`, not `keputusan_bersama`.

## 4. Classification decision rules

1. **Identify the formal instrument first.** Look at the heading, legal form,
   number block, and operative wording. The subject alone is insufficient.
2. **Family follows instrument type.** A ministerial `Peraturan` is
   `regulation`; a ministerial `Keputusan` is `decision`.
3. **Do not infer joint issuance from signatures alone.** Use the formal title
   and number structure. Record all issuing authorities and all document
   numbers when the instrument is genuinely joint.
4. **Keep type specificity.** Quota groups may aggregate several types, but
   annotations must retain the most specific supported canonical type.
5. **Do not force uncertain documents into a convenient class.** Set the item
   aside for review and resolve the classification before marking it
   `human_verified`. The controlled taxonomy should be extended through a
   documented schema/configuration update when a genuinely new type appears.

## 5. Out of scope and unresolved cases

A document that does not fit the current taxonomy must not be assigned an
arbitrary type. Record the candidate and rationale in the collection/review
notes, then decide whether it is outside the dataset scope or requires a new
controlled value. Avoid adding a generic `other` type to the training corpus
without a defined inclusion policy.

## 6. Pilot quota interpretation

The pilot has four correspondence quota groups with 25 documents each (the
assignment/order group is explicitly set to zero for this pilot), five
regulation groups with 10 documents each, and two decision groups with 30 and
20 documents respectively. The resulting planned total is 200 documents.
