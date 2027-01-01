# UniCare AI

Local counselling-support chatbot for **General Sir John Kotelawala Defence University (KDU) undergraduates**. It covers academic planning, examinations, university adjustment, wellbeing, and access to student support. For professional care, speak with a qualified counsellor.

## Run locally

Install Ollama and use Python 3.12 with uv.

    uv sync
    ollama pull qwen2.5:3b
    uv run streamlit run app.py

Qwen is the verified local configuration. If another installed model works on your machine, set the PowerShell environment variable $env:UNICARE_LLM_MODEL to its exact Ollama name. The default Ollama endpoint is local and can be configured with OLLAMA_HOST. Gemma 3 12B failed CUDA initialization in the observed environment.

The first run may need to download the all-MiniLM-L6-v2 embedding model. Retrieval and inference use local files and local Ollama after setup. Following a citation opens the public source separately.

## How an answer is produced

1. Streamlit sends the question to the pipeline. Explicit crisis cues use a deterministic referral before retrieval or generation.
2. The ontology maps recognized concerns to resources using RDFLib. It follows one related-concern hop and direct recommendation or referral edges. The toggle disables the 0.15 rank bonus and exposes ordinary semantic retrieval for comparison.
3. Sentence Transformers encode the question. FAISS ranks local passages, applies document applicability filters, and displays the best eligible chunk per document.
4. Institutional answers use cited, reviewed source cards or PDF section summaries. Live details such as prices, phone numbers and hours are deferred to official channels. Ollama writes general guidance from general and synthetic evidence only. The pipeline validates cited IDs and falls back to a reviewed passage if the answer fails validation.

The IT/IS handbook applies only to the Southern Campus BSc (Hons) Information Technology and Information Systems programmes for Intake 42. A handbook-specific answer requires both the programme and intake in the question. Use the full programme name or uppercase IT/IS. The Social Sciences handbook also requires its programme and intake. The app displays source title, URL, section, publication information and applicability with the answer.

## Maintain the static knowledge base

- [sources.json](knowledge_base/sources.json) holds reviewed source cards. General third-party advice excludes those institutions’ own services. The two original illustrative examples carry synthetic scope and a local source location. They have no external publication URL.
- [pdf_sources.json](knowledge_base/pdf_sources.json) lists selected sections of the [IT/IS Intake 42 handbook](knowledge_base/pdfs/Student-Handbook-IT-42.pdf) and the [Computer Science and Software Engineering handbook](knowledge_base/pdfs/Student-Handbook-CS.pdf). The CS/SE copy does not identify an intake. Its excerpts support questions about the handbook and are excluded when a question specifies a numbered intake.
- [Source provenance](docs/SOURCE_PROVENANCE.md) records source scope and the poster’s verification status. The poster image is not bundled with the app.

To add a publicly available KDU handbook, intake guide, regulation, or other support PDF, inspect it first. Place the reviewed file in knowledge_base/pdfs and add a manifest entry using an existing one as a template. Use a unique ID, official HTTPS URL, actual title and publisher, section, publication information, applicability, and 1-based PDF pages. Use start/end markers to trim sections. Use audience_terms for required scope terms and programme_terms for alternative programme names. A reviewed summary and topics let the institutional route display the relevant excerpt; summary_page may point to the page that supports that summary. Add a corresponding Turtle resource with the same ID when a concern should prioritize the document. Scanned pages require a reviewed text transcription or text-layer PDF.

    uv run python -m src.retrieval

The rebuilt FAISS index is data/index.faiss. Its paired data/chunks.json records the embedding model, the extracted or curated text, and the metadata for each passage. Restart Streamlit after source changes so its cached retriever reloads.

## Evaluate

    uv run python -m pytest -q
    uv run python -m tests.evaluate

The evaluation executes fictional cases with the actual index and configured Ollama connection. It records retrieved IDs, ranks, scores, ontology paths, answers, cited sources, routes, and errors in data/evaluation_raw.json. The CSV summarizes automated checks. Compare the recorded OFF and ON runs for the ontology cases. Human review starts unrated. Use retrieval relevance, factual support, citation accuracy, applicability, abstention and referral behaviour as review criteria.

For coursework, capture E1 through E8 from the running environment. Include the chat response, Ollama setup and response, source ingestion and index, passages and scores, ontology, baseline comparison, integration, and insufficient-evidence and fictional safety cases. Do not use identifiable student disclosures. The UI keeps chat turns in session memory. The model receives the current question and retrieved context. Keyword-based concern and safety matching has limited paraphrase coverage. The existence of a valid citation ID does not by itself establish claim-level support in generated general guidance.
