# Definitions (draft: owner and reviewer to confirm)

## Claim status
| Status | Meaning | Source | Use in answers |
| --- | --- | --- | --- |
| valid | No known problem | default | support |
| corrected | Paper has a correction | Retraction Watch | support, state the correction |
| at_risk | Relies on a retracted or superseded claim | propagation | with warning |
| contested | Refuted by a comparable claim | relation edge | with warning |
| concern | Expression of concern | Retraction Watch | with warning |
| superseded | Replaced by later, clearly stronger evidence | relation edge | warning only |
| retracted | Paper retracted; lifted by reinstatement | Retraction Watch | warning only |

## Relations (B relates to A)
| Relation | Meaning |
| --- | --- |
| supports | Same question, consistent result |
| refutes | Same question, comparable setting, incompatible result |
| extends | Builds on A in a new setting or scope |
| supersedes | Later, same question, clearly stronger evidence, replaces A. Newer alone is not enough |

## Retraction reason classes (keyword rules, unverified)
`unreliable` (finding-level reasons such as fabrication or data errors), `administrative` (such as duplicate publication or authorship issues), `unclear`. Stored in the ledger cause text. The status stays `retracted` until the owner decides on I4 in `docs/ideas.md`.

## Known simplifications
- Paper-level notices apply to every claim in the paper. A correction may affect
  only some claims.
- Ledger `recorded_at` for notices equals the notice date (assumes notices were known when published).
- Propagated `at_risk` flags are not withdrawn automatically on reinstatement.

## Annotation notes
Add hard cases and decisions here as labelling goes on.
