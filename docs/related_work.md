# Related work and novelty check (searched 2026-12-26)

Searches: "retraction-aware retrieval-augmented generation knowledge graph retracted papers biomedical claim validity" and "retracted articles cited in LLM answers RAG stale evidence temporal knowledge graph invalidation citation propagation". Two searches only; the early-January, early-February and weeks 11 to 12 checks from the plan are still due.

| Work | What it does | Difference from this project |
|---|---|---|
| Keep Your Receipts / PolyGraph, arXiv 2610.17719 | Agent-built knowledge graph cleanup. Every artifact carries a support label; deleting a retracted source is set arithmetic over labels. 300 oncology abstracts, 61 real retractions; contaminated retrieval drops from 28.0% to 0.4%. | Closest. Studies deletion inside the graph's own derivations. Does not study as-of (time-travel) validity, citation-network propagation, superseded or contested statuses, or reason-aware handling (by its own account). Small corpus. Our contribution must be positioned against it: scale (18k papers), as-of semantics, citations, reasons. |
| Stale-Document Poisoning, arXiv 2609.31342 | Outdated retrieved evidence overrides correct model answers; models obey explicit validity boundaries. | Source of I2 and I3. General domains, not retractions. |
| HoH benchmark (ACL 2025, arXiv 2503.04800) and T-GRAG, Chronofy | Outdated information in RAG; temporal GraphRAG; decay-based validity. | Temporal drift of facts, not retraction, and no claim ledger. |
| IntuitionLabs "Retraction-Aware Biomedical RAG: An Event Crosswalk" (2026-10-27) | Practitioner guide: Crossref and PubMed event fields, status service, quarantine. | Engineering reference, no evaluation. Useful for the identifier and event handling. Verify before citing. |
| Pub-Guard-LLM (arXiv 2502.15429) | Detects retracted articles from content. | Detection of unretracted problem papers; we assume the notice and handle consequences. |
| Aaron Tay blog posts on academic RAG tools and retractions | Informal tests: some tools miss quiet retractions. | Anecdotal support for the motivation. |

Action: the plan's novelty claim should now read "real retractions at scale, as-of time-travel evaluation, citation propagation and reason-aware status", not "retraction-aware KG-RAG" alone.
