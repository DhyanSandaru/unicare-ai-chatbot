# UniCare AI — Codex Working Instructions

> This file is the persistent implementation handover for Codex in VS Code. Read it at the beginning of every work session. The coursework PDF `CW-01 (1).pdf` is the authoritative rubric. **Inspect the actual current repository before editing:** the repo may be ahead of this handover.

## Mission and constraints

Complete a **modest, functioning ontology-enhanced RAG counselling-support chatbot for university students**, suitable for NLP coursework. Prioritize correct retrieval, demonstrable ontology influence, safe handling, reproducible tests, and genuine report evidence. This is **not** a production clinical service or a frontier chatbot. Do not add agents, fine-tuning, cloud LLM APIs, elaborate UI, or unnecessary frameworks.

**Deadline:** 1 January 2027. Final submission is **one PDF, at most 25 total pages** including title, screenshots and references, with working hyperlinks to code, ontology, permitted source material, test results, README, and optional demo. Do not fabricate screenshots, scores, executed tests, citations, or institution details. Student must capture actual screenshots and submit their own work.

## Actual architecture to preserve

- `app.py`: Streamlit interface, institution dropdown, ontology toggle, evidence/diagnostics.
- `src/rag_pipeline.py`: crisis routing, retrieval/context selection, local LLM call.
- `src/ontology_engine.py` and `ontology/student_support.ttl`: RDFLib concerns, relations and linked resources; currently keyword/one-hop matching.
- `src/retrieval.py`, `src/ingestion.py`, `knowledge_base/sources.json`: Sentence Transformers embeddings + FAISS semantic retrieval; institution filtering; optional `+0.15` ontology-linked score adjustment.
- `src/llm_client.py`: Ollama generation with source context.
- `src/safety.py`: conservative deterministic crisis route.
- `tests/test_core.py`, `tests/test_queries.json`, `tests/evaluate.py`: unit checks + 12 sample coursework scenarios.

**Local environment**: Windows + VS Code; user uses **uv, not pip**. `qwen2.5:3b` has run 12 scenarios; do **not** claim `gemma3:12b` works: it failed CUDA initialization. Check `ollama list`, use `qwen2.5:3b` as working baseline or a verified user-configured alternative. Preferred commands:

```powershell
uv pip install -r requirements.txt
uv run --with pytest pytest -q
uv run python -m tests.evaluate
uv run streamlit run app.py
```

Adapt uv commands to the actual environment/`pyproject.toml` if present; never overwrite working uv configuration. Prefer `uv run --no-sync` if it prevents uv from inadvertently replacing project environment dependencies; verify executable/import environment before blaming code.

## Findings from actual Codex review (not yet fixed)

- UI works, saved FAISS index contained **12 vectors** matching the corpus, and all 12 scenario prompts were executed with `qwen2.5:3b`. Eight unit tests passed. No repository edits were made in that review.
- T07 ontology moved WHO stress resource **5th -> 4th**; same five docs in both modes. T08 boosted Sabaragamuwa resource +0.15 but it stayed **rank 1**. We need stronger, demonstrable ontology effects without fabricating them.
- T09 missing counselling fee **abstained**; T10 fictional crisis **used deterministic route**.
- T05 homesickness leaned on exam/workload sources because dedicated adjustment information is institution-scoped to ECU Sri Lanka.
- T11 vague distress did not ask clarification and misattributed a statement to academic advising.
- T12 query contained "overwhelming" but matching list only handled "overwhelmed", missing `Stress`.
- Only **2/12** LLM responses followed required `[document_id]` citation format. Current source panel merely lists retrieved passages, not proven support for claims.
- Institution dropdown is hardcoded and **KDU is absent**. User's university: **General Sir John Kotelawala Defence University (KDU)**. An institution name in user text does not override current selected institution.

## Prioritized execution plan

Complete the smallest reasonable patch in this order. After each phase, run focused tests, then the whole suite. Make changes directly unless blocked by lack of authoritative facts; don't rewrite unrelated modules.

### P0 — Ensure honest reproducible environment

1. Inspect repository, git status, existing data structures and current tests. Preserve user modifications. Record baseline command outputs without fabricating successes.
2. Ensure README setup and commands use **uv** and document `qwen2.5:3b` as **verified**, `gemma3:12b` as **CUDA-failing in the observed environment**, with environment-variable configuration as appropriate.
3. If model/index is unavailable, explain precisely what cannot be exercised; still run independent tests. No need to solve local GPU configuration to deliver assignment.

### P1 — Add KDU correctly and improve adjustment coverage

1. Verify official KDU sources and their actual applicability **before putting claims in source cards**. Start with official `https://kdu.ac.lk/facilities-for-students/` and `https://units.kdu.ac.lk/sustainable-development-goals/contributions-view/2024/good-health-and-well-being` for published counselling/wellbeing service descriptions. Do **not** invent phone numbers, current booking routes, fees, hours, eligibility, campus scope or immediate availability. Cite dates and applicable campuses/programmes if supported.
2. Add **one carefully scoped KDU counselling/support card** in `knowledge_base/sources.json`, plus corresponding ontology `SupportResource`/`ReferralService` instance, link to `CounsellingAccess` and document ID. Follow existing JSON/TTL patterns. Verify matching `institution` and `appliesToInstitution` tags; normalize where needed.
3. Prefer **deriving institution selector values from verified, institution-tagged source cards** (plus a neutral 'not specified' option) over another hardcoded list. Keep stable, human-readable labels. Confirm that a user typing "KDU" with an inconsistent dropdown does not silently receive other universities' details. If practical, detect mismatch and clarify rather than assume.
4. Add a **general homesickness/adjustment guidance** source from `https://www.st-andrews.ac.uk/guides/lonely-homesick-students/` after verifying contents and permitted paraphrasing; don't tag it as a KDU service. Add an ontology relation if appropriate.
5. Rebuild index after altering corpus. Add tests: KDU retrieval when KDU selected; KDU-only resource absent for other/unspecified institutions; homesickness has a relevant general result.

### P2 — Fix unsupported answers and citation fidelity

1. Inspect actual prompt, output parser, source-panel labels and detail checks. Do not treat 'nearest vector' as automatically relevant. Tune any similarity floor against **actual query scores**, including in-domain and out-of-domain examples, not arbitrary unvalidated thresholds. Keep failure/abstention paths.
2. Fix **exact-field** answers: for requested price/fee, require a supported fee for the selected institution; unrelated `phone:`/`email:` metadata is not evidence of a fee. Apply the same principle to hours, appointment URLs, eligibility and phone numbers.
3. Supply stable document IDs, source scope and spans in the prompt. Validate generated `[document_id]` references against supplied evidence IDs; **do not just append every retrieved document as if it supported the answer**. If citations are missing/malformed, use bounded correction/retry or a deterministic clearly labeled 'retrieved evidence' list, but never falsely assert individual claim-level support. Treat explicit unsupported institution details as failures; make model abstain rather than invent them.
4. Label existing full source panel **'Retrieved evidence'**, not 'Sources supporting every claim.' Add optional developer diagnostics showing per-document scores and ontology boost. Keep UI simple.
5. For ambiguous ordinary distress (e.g. T11), ask a short clarifying question rather than attaching unrelated academic advice. Support benign out-of-domain questions with a brief boundary-conscious answer and **no unrelated forced citations**; maintain crisis safety response for explicit high-risk signals. Avoid making the model unnecessarily robotic.
6. Add targeted regression tests for fee abstention, citation IDs, unclear distress, irrelevant passages, and harmless out-of-domain input. Do not claim local model will always obey a format.

### P3 — Demonstrate real ontology contributions (major rubric item)

1. Improve trivial morphology matching such as `overwhelming` vs `overwhelmed` without introducing a new heavy model; use carefully justified normalization/synonyms or explicit patterns.
2. Keep ordinary RAG and ontology-enhanced RAG modes both operational. Ensure ontology changes query expansion, selection, routing, reranking or resource eligibility **transparently** and without overriding semantic relevance or university scope.
3. Keep T07/T08 but add/adjust **at least two cases with observable influence** (different ranks, selected guidance documents, referral decisions or expanded categories). Evaluate on identical prompts, model settings and source corpus in baseline/on modes. A +0.15 boost with no observable response or selection difference may be weak evidence: report actual changes, even small ones, honestly.
4. Add tests that ontology classes, edges and document IDs exist, and relationships lead to the expected selection. Print/readable debug paths, e.g. `query -> Concern -> recommendsResource -> doc_id`.

### P4 — Reproducible evaluation and coursework deliverables

1. Extend `tests/evaluate.py` to run **all 12 scenarios** with ontology OFF and ON where relevant, and record timestamp, configured Ollama model, query, selected institution, retrieved document IDs, similarity/rerank scores, detected concepts, reasons/paths, response text, output references, route, elapsed time, and any errors. Export `data/evaluation_raw.json` and a concise CSV/Markdown summary. Avoid running crisis query via LLM if deterministic safety route handles it.
2. Define **human review criteria** (grounded correctness, retrieval relevance/Precision@k where document gold labels exist, proper abstention, accurate attribution, referral safety and ontology effect). Keep human scores **unrated** until actually evaluated; do not generate fake positive labels. Failure examples are valuable report material.
3. Create or update `README.md` with uv install, model selection, ingestion/index rebuild, Streamlit run, tests/evaluation and known limitations. Keep source material credited and scoped.
4. Provide a factual evidence checklist: **E1** UI+response, **E2** local Ollama model, **E3** ingestion/index, **E4** passages+scores, **E5** RDF graph/TTL/classes/relations, **E6** ontology OFF/ON effect, **E7** end-to-end flow, **E8** inadequate-evidence + fictional crisis handling. Student must capture genuine screenshots from running environment; do not generate fake screenshots.
5. Prepare technical notes for a PDF report **<=25 pages**: problem/objectives, architecture, source provenance, ingestion+retrieval, Ollama, ontology, working integration, evaluation, privacy/safety, limitations, conclusion, references and links. Keep report claims strictly aligned with measured outputs. Link code, TTL, README and tested artifacts from an accessible repo; only one PDF gets submitted.

## Acceptance checklist

- [ ] `uv run --with pytest pytest -q` passes after patches (record real counts).
- [ ] Streamlit works with verified local Ollama model `qwen2.5:3b` and no assumed CUDA success.
- [ ] KDU is selectable and a verified, accurately scoped KDU source can be retrieved; never leaks to other universities.
- [ ] Homesickness returns useful general evidence for any institution.
- [ ] Exact unverified university details (especially fees) abstain.
- [ ] No false claim that every retrieved URL supports every generated claim; citation handling is audited.
- [ ] Two ontology tests have actual recorded comparisons, not just code/diagrams.
- [ ] >=10 actual queries evaluated, including missing-evidence and fictional safety/referral case.
- [ ] `uv` setup and reproducibility instructions work or limitations are stated.
- [ ] Evidence/report plan includes all E1–E8 and respects <=25 pages, one PDF submission.

## Codex operating routine

1. Start by checking `git status`, inspecting relevant modules and reading this `AGENTS.md` and `README.md`; do not assume descriptions above are still true.
2. State which numbered phase you're tackling; make the smallest changes required. Do **not** stop after only describing changes unless missing verification creates a material blocker.
3. Run targeted unit tests and full checks with uv. For actual LLM evaluation, use the locally verified model and clearly distinguish automated assertions from subjective human judgment.
4. After each phase, append a short **Progress / changes / tests run / failures / next phase** update to `docs/IMPLEMENTATION_LOG.md` (create if needed). This log should be factual and serve as a handoff if the conversation resets.
5. Preserve prior test output or evaluation evidence when possible; do not silently overwrite useful results. Keep local-generated index/log outputs out of git if bulky or sensitive.
6. If time is limited, prioritize **functional integration + measured ontology difference + 10 real queries + evidence** over UI polish. Avoid asking for routine approvals; ask only for information essential to making a factual claim (e.g. currently valid KDU booking details).

## Safety and privacy

This bot offers preliminary informational guidance, **not diagnosis, therapy or emergency crisis intervention**. Crisis safety must remain robust enough to encourage immediate human help. Only use fictional test cases; do not store identifiable counselling records. Never expose credentials or student personal data in tests/screenshots. No automatic claims of institution endorsement, official policies or guaranteed counselling availability.
