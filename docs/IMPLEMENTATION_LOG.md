# Implementation log

## 2026-12-31 — KDU-only conversion and official document ingestion

- **Environment.** The prior inspection passed eight tests and ran 12 fictional scenarios with Qwen. Gemma returned a CUDA initialization error. This update uses Qwen as the default, preserves the Ollama host and model overrides, and adds pypdf through uv.
- **Sources and application.** Removed the institution selector, legacy campus service entries and foreign institutional ontology nodes. Replaced them with scoped KDU facilities, the Computing counsellor directory, Examination Division, Career Guidance Unit, degree rules, Social Sciences mentoring, historic wellbeing reporting, and the official poster. Preserved general and national material and added two labelled synthetic examples.
- **Handbook.** Inspected the attached 91-page Computing handbook and the matching official online publication. The local manifest indexes selected text from PDF pages 52 and 54–56, with page-specific links and IT/IS Intake 42 applicability. The printed page numbers are 45 and 47–49.
- **Provenance.** Opened the user-supplied Welfare & Wellbeing page and visually inspected its linked counselling poster. Current contact numbers, hours and staffing were not independently verified. See [source provenance](SOURCE_PROVENANCE.md) for the exact source locations and indexed sections.
- **Answer handling.** Added explicit policy scope checks, reviewed cited institutional excerpts, current-detail abstention, and general model citation validation. Retained the deterministic crisis path. RDF traversal prints direct and expanded paths with the scores from the same FAISS run.
- **Index.** The initial post-change rebuild succeeded with 25 chunks using sentence-transformers/all-MiniLM-L6-v2.
- **Automated checks.** The final uv pytest run passed 20 tests. A separate Streamlit AppTest opened the KDU-only interface, found no institution selector, submitted a scoped attendance question and verified a cited answer with the PDF page 52 link.
- **Measured ontology effects.** T07 brought the study-plan example into the top five and moved the academic-workload guide from fourth to third. T19 brought the Examination Division from outside the top five to first, changing the result from an abstention to a cited transcripts answer. T08 boosted the Computing counsellor directory without changing its rank. These comparisons use the same question and corpus for each mode.
- **Live evaluation.** Ran 22 fictional scenarios with qwen2.5:3b configured, including three ON/OFF comparisons for 25 executions total. The 25 automatic route, expected-source and citation-ID checks passed with no execution errors. Five responses used model-generated guidance and three used reviewed fallback guidance. Ten used reviewed institutional evidence, four abstained, one used the crisis referral, one asked for clarification, and one declined an out-of-scope university request. Human ratings remain unrated. See [raw evaluation](../data/evaluation_raw.json) and [automated summary](../data/evaluation_summary.csv).
- **Coursework evidence.** No report or screenshots were created in this phase. The next stage is reviewing response relevance and source faithfulness, then capturing E1–E8 from the working application.

## 2027-01-01 — Coursework report draft

- Prepared the report from the saved evaluation and source provenance. Student details and E1–E8 screenshots remain labelled placeholders by request.
- The supplied GitHub repository was public and empty when checked. The draft links to its landing page and marks the individual evidence links for completion once files are published and accessible to the marker.
- To rebuild, save authentic crops under `evidence/E1.png` through `evidence/E7.png`, plus `evidence/E8a.png` and `evidence/E8b.png`. From the repository root run `uv run --no-project --with reportlab python docs/build_coursework_report.py --help` for the cover and evidence-link options.

## 2027-01-01 — Guidance routing regression

- Removed the requirement for an ontology keyword match when the local index has sufficiently relevant general guidance. The scoped policy, contact-detail, and crisis routes retain their checks. Added academic-records paraphrases and restored the installed Qwen default.
- Compared raw cosine results for fictional guidance paraphrases against unrelated queries before selecting the semantic fallback cutoff. The full uv test suite passed 26 tests. The coursework evaluation exports retain the earlier recorded run.
- A live Streamlit smoke test verified three distinct responses: generated guidance for homesickness and finals preparation, and a cited KDU Examination Division answer for a paraphrased marks request.
- Produced an editable Word version of the report with the same cover fields, screenshot slots and references. Checked the layout across all 14 sections.

## 2027-01-01 — Computer Science and Software Engineering handbook

- Added the supplied handbook and its official KDU source. Indexed assessment, attendance, the resit components, and the academic warning rule. The handbook names both programmes and gives no intake, so retrieval and the ontology exclude it from numbered-intake questions.
- Rebuilt the FAISS index from 25 to 31 chunks. All 31 pytest checks passed, including CS and SE answers with PDF page citations and exclusions for unsupported programmes and intakes. The earlier coursework evaluation outputs retain their original results.
- Updated the PDF and editable Word coursework drafts with the CS/SE source, scope and regression checks. Both retain the 14-page structure. The Word original was locked, so the revision was saved beside it.

## 2027-01-01 — Crisis phrase regression

- Reproduced the reported failure with a fictional query and a stub generator. The old matcher recognized `hurt myself` but missed `hurting myself`, so `overwhelmed` was classified as Stress and the pipeline entered `generated_guidance`.
- Expanded the safety matcher for inflected self-harm disclosures and explicit immediate intent. Added checks for accidental injury, direct denial, and passing references. The existing early crisis route and response are unchanged.
- All 75 pytest checks passed. The [supplemental safety evaluation](../data/evaluation_safety_regression.json) records 34 crisis runs across both ontology settings with zero classification, ontology lookup, retrieval or Ollama client calls, plus nine negative checks. The earlier evaluation exports are preserved.
