"""Conservative crisis routing. A rule-based safety net, not clinical assessment."""
import re
CRISIS_PATTERNS = [
    r'\b(kill myself|end my life|take my life|suicide|suicidal)\b',
    r'\b(hurt myself|harm myself|self[- ]harm|cut myself)\b',
    r'\b(i (?:am|might be) in immediate danger|i am not safe right now)\b',
]

def is_crisis(text):
    return any(re.search(p, text.lower()) for p in CRISIS_PATTERNS)

def crisis_response():
    return ("I'm sorry you're facing this. Your immediate safety matters more than an online answer. "
            "If you may hurt yourself or are in immediate danger, please contact local emergency "
            "services or go to the nearest emergency department now. If possible, tell someone "
            "you trust and ask them to stay with you. In Sri Lanka, the National Institute of "
            "Mental Health lists the 1926 National Mental Health Helpline: "
            "https://nimh.health.gov.lk/en/1926-national-mental-health-helpline/. "
            "I can't provide emergency care or monitor your safety.")
