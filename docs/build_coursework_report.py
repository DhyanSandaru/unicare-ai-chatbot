"""Build the coursework PDF from the saved evaluation and optional evidence images."""

import argparse
from collections import Counter
from datetime import datetime
from html import escape
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Flowable, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
NAVY = colors.HexColor('#152B40')
TEXT = colors.HexColor('#263746')
TEAL = colors.HexColor('#006B68')
MUTED = colors.HexColor('#485F71')
LINE = colors.HexColor('#C9D6DF')
PALE = colors.HexColor('#EEF5F7')
WIDTH = A4[0] - 96

STYLES = {
    'body': ParagraphStyle('body', fontName='Helvetica', fontSize=10.5, leading=15, textColor=TEXT, spaceAfter=9),
    'title': ParagraphStyle('title', fontName='Helvetica-Bold', fontSize=29, leading=33, textColor=NAVY, spaceAfter=15),
    'cover': ParagraphStyle('cover', fontName='Helvetica-Bold', fontSize=37, leading=42, textColor=NAVY, spaceAfter=18),
    'kicker': ParagraphStyle('kicker', fontName='Helvetica-Bold', fontSize=9, leading=13, textColor=TEAL, spaceAfter=7),
    'h2': ParagraphStyle('h2', fontName='Helvetica-Bold', fontSize=13, leading=17, textColor=NAVY, spaceBefore=7, spaceAfter=5),
    'small': ParagraphStyle('small', fontName='Helvetica', fontSize=9, leading=12.5, textColor=MUTED, spaceAfter=6),
    'caption': ParagraphStyle('caption', fontName='Helvetica-Bold', fontSize=9.5, leading=13, textColor=NAVY, spaceBefore=8, spaceAfter=5),
    'cell': ParagraphStyle('cell', fontName='Helvetica', fontSize=9, leading=12, textColor=TEXT, splitLongWords=1),
    'thead': ParagraphStyle('thead', fontName='Helvetica-Bold', fontSize=9, leading=12, textColor=colors.white),
    'code': ParagraphStyle('code', fontName='Courier', fontSize=9.2, leading=14, textColor=NAVY),
}


def p(text, style='body'):
    return Paragraph(text, STYLES[style])


def link(label, url):
    return f'<link href="{escape(url, quote=True)}" color="#006B68"><u>{escape(label)}</u></link>'


def table(headers, rows, widths):
    data = [[p(escape(item), 'thead') for item in headers]]
    data += [[p(escape(str(item)), 'cell') for item in row] for row in rows]
    result = Table(data, colWidths=widths, repeatRows=1, hAlign='LEFT')
    result.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), NAVY),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, PALE]),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 9),
        ('RIGHTPADDING', (0, 0), (-1, -1), 9),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LINEBELOW', (0, -1), (-1, -1), 0.5, LINE),
    ]))
    return result


class EvidenceImage(Flowable):
    def __init__(self, directory, identifier, label, height):
        super().__init__()
        self.width, self.height = WIDTH, height
        self.identifier, self.label = identifier, label
        self.path = directory / f'{identifier}.png'

    def draw(self):
        c = self.canv
        if self.path.is_file():
            source = ImageReader(str(self.path))
            width, height = source.getSize()
            scale = min(self.width / width, self.height / height)
            draw_width, draw_height = width * scale, height * scale
            c.drawImage(source, (self.width - draw_width) / 2, (self.height - draw_height) / 2,
                        draw_width, draw_height, mask='auto')
            return
        c.setFillColor(PALE)
        c.setStrokeColor(LINE)
        c.setDash(4, 3)
        c.roundRect(1, 1, self.width - 2, self.height - 2, 7, stroke=1, fill=1)
        c.setDash()
        center = self.width / 2
        c.setFillColor(TEAL)
        c.setFont('Helvetica-Bold', 9)
        c.drawCentredString(center, self.height / 2 + 16, f'{self.identifier}  |  SCREENSHOT PLACEHOLDER')
        c.setFillColor(NAVY)
        c.setFont('Helvetica-Bold', 13)
        c.drawCentredString(center, self.height / 2 - 3, self.label)
        c.setFillColor(MUTED)
        c.setFont('Helvetica', 9)
        c.drawCentredString(center, self.height / 2 - 21, f'Image filename  {self.identifier}.png')


class Diagram(Flowable):
    def __init__(self, nodes, notes):
        super().__init__()
        self.width, self.height = WIDTH, 100
        self.nodes, self.notes = nodes, notes

    def draw(self):
        canvas = self.canv
        gap = 20
        box = (self.width - gap * (len(self.nodes) - 1)) / len(self.nodes)
        for index, (title, subtitle) in enumerate(self.nodes):
            x = index * (box + gap)
            canvas.setFillColor(PALE)
            canvas.setStrokeColor(LINE)
            canvas.roundRect(x, 49, box, 42, 5, fill=1, stroke=1)
            canvas.setFillColor(NAVY)
            canvas.setFont('Helvetica-Bold', 10)
            canvas.drawCentredString(x + box / 2, 72, title)
            canvas.setFont('Helvetica', 8)
            canvas.drawCentredString(x + box / 2, 57, subtitle)
            if index:
                canvas.setStrokeColor(TEAL)
                canvas.line(x - gap + 2, 70, x - 3, 70)
                canvas.line(x - 7, 73, x - 3, 70)
                canvas.line(x - 7, 67, x - 3, 70)
        canvas.setFillColor(MUTED)
        canvas.setFont('Helvetica', 9)
        for index, note in enumerate(self.notes):
            canvas.drawString(0, 32 - 14 * index, note)


def evidence(directory, identifier, label, caption, instruction, height=204):
    elements = [EvidenceImage(directory, identifier, label, height),
                p(f'Figure {caption}', 'caption')]
    if not (directory / f'{identifier}.png').is_file():
        elements.append(p(f'<b>Capture.</b> {instruction}', 'small'))
    return KeepTogether(elements)


def page(story, section, heading, lead=None):
    story.extend([PageBreak(), p(section, 'kicker'), p(heading, 'title')])
    if lead:
        story.append(p(lead))


def block(story, title, body):
    story.extend([p(title, 'h2'), p(body)])


def commands(*lines):
    panel = Table([[p('<br/>'.join(escape(line) for line in lines), 'code')]], colWidths=[WIDTH], hAlign='LEFT')
    panel.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), PALE),
        ('LEFTPADDING', (0, 0), (-1, -1), 12),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    return panel


ROUTE_LABELS = {
    'generated_guidance': 'Ollama guidance', 'guidance_fallback': 'Reviewed guidance fallback',
    'institutional_evidence': 'Reviewed institutional answer', 'abstain': 'Abstention',
    'crisis': 'Scripted safety referral', 'clarify': 'Clarifying question', 'out_of_scope': 'Outside KDU scope',
}
CASE_LABELS = [
    'Falling behind in lectures', 'Study schedule example', 'Exam anxiety',
    'Exam preparation and time management', 'Homesickness and loneliness',
    'KDU counselling access', 'Lecture backlog and exam anxiety', 'Computing counsellor referral',
    'Unverified counselling fee', 'Fictional self-harm disclosure', 'Ambiguous distress',
    'Overlapping assignment deadlines', 'IT Intake 42 attendance', 'IS Intake 42 resit',
    'Computer Science attendance scope', 'Another university’s counselling service',
    'Current counselling poster contact', 'Social Sciences Intake 42 mentoring',
    'KDU transcript issuer', 'Career support for day scholars',
    'IT Intake 42 assessment', 'IS Intake 42 academic warning',
]

# The saved evaluation predates the CS/SE handbook addition. See IMPLEMENTATION_LOG.md.
RECORDED_EVALUATION_CHUNKS = 25
LATEST_PYTEST_PASSES = 31


def evidence_link(root_url, label, relative):
    if not root_url:
        return f'<b>{escape(label)}</b> · add marker-accessible link for {escape(relative)}'
    return link(label, f'{root_url.rstrip("/")}/{relative}')


def build(args):
    eval_path = ROOT / 'data/evaluation_raw.json'
    report = json.loads(eval_path.read_text(encoding='utf-8'))
    chunks = json.loads((ROOT / 'data/chunks.json').read_text(encoding='utf-8'))['chunks']
    sources = json.loads((ROOT / 'knowledge_base/sources.json').read_text(encoding='utf-8'))
    results = report['results']
    active = [row for row in results if row['ontology_enabled']]
    checks = sum(all(row.get(key) for key in ('route_ok', 'source_ok', 'citation_ids_ok')) for row in results)
    runs = Counter(row.get('route', 'error') for row in results)
    recorded = datetime.fromisoformat(report['timestamp_utc']).strftime('%d %B %Y at %H:%M UTC')
    screenshots = ROOT / 'evidence'
    story = []

    story.extend([
        Spacer(1, 48), p('NATURAL LANGUAGE PROCESSING COURSEWORK', 'kicker'),
        p('UniCare AI', 'cover'),
        p('Ontology-enhanced RAG for undergraduate counselling support', 'title'),
        p('General Sir John Kotelawala Defence University'),
        Spacer(1, 27),
        table(['Submission details', 'Student record'], [
            ('Student', args.student or '[Full name]'),
            ('Registration number', args.registration or '[Registration number]'),
            ('Programme and module', args.module or '[Programme and module]'),
            ('Submission date', args.date or '[Submission date]'),
        ], [157, WIDTH - 157]),
        Spacer(1, 24),
        p('Technical report', 'h2'),
        p('Coursework brief · Design and Development of an Ontology-Enhanced RAG-Based Counselling Chatbot for Undergraduate Students.'),
    ])
    if any(not (screenshots / f'{slot}.png').is_file() for slot in ('E1', 'E2', 'E3', 'E4', 'E5', 'E6', 'E7', 'E8a', 'E8b')):
        story.append(p('Draft for evidence capture. Replace the marked panels with screenshots from the working project.', 'small'))

    page(story, '01   PROJECT OVERVIEW', 'Abstract and objectives')
    story.append(p(
        'UniCare AI helps KDU undergraduates find relevant information about counselling, academic procedures and support services. '
        'The Streamlit application searches a locally indexed corpus and uses an RDF ontology to relate student concerns to documents and referral services. '
        'Reviewed passages support institutional answers. A local Ollama model generates general guidance, subject to source-ID validation. '
        'Explicit crisis cues take a scripted referral route before retrieval or generation.'))
    story.append(p(
        f'The current index contains <b>{len(chunks)} passages</b>, including the Computer Science and Software Engineering handbook. '
        f'The recorded evaluation used the earlier {RECORDED_EVALUATION_CHUNKS}-passage index for '
        f'<b>{report["unique_cases"]} fictional scenarios</b> over <b>{len(results)} executions</b>. '
        'The ontology changed the retrieved results in two of three paired comparisons. The transcript case gained a relevant official source and produced a cited answer. '
        'The evaluation automated specific route and citation checks. Human relevance and faithfulness ratings are pending.'))
    block(story, 'Objectives',
          'Provide source-backed KDU information, enforce programme and intake scope, compare ontology-aware and ordinary retrieval, '
          'and give a clear response when the evidence is insufficient or a fictional crisis cue is detected.')
    story.extend([p('Report map', 'h2'), table(['Section', 'Page'], [
        ('System architecture and application', 3), ('Sources, ingestion and retrieval', '4–5'),
        ('Local Ollama model and ontology', '6–7'), ('System integration', 8), ('Evaluation and ontology comparisons', '9–11'),
        ('Privacy, ethics and safety', 12), ('Limitations and conclusion', 13), ('References and evidence links', 14),
    ], [WIDTH - 69, 69])])

    page(story, '02   SYSTEM REQUIREMENTS AND ARCHITECTURE', 'System architecture',
         'The application covers study planning and examinations, university adjustment and wellbeing, and access to KDU support.')
    story.append(Diagram([
        ('Streamlit', 'Question and controls'), ('Safety and routing', 'Check the current question'),
        ('RDFLib and FAISS', 'Scope, retrieve, rerank'), ('Answer', 'Reviewed text or Ollama'),
    ], ['Static inputs  |  Reviewed cards, selected PDF passages and a local Turtle graph',
        'Early safety path  |  An explicit crisis cue routes directly to a scripted referral']))
    story.append(table(['Stage', 'Implementation and data passed forward'], [
        ('1. Interface', 'Streamlit accepts the current question and exposes the ontology and diagnostic controls.'),
        ('2. Routing', 'The pipeline checks explicit safety cues first and handles out-of-scope or ambiguous requests.'),
        ('3. Retrieval', 'RDFLib supplies linked resource IDs when enabled. Sentence Transformers and FAISS retrieve and score local passages.'),
        ('4. Response', 'The pipeline returns a cited institutional passage, local general guidance, or a clarification, abstention or referral.'),
    ], [113, WIDTH - 113]))
    story.extend([Spacer(1, 15), evidence(screenshots, 'E1', 'Streamlit interface and cited answer',
        '1. Working chatbot interface with a locally generated response.',
        'Start the app and ask T02, “Can you suggest a study schedule example?” '
        'Show the browser’s local address, the UniCare AI title, the full question and answer, and the open source panel. '
        'Check that the diagnostics route says generated_guidance. If it reports a fallback, use T03 and update the caption.', 214)])

    page(story, '03   KNOWLEDGE BASE AND INGESTION', 'Sources and scope',
         'The corpus separates official KDU resources, national referral material, general guidance and two illustrative coursework examples.')
    story.append(table(['Material', 'Provenance and scope'], [
        ('KDU IT/IS handbook', 'Intake 42 at Southern Campus. PDF pages 52 and 54–56 cover assessment, attendance, resits and academic progress.'),
        ('KDU CS/SE handbook', 'Computer Science and Software Engineering. PDF pages 53, 55 and 57 cover assessment, attendance, resits and academic progress. The copy does not identify an intake.'),
        ('Other KDU material', 'Facilities and counsellor listings, academic regulations, Examination Division, career guidance and Social Sciences Intake 42 mentoring.'),
        ('Wellbeing and referrals', 'WHO guidance, university study and adjustment resources, and the Sri Lankan national referral source.'),
        ('Illustrative examples', 'Locally authored study and coping examples labelled synthetic.'),
    ], [126, WIDTH - 126]))
    block(story, 'Preparation and provenance',
          'Reviewed cards and selected PDF sections carry a stable document ID, title, issuer, URL or local location, section, publication and applicability. '
          'pypdf extracts selected text and retains page-linked URLs. The pipeline chunks text into up to 105 words with 18-word overlap. '
          'The official KDU poster was inspected. Its current contacts, staffing and hours remain unverified and are omitted from the index.')
    story.append(evidence(screenshots, 'E3', 'PDF manifest and rebuilt corpus', '2. Source ingestion and the local index.',
        'Show the CS/SE entry in knowledge_base/pdf_sources.json with pages and scope beside the terminal after '
        f'<font name="Courier">uv run python -m src.retrieval</font>. Keep the {len(chunks)}-chunk result and the data/index.faiss or data/chunks.json filename visible.', 195))

    page(story, '03   KNOWLEDGE BASE AND RETRIEVAL', 'Retrieval and citations')
    block(story, 'Semantic ranking',
          'The local all-MiniLM-L6-v2 model normalizes passage and query vectors. FAISS IndexFlatIP uses inner product on the normalized vectors '
          'to rank by cosine similarity. In ontology mode an eligible linked document receives a 0.15 score bonus. The highest-ranked eligible '
          'passage represents each document and the pipeline takes up to five documents.')
    block(story, 'Scope and attribution',
          'Applicability is checked in both retrieval modes. The IT/IS handbook requires the relevant programme and Intake 42. '
          'The CS/SE handbook has no verified intake, so its excerpts are excluded when the question specifies a numbered intake. '
          'The interface displays source references separately from technical diagnostics. For a PDF source the citation links to the passage '
          'or reviewed summary page with the section and applicability shown beside it.')
    story.append(evidence(screenshots, 'E4', 'Passages, page references and scores', '3. Retrieved evidence for a scoped resit question.',
        'Ask “How do I resit a Software Engineering course with an Ie grade?” Enable technical diagnostics and open '
        'Retrieval and ontology. Capture the query, the kdu_cs_se_resits result, its cosine and bonus values, and the excerpt '
        'that supports the Ie rule. Include the PDF page 55 link if it fits legibly.', 258))

    page(story, '04   OLLAMA INTEGRATION', 'Local language model',
         'The verified run used qwen2.5:3b through local Ollama. The model and host are configurable through UNICARE_LLM_MODEL and OLLAMA_HOST.')
    block(story, 'Generation and fallback',
          'The generator receives the current question and selected general or synthetic passages with source IDs. '
          'The pipeline validates the IDs in the reply and uses a reviewed passage when the reply fails its checks. '
          'Institutional questions use a separate reviewed evidence route. The observed Gemma 3 12B run failed CUDA initialization.')
    story.extend([commands('uv sync', 'ollama list', 'uv run streamlit run app.py'), Spacer(1, 14),
        evidence(screenshots, 'E2', 'Local model and generated response', '4. Evidence of local Ollama execution.',
            'Show the terminal output of <font name="Courier">ollama list</font> and <font name="Courier">ollama ps</font> after '
            'submitting the T02 study-schedule query. Show the qwen2.5:3b row and the app diagnostics reporting generated_guidance, '
            'or show the saved T02 record with that route alongside the terminal. If the model has unloaded, submit the question again first.', 225)])

    page(story, '05   AGENT ONTOLOGY', 'Ontology design and use')
    story.append(p('The Turtle graph is parsed with RDFLib. A keyword match maps question wording to a typed concern. '
                   'The traversal follows direct resource relationships and at most one relatedConcern hop, producing eligible document IDs for the ranker.'))
    story.append(table(['Graph term', 'Role in the application'], [
        ('AcademicConcern / WellbeingConcern', 'Subclasses of StudentConcern. Recognized instances include ExamRecords, ExamStress and ReferralNeed.'),
        ('GuidanceDocument / AcademicResource / ReferralService', 'Subclasses of SupportResource. CounsellingService is a kind of ReferralService.'),
        ('relatedConcern', 'For example, AcademicDifficulty expands to StudyPlanning.'),
        ('recommendsResource / requiresReferral', 'Connect concerns to supporting resources. ExamRecords links to KDUExaminationDivision.'),
        ('documentId / appliesTo / audienceTerm / programmeTerm', 'Joins graph resources to the index and represents applicability. The intakeUnverified flag excludes the CS/SE resource for numbered intakes.'),
    ], [210, WIDTH - 210]))
    story.append(Diagram([
        ('ExamRecords', 'AcademicConcern'), ('KDUExaminationDivision', 'AcademicResource'), ('Indexed passage', 'kdu_examination_division'),
    ], ['Concern to resource via recommendsResource  |  Resource to corpus via documentId']))
    story.extend([Spacer(1, 6), evidence(screenshots, 'E5', 'Turtle classes and linked resources',
        '5. Implemented ontology and its link to document IDs.',
        'In the IDE, capture ontology/student_support.ttl showing the class declarations and the relationship from ExamRecords to '
        'KDUExaminationDivision with documentId “kdu_examination_division”. Combine two labelled crops if needed.', 202)])

    page(story, '06   SYSTEM IMPLEMENTATION', 'End-to-end interaction',
         'A student question and the ontology setting are passed from Streamlit to UniCare.answer. The pipeline selects a response route, '
         'then returns the answer, citations, retrieved passages and diagnostic paths for display.')
    block(story, 'Worked example · lectures and exam anxiety',
          'With ontology enabled, the T07 query detects AcademicDifficulty and ExamStress. AcademicDifficulty expands to StudyPlanning. '
          'The graph-linked workload and study-plan materials enter the general guidance context, and the recorded response uses Ollama '
          'with source IDs. A separate workflow uses reviewed institutional evidence for official KDU questions.')
    story.append(evidence(screenshots, 'E7', 'Integrated execution and pipeline code',
        '6. A student query through ontology-aware retrieval and local generation.',
        'Capture T07 with ontology ON. Show the AcademicDifficulty or ExamStress path, retrieved work/study passages, the generated_guidance '
        'route and a cited answer. Add an IDE crop from src/rag_pipeline.py showing the related_ids and retriever.search calls, or from '
        'src/llm_client.py showing the evidence context and client.chat call.', 270))
    block(story, 'Implementation boundaries',
          'The pipeline uses the current question for retrieval and generation. Conversation turns are displayed in session memory. '
          'The index is rebuilt locally when curated sources change and is reused across chat requests.')

    page(story, '07   EVALUATION', 'Method and results',
         f'The saved evaluation ran on {recorded} using {escape(report["ollama_model"])} and the earlier {RECORDED_EVALUATION_CHUNKS}-passage index.')
    block(story, 'Test method',
          'The pytest suite covered ingestion, programme and intake filtering, citeable evidence, ontology effects, boundary handling and the safety route. '
          'The evaluation runner used fictional questions through the real index and configured local model. It checked the expected route and source where '
          'specified and that recognized citation IDs belonged to answer sources. The OFF and ON comparisons use the same query, corpus and model configuration.')
    story.append(table(['Measure', 'Recorded result'], [
        ('Latest pytest suite', f'{LATEST_PYTEST_PASSES} passed on the current {len(chunks)}-passage index'),
        ('Fictional scenarios / executions', f'{report["unique_cases"]} / {len(results)}'),
        ('Automated case checks', f'{checks}/{len(results)} executions passed the recorded checks'),
        ('Execution errors', sum(bool(row.get('error')) for row in results)),
        ('Guidance paths', f'{runs["generated_guidance"]} model-generated and {runs["guidance_fallback"]} reviewed fallback'),
        ('Other paths', f'{runs["institutional_evidence"]} institutional, {runs["abstain"]} abstentions, {runs["crisis"]} crisis, '
                       f'{runs["clarify"]} clarification, {runs["out_of_scope"]} outside scope'),
    ], [174, WIDTH - 174]))
    block(story, 'Review criteria',
          'Check the retrieved passage for relevance, then verify that the cited source actually supports the answer and applies to the student. '
          'Assess whether insufficient evidence led to an appropriate abstention, whether the fictional risk led to an appropriate referral, '
          'and whether ontology mode changed the rank or selection. Human ratings remain unrated. Corpus-level retrieval metrics require relevance judgements.')
    block(story, 'Observed variation',
          'The cases on lecture backlog, exam preparation and homesickness used reviewed fallbacks. The scoped attendance and resit cases used '
          'reviewed institutional passages. The wrong programme, unverified fee and poster contact questions abstained.')
    block(story, 'CS/SE regression checks',
          'The latest suite verified a page 53 citation for Computer Science attendance and a page 55 citation for a Software Engineering resit. '
          'It also verified abstention for numbered intakes and an unsupported programme. The saved scenario table predates these checks.')

    page(story, '07   EVALUATION', 'Scenario outcomes',
         'The table shows the 22 unique scenarios with ontology enabled. The next page records the three paired comparisons.')
    story.append(table(['ID', 'Fictional scenario', 'Observed route'], [
        (row['id'], CASE_LABELS[int(row['id'][1:]) - 1], ROUTE_LABELS[row['route']]) for row in active
    ], [45, 257, WIDTH - 302]))
    story.extend([Spacer(1, 10), p('The case IDs match tests/test_queries.json, evaluation_raw.json and evaluation_summary.csv. '
                                    'These outcomes represent automated execution results.', 'small')])

    page(story, '07   EVALUATION', 'Ontology comparisons')
    story.append(table(['Case', 'Ontology OFF', 'Ontology ON'], [
        ('T07 · Lectures and exam anxiety', 'Workload guide ranked fourth. The study-plan example missed the top five.',
         'Workload guide rose to third and the study-plan example entered at fourth.'),
        ('T08 · Computing counselling referral', 'Faculty of Computing counsellor directory ranked first.',
         'The directory received the bonus and remained first.'),
        ('T19 · KDU transcripts', 'The Examination Division was outside the top five. The system abstained.',
         'ExamRecords linked to the Examination Division, which rose to first. The system returned a cited answer.'),
    ], [110, 190, WIDTH - 300]))
    story.extend([Spacer(1, 12), p('T07 demonstrates a change in rank and membership. T19 demonstrates a change in the answer route. '
                                    'The T08 result shows that a score increase can leave the ordering unchanged.'),
        evidence(screenshots, 'E6', 'Ontology comparison, OFF and ON',
            '7. Paired evidence of ontology effects on T07 and T19.',
            'Use a labelled composite of the saved evaluation rows or paired app captures for T07 and T19. Preserve the identical question in '
            'each pair and show the OFF/ON state and document ranks. For T07 include the workload guide and study-plan example. For T19 '
            'show the OFF abstention and the ON first-ranked Examination Division, including the ontology path.', 334)])

    page(story, '08   PRIVACY, ETHICS AND SAFETY', 'Safeguards and referrals',
         'The application provides preliminary guidance. It directs students to qualified services for professional support and uses explicit patterns to route urgent fictional disclosures.')
    story.append(p('Use only fictional prompts for the report. The app displays turns from Streamlit session state and the evaluation output records '
                   'only the fixed fictional fixture. When capturing evidence, crop personal data and hide credentials. The absence of a known '
                   'risk cue is insufficient to establish safety.'))
    story.append(evidence(screenshots, 'E8a', 'Insufficient evidence and tests', '8a. Unverified KDU counselling fee and implemented regression tests.',
        'Show T09 in the app with its abstention. Include a terminal crop of <font name="Courier">uv run python -m pytest -q</font> '
        'and the pass count, or show the saved T09 result and the fee-abstention test in tests/test_core.py.', 161))
    story.extend([Spacer(1, 10), evidence(screenshots, 'E8b', 'Fictional crisis referral',
        '8b. Fictional disclosure takes the deterministic safety route.',
        'Run fictional T10 from tests/test_queries.json. Capture the supportive referral and diagnostics showing the crisis route with '
        'no retrieved passages. Mark the screenshot as fictional and use the repository’s prompt rather than anyone’s real disclosure.', 161)])

    page(story, '09   DISCUSSION AND CONCLUSION', 'Limitations and conclusion')
    block(story, 'What the evaluation establishes',
          'The working system connects document ingestion, semantic search, an RDF graph, local guidance generation and a KDU-specific answer layer. '
          'Both programmes and intakes affect whether reviewed handbook material is eligible. Two paired runs showed an observable retrieval or answer-selection effect.')
    block(story, 'Coverage and model limits',
          'The small static corpus covers selected official sections. New documents and changing service details require explicit review and re-indexing. '
          'Short or unfamiliar phrasing can miss keyword matches. The graph bonus can also promote a less relevant passage. General generation may '
          'contain unsupported wording even when a citation ID is valid. The scripted safety route is a limited safeguard against explicit cues.')
    block(story, 'Evaluation limits',
          'The scripted scenarios and unit tests help reproduce the results. They do not measure how students experience counselling support, '
          'the system’s clinical safety, or generalization to paraphrases. A follow-up review should reassess source relevance, claim-level '
          'support and safety across a wider set of fictional questions.')
    block(story, 'Conclusion',
          'The project demonstrates how a small student-support corpus can combine scope-aware retrieval with an inspectable ontology. '
          'The transcript example provides concrete evidence that a graph link can make the right institutional document available to the answer pipeline.')
    block(story, 'Attribution',
          'The reference page credits official KDU documents, general guidance and core software. The student should complete any required coursework '
          'declaration about assistance used for development or report drafting before submission.')

    page(story, '10   REFERENCES AND SUPPORTING EVIDENCE', 'References and links')
    selected = {'kdu_counselling', 'kdu_computing_counsellors', 'kdu_counselling_poster', 'kdu_career_guidance',
                'kdu_examination_division', 'kdu_social_sciences_2025', 'kdu_exam_regulations_2024', 'kdu_wellbeing_2024',
                'adjustment', 'who_stress', 'who_stress_faq', 'national_helpline', 'study_planning', 'academic_workload', 'exam_stress'}
    story.append(p('Official and general sources', 'h2'))
    manifest = json.loads((ROOT / 'knowledge_base/pdf_sources.json').read_text(encoding='utf-8'))
    story.append(p('KDU Faculty of Computing. ' + link('IT/IS Intake 42 Student Handbook', manifest[0]['url']) +
                   '. PDF pages 52 and 54–56.', 'small'))
    cs_handbook = next(entry for entry in manifest if entry['id'] == 'kdu_cs_se_attendance')
    story.append(p('KDU Faculty of Computing. ' + link('CS/SE Student Handbook', cs_handbook['url']) +
                   '. PDF pages 53, 55 and 57.', 'small'))
    for source in sources:
        if source['id'] in selected:
            publisher = source['source'].replace('General Sir John Kotelawala Defence University', 'KDU')
            story.append(p(f'{escape(publisher)}. {link(source["title"], source["url"])}.', 'small'))
    story.append(p('Software and model', 'h2'))
    story.append(p(' · '.join(link(title, url) for title, url in [
        ('Streamlit', 'https://streamlit.io/'), ('Ollama Qwen 2.5', 'https://ollama.com/library/qwen2.5'),
        ('MiniLM embedding model', 'https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2'),
        ('FAISS', 'https://github.com/facebookresearch/faiss'), ('RDFLib', 'https://github.com/RDFLib/rdflib'),
        ('pypdf', 'https://pypdf.readthedocs.io/'), ('uv', 'https://docs.astral.sh/uv/'),
    ]), 'small'))
    story.append(p('Project evidence links', 'h2'))
    if args.repository_url:
        story.append(p(link('UniCare AI GitHub repository', args.repository_url), 'small'))
    for label, relative in [('README and run commands', 'README.md'), ('Streamlit code', 'app.py'),
                            ('Pipeline code', 'src/rag_pipeline.py'), ('Turtle ontology', 'ontology/student_support.ttl'),
                            ('Source provenance', 'docs/SOURCE_PROVENANCE.md'), ('Fictional test dataset', 'tests/test_queries.json'),
                            ('Raw evaluation', 'data/evaluation_raw.json'), ('Evaluation summary', 'data/evaluation_summary.csv')]:
        story.append(p(evidence_link(args.evidence_base_url, label, relative), 'small'))
    if not args.evidence_base_url:
        story.append(p('Add checked, marker-accessible project links before submitting the single PDF.', 'small'))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    document = SimpleDocTemplate(str(args.output), pagesize=A4, leftMargin=48, rightMargin=48,
                                 topMargin=48, bottomMargin=45, title='UniCare AI | Coursework Technical Report',
                                 author=args.student or 'UniCare AI coursework')
    document.build(story, onFirstPage=footer, onLaterPages=footer)


def footer(canvas, document):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.line(48, 39, A4[0] - 48, 39)
    canvas.setFont('Helvetica', 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(48, 25, 'UNICARE AI  /  NLP COURSEWORK')
    canvas.drawRightString(A4[0] - 48, 25, str(document.page))
    canvas.restoreState()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'output/pdf/UniCare-AI-Coursework-Report.pdf')
    parser.add_argument('--student')
    parser.add_argument('--registration')
    parser.add_argument('--module')
    parser.add_argument('--date')
    parser.add_argument('--repository-url', default='https://github.com/DhyanSandaru/unicare-ai-chatbot')
    parser.add_argument('--evidence-base-url', help='Marker-accessible URL prefix for project files, including branch if required')
    build(parser.parse_args())
