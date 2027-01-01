"""Translate concern matches and RDF relationships into document IDs."""
from rdflib import Graph, Namespace

from config import ONTOLOGY_FILE
from src.ingestion import matches_audience

NS = Namespace('https://example.org/unicare#')
KEYWORDS = {
    'AcademicDifficulty': ('falling behind', 'keep up', 'coursework', 'lectures', 'assignment'),
    'StudyPlanning': ('study plan', 'study schedule', 'study routine', 'study effectively'),
    'TimeManagement': ('time management', 'manage my time', 'deadline', 'procrastinat', 'organize my week', 'organise my week'),
    'ExamPreparation': ('exam preparation', 'prepare for exams', 'revision', 'revise'),
    'ExamStress': ('exam stress', 'exam anxiety', 'anxious about my exams', 'stressed about exams', 'overwhelmed by exams'),
    'ExamProcedure': ('defer', 'leave of absence', 'missed an exam', 'miss an exam', 'exam regulations', 'academic leave'),
    'Attendance': ('attendance', 'eligible to sit'),
    'Resit': ('resit', 're-sit', 'repeat exam', 'repeat a course'),
    'Assessment': ('continuous assessment', 'pass mark', 'grading', 'exam criteria'),
    'ExamRecords': ('transcript', 'exam results', 'examination division', 'degree verification',
                    'copy of my grades', 'copy of my marks', 'statement of results', 'academic record'),
    'AcademicProgress': ('poor performance', 'academic warning', 'low gpa', 'low sgpa'),
    'CareerPlanning': ('career', 'employment', 'first job'),
    'Mentoring': ('mentor', 'academic advis', 'study advis'),
    'Stress': ('stress', 'overwhelm'),
    'AdjustmentDifficulty': ('adjust', 'homesick', 'first year', 'new to university', 'settle in'),
    'Loneliness': ('lonely', 'alone', 'no friends', 'isolated'),
    'CounsellingAccess': ('counselling', 'counseling', 'counsellor', 'counselor', 'student support office', 'helpline'),
    'ReferralNeed': ('professional help', 'referral', 'mental health support', 'talk to a professional'),
}


class OntologyEngine:
    def __init__(self):
        self.graph = Graph()
        self.graph.parse(str(ONTOLOGY_FILE), format='turtle')

    def detect_concerns(self, query):
        text = query.casefold()
        return [name for name, cues in KEYWORDS.items() if any(cue in text for cue in cues)]

    def related_ids(self, concerns, query=''):
        """Trace direct resource links and one-hop related concerns."""
        ids, paths = [], []
        for concern in concerns:
            node = NS[concern]
            origins = [(node, concern)]
            for related in sorted(self.graph.objects(node, NS.relatedConcern)):
                origins.append((related, f'{concern} --relatedConcern--> {related.split("#")[-1]}'))
            for origin, step in origins:
                for relation in ('recommendsResource', 'requiresReferral'):
                    for resource in sorted(self.graph.objects(origin, NS[relation])):
                        terms = self.graph.objects(resource, NS.audienceTerm)
                        programmes = self.graph.objects(resource, NS.programmeTerm)
                        if not matches_audience(query, map(str, terms), tuple(map(str, programmes)),
                                                intake_unverified=bool(self.graph.value(resource, NS.intakeUnverified))):
                            continue
                        doc_id = self.graph.value(resource, NS.documentId)
                        if doc_id:
                            ids.append(str(doc_id))
                            paths.append(f'{step} --{relation}--> {resource.split("#")[-1]} [{doc_id}]')
        return list(dict.fromkeys(ids)), list(dict.fromkeys(paths))

    def ontology_size(self):
        return len(self.graph)
