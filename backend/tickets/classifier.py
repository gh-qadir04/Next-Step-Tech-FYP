"""Deterministic, keyword-based ticket classification (SDD: AI classification).

No ML library is needed: a small rule table maps keywords in the ticket
title/description to a category and a suggested priority. Fully explainable
in a viva, and it never needs a model file or an external service.
"""

# Order matters: specific topics (Network / Cloud / Security) are checked
# BEFORE the generic "down / outage / crash" rule, so "Wi-Fi network is
# down" classifies as Network, not generic Support.
RULES = [
    # (keywords, category, suggested priority)
    (("hack", "breach", "virus", "malware", "ransomware", "phishing", "attack"),
     "Security", "critical"),
    (("wifi", "wi-fi", "network", "internet", "vpn", "router", "lan", "dns"),
     "Network", "medium"),
    (("cloud", "aws", "azure", "server", "hosting", "backup", "storage"),
     "Cloud", "medium"),
    (("password", "login", "access", "account", "reset"),
     "Support", "medium"),
    (("down", "outage", "offline", "crash", "not working", "urgent", "emergency"),
     "Support", "high"),
    (("slow", "lag", "timeout", "performance", "error", "bug", "fails", "broken"),
     "Support", "high"),
    (("consult", "advice", "plan", "strategy", "migrate", "upgrade"),
     "IT Consulting", "low"),
]

PRIORITY_RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}


def classify_ticket(title, description):
    """Return (category, suggested_priority) for a ticket's text."""
    text = f"{title or ''} {description or ''}".lower()
    for keywords, category, priority in RULES:
        if any(kw in text for kw in keywords):
            return category, priority
    return "Support", "medium"
