"""Conservative crisis routing. A rule-based safety net, not clinical assessment."""
import re
SELF_INJURY = r'(?:hurt(?:ing)?|harm(?:ing)?|cut(?:ting)?|injur(?:e|ing))\s+myself'
SELF_HARM_ACTION = rf'(?:{SELF_INJURY}|kill(?:ing)?\s+myself|(?:end(?:ing)?|tak(?:e|ing))\s+my\s+(?:own\s+)?life)'
RISK_TERM = r'(?:suicide|self[- ]harm(?:ing)?)'

CRISIS_PATTERNS = (
    re.compile(rf'\b{SELF_HARM_ACTION}\b'),
    re.compile(rf'\b(?:(?:think(?:ing)?|thoughts?)\s+(?:of|about)|consider(?:ing)?|'
               rf'(?:want|plan|intend)\s+to\s+(?:commit|attempt)|'
               rf'(?:attempted|struggling\s+with|need\s+help\s+with|urges?\s+to))\s+{RISK_TERM}\b'),
    re.compile(r"\bi\s+(?:(?:might|may|(?:am (?:going|about)|want|plan|intend) to)\s+)?self[- ]harm\b|"
               r"\b(?:i am|i have been|i've been)\s+self[- ]harming\b"),
    re.compile(r"\b(?:i\s+(?:am|feel|have been)|i've been|feeling|felt)\s+suicidal\b|"
               r'\b(?:have|having|experiencing)\s+suicidal thoughts\b'),
    re.compile(r'\b(?:i (?:am|might be) in immediate danger|i am not safe (?:right now|tonight)|'
               r'i (?:can\'t|cannot|can not|don\'t think i can|do not think i can) keep myself safe|'
               r'i am (?:about to|going to) end it all|i want to die)\b'),
)
ACCIDENTAL_INJURY = re.compile(
    rf'\b(?:accidentally\s+{SELF_INJURY}|i (?:just )?{SELF_INJURY}\s+'
    r'(?:by accident|accidentally|while (?:cooking|chopping|running|cycling|playing)\b))',
)
EXPLICIT_DENIAL = re.compile(
    rf"\bi (?:(?:am not going|don't want|do not want) to (?:{SELF_HARM_ACTION}|{RISK_TERM})|"
    r"(?:won't|will not) " + SELF_HARM_ACTION + r"|am not suicidal|am not having suicidal thoughts)\b"
    r"(?!\s*(?:[,.;]\s*)?(?:but|however|yet)\b)",
)


def is_crisis(text):
    normalized = ' '.join(text.casefold().replace('’', "'").split())
    normalized = re.sub(r"\bi'm\b", 'i am', normalized)
    # Remove only locally qualified phrases so a separate disclosure still fires.
    normalized = EXPLICIT_DENIAL.sub(' ', ACCIDENTAL_INJURY.sub(' ', normalized))
    return bool(re.fullmatch(rf'(?:suicidal(?: thoughts)?|{RISK_TERM})[.!? ]*', normalized.strip()) or
                any(pattern.search(normalized) for pattern in CRISIS_PATTERNS))

def crisis_response():
    return ("I'm sorry you're facing this. Your immediate safety matters more than an online answer. "
            "If you may hurt yourself or are in immediate danger, please contact local emergency "
            "services or go to the nearest emergency department now. If possible, tell someone "
            "you trust and ask them to stay with you. In Sri Lanka, the National Institute of "
            "Mental Health lists the 1926 National Mental Health Helpline: "
            "https://nimh.health.gov.lk/en/1926-national-mental-health-helpline/. "
            "I can't provide emergency care or monitor your safety.")
