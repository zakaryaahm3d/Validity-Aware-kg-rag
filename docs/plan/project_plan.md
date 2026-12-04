# Validity-Aware KG-RAG for Biomedical Literature: Project Plan

Nov 29, 2026 · @retro

## 1. Overview

The paper builds a biomedical literature assistant that tells the reader whether a paper's claims are still valid, and shows how it decided.

**Problem.** Literature-review agents retrieve well but do not track claim status. Open LLMs said a retracted article had not been retracted in over 80% of cases ([Thelwall](https://arxiv.org/abs/2604.16872)), and none of nine AI tools consistently excluded retracted papers ([JMIR 2026](https://preprints.jmir.org/preprint/88766)).

**Contribution.** A claim-level knowledge graph with typed relations (supports, refutes, extends, supersedes, retracted-by), a status ledger, and graph retrieval that answers with an evidence path, or abstains when evidence is stale.

**Scope.** One biomedical subtopic, roughly 20–50k open-access papers. The other features you listed (search, review, precedence, hypothesis, experiment planning) are thin layers around this core.

## 2. Novelty and research questions

The novelty is treating claim validity, not paper similarity, as the thing a graph-RAG system retrieves and reasons over.

**Why the gap is real**

- Retracted results spread through indirect citations ([PMC case study](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5793988/)).
- A NeurIPS 2026 position paper argues claims, not papers, should be the unit, with supersession as a first-class relation ([position paper](https://neurips.cc/virtual/2026/164095)).
- Claim-to-claim relations exist only as annotated NLP data ([ClaimFlow](https://arxiv.org/html/2603.16073v1)).
- Supersession-aware graph RAG exists for law ([CAR paper](https://arxiv.org/pdf/2604.14488)) and agent memory, not for scientific literature. I found no biomedical system combining all of these. Re-check before submission.

**Research questions**

1. Does claim-level status reduce stale or retracted evidence in answers, compared with paper-level retrieval?
2. Does propagating invalidity along citations find affected claims that retraction flags alone miss?
3. Does abstaining on stale evidence raise answer trustworthiness without large losses in coverage?
4. When does a graph help over vector RAG? Graph RAG often underperforms plain RAG ([GraphRAG-Bench](https://arxiv.org/html/2506.05690v3)), so this must be measured, not assumed.

**Hypotheses**

- H1: status-aware retrieval lowers stale-claim leakage versus all baselines.
- H2: propagation raises recall of affected claims versus direct retraction flags.
- H3: graph retrieval matches vector RAG on ordinary questions and wins on status-dependent ones.

## 3. Existing solutions

Most components exist already; none tracks claim validity end to end. Reuse them as baselines or parts.

| Solution | What it does | Gap for this project |
| --- | --- | --- |
| [PaperQA2](https://github.com/Future-House/paper-qa) | Agentic literature QA with contradiction detection | Paper-level retrieval, no status ledger or retraction handling |
| [OpenScholar](https://arxiv.org/abs/2411.14199) | Open retrieval-augmented LM over 45M papers with cited answers | No claim graph, no validity checks |
| [SciAtlas](https://arxiv.org/pdf/2605.22878) | Relations among source papers improve OpenScholar citation quality | Paper relations, not claim status |
| [KG-CoI](https://arxiv.org/pdf/2411.02382) | KG-grounded hypothesis generation with claim verification | Hypothesis focus, static KG |
| [BioDisco](https://arxiv.org/html/2508.01285v1) | Multi-agent biomedical hypotheses from KG plus literature | No retraction or supersession awareness |
| [Open agentic hybrid RAG](https://arxiv.org/html/2508.05660v1) | Neo4j citation graph plus FAISS vector store | Citation edges only, no claims |
| [LiteratureGraphContext](https://github.com/takapi-s/LiteratureGraphContext) | Papers to a graph of methods, claims, limitations, served over MCP | Extraction layer, no status or time |
| [Graphiti / Zep](https://arxiv.org/html/2501.13956v1) | Temporal KG with validity windows on edges | General agent memory, not scientific claims |
| [Temporal GraphRAG](https://github.com/hanjiale/Temporal-GraphRAG) | Timestamped relations, incremental updates | Time without validity semantics |
| [ClaimFlow](https://github.com/UKPLab/emnlp2026-claim-flow) | Annotated claim relations across NLP papers | NLP only, not biomedical, not a system |
| [LAGMiD](https://arxiv.org/html/2603.12290) | Detects miscitations over citation graphs | Detection only, not wired into answering |
| [Pub-Guard-LLM](https://arxiv.org/html/2502.15429v5) | Detects retracted biomedical articles, 11K-article benchmark | Classifier, not a RAG layer |
| [Science Data Lake](https://arxiv.org/html/2603.03126v1) | Unifies Semantic Scholar, OpenAlex, Retraction Watch and others | Data infrastructure only |
| [GraphRAG-Benchmark](https://github.com/GraphRAG-Bench/GraphRAG-Benchmark) | Benchmark for GraphRAG methods | No status-dependent questions |
| [ResearchAgent](https://github.com/JinheonBaek/ResearchAgent) and [SciMON](https://arxiv.org/pdf/2305.14259) | Literature-grounded idea generation with novelty checks | Novelty versus prior work, not validity of prior work |
| [NVIDIA clarifier agent](https://docs.nvidia.com/aiq-blueprint/2.2.1/architecture/agents/clarifier.html) and [IntentRL](https://arxiv.org/html/2602.03468v1) | Ask a few questions before deep research | Not tied to hypothesis testability |

## 4. What to add

Build four new pieces yourself, then reuse existing tools for everything else.

**Core novelty (the paper)**

1. **Biomedical claim graph with status.** Claim nodes linked to source sentences, typed edges (supports, refutes, extends, supersedes, retracted-by), and a status per claim: valid, contested, superseded, retracted. Ledger rows carry valid-from and recorded-at times, as in Graphiti.
2. **Invalidity propagation.** When a paper is retracted or superseded, flag dependent claims through citations and typed edges, weighted by citation context. PageTrust is one proposed algorithm for propagating this uncertainty ([paper](https://ceur-ws.org/Vol-4291/paper14.pdf)).
3. **Status-aware answering with abstention.** Retrieve by vector search, expand by graph traversal, filter by status, then answer with an evidence path. Warn or abstain when the supporting evidence is stale.
4. **A new benchmark.** Questions whose correct answer changes because a source was retracted or superseded, with labels from Retraction Watch and Crossref. A retraction-aware score has been proposed ([Dead Science Walking](https://arxiv.org/pdf/2606.04220)); extend it.

**Supporting layers (thin)**

- **Citation analysis:** show citation count and age as node signals, not as the ranking. LLMs already skew toward highly cited papers ([Algaba et al.](https://arxiv.org/pdf/2405.15739v3)).
- **Transparent reasoning:** render the evidence path and source sentences for every conclusion.
- **Zero to hypothesis:** a clarifier capped at 3 questions, then a hypothesis built from graph contradictions and gaps. Treat it as an ablation, not a headline claim.
- **Experiment planning:** an LLM step that turns a hypothesis into a testable plan. A demo only.

## 5. System architecture

&#91;embedded content: architecture · 8 stages, KG-RAG core highlighted\]

Index time builds the claim graph and propagates invalidity; at query time the clarifier scopes the question and retrieval returns evidence with its status.

## 6. Requirements

All data sources are open. The main costs are LLM extraction and hand-labelling. Tool choices below are suggestions, not fixed.

| Area | Requirement | Notes |
| --- | --- | --- |
| Papers | PubMed and PMC open-access full text for one subtopic, 20–50k papers | Open-access only avoids licence problems |
| Retraction labels | [Retraction Watch](https://arxiv.org/html/2603.03126v1) (about 69k retracted or corrected items) via Crossref | Treat as ground truth |
| Citation graph | Semantic Scholar (200M+ papers, 2.4B+ citation edges) and OpenAlex | OpenAlex's retraction flag misclassified papers once ([paper](https://arxiv.org/pdf/2403.13339)); cross-check against Crossref |
| Entity extraction | PubTator and SciSpacy | Standard biomedical entity tools |
| Claim extraction | An open 7–8B instruction model, or an API model | Test cost on 500 papers before scaling |
| Graph store | Neo4j or NetworkX, plus a FAISS vector index | Start with NetworkX if setup time is tight |
| Reuse | paper-qa, Graphiti, LightRAG, HippoRAG | Baselines and retrieval code |
| Compute | One 16–24 GB GPU or a hosted notebook, plus a model budget | Needed for local models and embeddings |
| Annotation | About 300 claim pairs labelled by you plus one biomedical reviewer | Gives the supersession test set |
| Skills | Python, graph databases, RAG, basic evaluation statistics | Plus enough biology to judge claims |

## 7. Topics and subtopics to study

Read in this order. Topics 1–5 are the core; 6–11 support it.

1. **KG-RAG foundations**
   - Microsoft GraphRAG, LightRAG, HippoRAG: how each builds and queries a graph
   - Hybrid retrieval: vector search first, graph expansion second
   - When graphs help and when they do not (GraphRAG-Bench)
2. **Scientific literature agents**
   - PaperQA2 and OpenScholar architectures
   - Benchmarks: LitQA2, ScholarQABench
   - Citation attribution and citation faithfulness
3. **Claims and claim relations**
   - Claim extraction from abstracts and results sections
   - Claim-to-claim relations: supports, refutes, extends, supersedes (ClaimFlow)
   - Scientific claim verification (SciFact) and citation context analysis
4. **Research integrity and invalidation**
   - Retractions, corrections, expressions of concern
   - How retractions spread through citation networks
   - Miscitation detection and retraction detection (LAGMiD, Pub-Guard-LLM)
5. **Temporal and supersession-aware graphs**
   - Bitemporal edges: when a fact held versus when it was recorded (Graphiti)
   - Incremental graph updates (Temporal GraphRAG, T-GRAG)
   - Supersession as a hard validity rule versus recency as a soft ranking
6. **Biomedical NLP and evidence**
   - Entity linking with PubTator, MeSH and UMLS
   - Study design and evidence level: randomized trial, cohort, replication
7. **Bibliometrics**
   - Citation-count and popularity bias in LLM retrieval
   - Field-normalised citation impact and the disruption index
8. **Hypothesis generation**
   - KG-CoI, BioDisco, SciMON, ResearchAgent
   - Link prediction over literature graphs; which graph facts matter
   - Novelty and feasibility evaluation, and the weakness of LLM judges
9. **Clarifying questions**
   - Ambiguity detection and question selection
   - Turn caps and intent elicitation (IntentRL, clarifier agents)
10. **Explainability and provenance**
    - Evidence paths, source spans, attribution (KG-SMILE, GraphRAGProv)
    - Hallucination and faithfulness detection
11. **Evaluation methods**
    - Benchmark construction and leakage control
    - Inter-annotator agreement, significance tests, ablation design
    - Reproducibility and biomedical misinformation ethics

## 8. Evaluation

The paper wins or loses on a status-dependent benchmark, so build it carefully and report where the graph does not help.

**Baselines:** PaperQA2, OpenScholar, plain vector RAG, LightRAG, HippoRAG2, Microsoft GraphRAG, and a Graphiti-style temporal graph without validity rules.

**Benchmarks:** ScholarQABench and LitQA2 for general quality; GraphRAG-Bench to show no regression; your new status benchmark with injected retractions and supersessions.

| Metric | Measures | Source |
| --- | --- | --- |
| Stale-claim leakage | Share of answers that rely on retracted or superseded claims | New |
| Retraction-aware score | Penalty for retracted work used as support without a warning | [Dead Science Walking](https://arxiv.org/pdf/2606.04220), extended |
| Propagation recall | Affected claims found beyond direct retraction flags | New |
| Citation faithfulness | Whether cited sources support the statement | [OpenScholar](https://arxiv.org/abs/2411.14199) protocol |
| Abstention quality | Precision and coverage when the system declines to answer | New |
| Answer correctness | Accuracy on ordinary questions | ScholarQABench, LitQA2 |

```latex
R_a = 1 - \frac{|\text{uncontextualised retracted citations}|}{\max(1,\ |\text{claim-supporting citations}|)}
```

**Ablations:** remove status edges; remove propagation; remove temporal edges; rank by citation count versus status-aware ranking; with and without abstention.

**Human check:** a blinded biomedical reviewer scores a sample of answers. LLM judges alone correlate poorly with experts ([survey](https://arxiv.org/pdf/2608.05179)). Report inter-annotator agreement and significance tests.

## 9. 12-week timeline

&#91;embedded content: 12-week plan · 6 phases, scope freeze at end of week 8\]

Weeks 1–2: pick the subtopic, download papers and retraction labels, reproduce one baseline. Weeks 3–4: claim extraction, graph and status ledger, with 100 claims hand-checked. Weeks 5–6: propagation, answering and abstention. Weeks 7–8: benchmark, baselines and ablations. Weeks 9–10: clarifier, hypothesis and planning demos, plus the human evaluation. Weeks 11–12: write-up and a final novelty search.

## 10. Risks and mitigations

The two biggest risks are noisy supersession labels and being scooped.

| Risk | Mitigation |
| --- | --- |
| Supersession labels are subjective | Define it narrowly, hand-label a test set, report agreement |
| Someone publishes a similar system | Re-run the novelty search monthly; post a preprint once results are stable |
| Claim extraction errors corrupt the graph | Hand-check 100 claims early; report extraction precision |
| OpenAlex retraction flags are wrong in places | Use Crossref and Retraction Watch as ground truth |
| The graph does not beat vector RAG on ordinary questions | Claim the win only on status-dependent questions and say so |
| Injected retractions look artificial | Add real retractions with real dates, and report both sets |
| LLM extraction costs too much | Pilot on 500 papers; use an open model; shrink the corpus |
| Scope creep from the supporting layers | Freeze them as demos after week 8 |

## 11. Sources

Found by web search on 29 Nov 2026. I read search excerpts, not full papers, so verify each before citing it in the paper.

- [PaperQA2](https://arxiv.org/abs/2409.13740) and [paper-qa code](https://github.com/Future-House/paper-qa)
- [OpenScholar](https://arxiv.org/abs/2411.14199) and [SciAtlas](https://arxiv.org/pdf/2605.22878)
- [KG-CoI](https://arxiv.org/pdf/2411.02382), [BioDisco](https://arxiv.org/html/2508.01285v1), [Compressive KG hypothesis](https://arxiv.org/abs/2605.27176)
- [Open agentic hybrid RAG](https://arxiv.org/html/2508.05660v1), [LiteratureGraphContext](https://github.com/takapi-s/LiteratureGraphContext), [IBM gap-aware reviews](https://research.ibm.com/publications/agentic-workflows-for-gap-aware-literature-reviews)
- [GraphRAG-Bench](https://arxiv.org/html/2506.05690v3) and [benchmark code](https://github.com/GraphRAG-Bench/GraphRAG-Benchmark)
- [Zep / Graphiti](https://arxiv.org/html/2501.13956v1), [Temporal GraphRAG](https://arxiv.org/html/2510.13590v1), [T-GRAG](https://arxiv.org/pdf/2508.01680)
- [Thelwall: LLMs and retractions](https://arxiv.org/abs/2604.16872), [JMIR 2026 AI tools and retractions](https://preprints.jmir.org/preprint/88766), [Dead Science Walking](https://arxiv.org/pdf/2606.04220)
- [Retracted-result propagation case study](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5793988/), [PageTrust for scholarly KGs](https://ceur-ws.org/Vol-4291/paper14.pdf)
- [ClaimFlow](https://arxiv.org/html/2603.16073v1), [claims-as-units position paper](https://neurips.cc/virtual/2026/164095), [Controlling Authority Retrieval](https://arxiv.org/pdf/2604.14488)
- [LAGMiD](https://arxiv.org/html/2603.12290), [Pub-Guard-LLM](https://arxiv.org/html/2502.15429v5)
- [Science Data Lake](https://arxiv.org/html/2603.03126v1), [OpenAlex retraction issue](https://arxiv.org/pdf/2403.13339), [Semantic Scholar platform](https://arxiv.org/pdf/2301.10140v1)
- [Citation-count bias in LLMs](https://arxiv.org/pdf/2405.15739v3), [LLM reference selection bias](https://arxiv.org/abs/2501.00367v1)
- [SciMON](https://arxiv.org/pdf/2305.14259), [ResearchAgent](https://www.arxiv.org/pdf/2404.07738), [AI-scientist verification survey](https://arxiv.org/pdf/2608.05179)
- [NVIDIA clarifier agent](https://docs.nvidia.com/aiq-blueprint/2.2.1/architecture/agents/clarifier.html), [IntentRL](https://arxiv.org/html/2602.03468v1)
- [KG-SMILE](https://arxiv.org/html/2509.03626v1), [GraphRAGProv](https://arxiv.org/pdf/2610.37237)
