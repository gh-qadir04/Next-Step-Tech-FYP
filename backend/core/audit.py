"""Helper: write an audit-log entry. Never breaks the main request."""
from .models import AuditLog


def log_audit(actor, action, entity, entity_id=None, detail=""):
    try:
        return AuditLog.objects.create(
            actor=actor if getattr(actor, "pk", None) else None,
            action=action, entity=entity, entity_id=entity_id, detail=detail[:500])
    except Exception:
        return None
