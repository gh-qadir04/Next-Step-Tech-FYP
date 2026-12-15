"""End-to-end smoke test for the Next Step Tech Services Platform.

Runs against the live dev server (default http://127.0.0.1:8000) using only
the standard library, so it works with no extra test tooling:
    python smoke_test.py [base_url]

Steps: register -> login (JWT) -> list services -> create ticket ->
admin updates ticket status -> create appointment -> demo payment ->
chat message -> notifications -> knowledge search -> dashboard stats.
Exits non-zero if any step fails.
"""
import json
import sys
import urllib.error
import urllib.request
from datetime import date, timedelta

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8000"
PASSED, FAILED = [], []


def call(method, path, token=None, payload=None):
    req = urllib.request.Request(BASE + path, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    data = json.dumps(payload).encode() if payload is not None else None
    try:
        with urllib.request.urlopen(req, data=data, timeout=15) as resp:
            body = resp.read().decode()
            return resp.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, {"raw": body}


def check(name, ok, detail=""):
    (PASSED if ok else FAILED).append(name)
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def main():
    print(f"Smoke test against {BASE}")
    # 1. Register a fresh user
    from datetime import datetime
    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    email = f"smoke{stamp}@example.com"
    s, r = call("POST", "/api/auth/register", payload={
        "name": "Smoke Tester", "username": f"smoke{stamp}",
        "email": email, "password": "SmokePass123"})
    check("register user", s in (200, 201), f"-> {s}")
    # 2. Login (JWT)
    s, r = call("POST", "/api/auth/login",
                payload={"email": email, "password": "SmokePass123"})
    token = r.get("tokens", {}).get("access") if s == 200 else None
    check("login returns JWT", s == 200 and bool(token), f"-> {s}")
    if not token:
        print("Cannot continue without a token."); return 1

    # 3. List services
    s, r = call("GET", "/api/services/", token)
    services = r.get("results", r) if isinstance(r, dict) else r
    check("list services", s == 200 and len(services) >= 8,
          f"-> {s}, {len(services)} services")
    service_id = services[0]["id"] if services else None

    # 4. Create a ticket (classifier should tag it)
    s, r = call("POST", "/api/tickets/", token, payload={
        "title": "Wi-Fi network is down in the office",
        "description": "The office wifi router is offline since this morning.",
        "service": service_id, "priority": "high"})
    ticket_id = r.get("id") if s in (200, 201) else None
    check("create ticket + auto-classify", s in (200, 201)
          and r.get("auto_category") == "Network",
          f"-> {s}, category={r.get('auto_category')}")
    if not ticket_id:
        print("Cannot continue without a ticket."); return 1

    # 5. Admin login + update ticket status
    s, r = call("POST", "/api/auth/login",
                payload={"email": "admin@nextstep.tech", "password": "Admin123!"})
    admin_token = r.get("tokens", {}).get("access") if s == 200 else None
    check("admin login", s == 200 and bool(admin_token), f"-> {s}")
    s, r = call("POST", f"/api/tickets/{ticket_id}/set_status/", admin_token,
                payload={"status": "in_progress"})
    check("admin sets ticket in_progress", s == 200
          and r.get("status") == "in_progress", f"-> {s}")

    # 6. Comment on the ticket
    s, r = call("POST", f"/api/tickets/{ticket_id}/comment/", token,
                payload={"body": "Any update on this?"})
    check("ticket comment", s in (200, 201), f"-> {s}")

    # 7. Create an appointment (future date, free slot; slot varies per run
    #    so re-running the smoke test never collides with its own booking)
    from datetime import datetime as _dt
    _slot = ["09:00", "10:00", "11:00", "13:00", "14:00", "15:00", "16:00"][
        _dt.now().second % 7]
    appt_date = (date.today() + timedelta(days=3)).isoformat()
    s, r = call("POST", "/api/appointments/", token, payload={
        "consultant": "Ayesha Khan", "service": service_id,
        "date": appt_date, "time_slot": _slot, "notes": "Smoke test booking"})
    check("create appointment", s in (200, 201), f"-> {s} {r.get('detail', '')}")
    # double-booking must be rejected
    s, r = call("POST", "/api/appointments/", token, payload={
        "consultant": "Ayesha Khan", "service": service_id,
        "date": appt_date, "time_slot": _slot})
    check("double-booking rejected", s == 400, f"-> {s}")

    # 8. Demo payment
    s, r = call("POST", "/api/payments/", token, payload={
        "service": service_id, "amount": "199.00", "method": "demo_card"})
    check("demo payment completed", s in (200, 201)
          and r.get("status") == "completed" and r.get("reference", "").startswith("DEMO-"),
          f"-> {s}, ref={r.get('reference')}")

    # 9. Chat: general room + message
    s, r = call("POST", "/api/chat/rooms/general/", token, payload={})
    room_id = r.get("id") if s == 200 else None
    check("general chat room", s == 200 and bool(room_id), f"-> {s}")
    if room_id:
        s, r = call("POST", f"/api/chat/rooms/{room_id}/send/", token,
                    payload={"message": "Hello, I need help with my ticket."})
        check("chat message sent", s in (200, 201), f"-> {s}")

    # 10. Notifications exist for the user
    s, r = call("GET", "/api/notifications/", token)
    notes = r.get("results", r) if isinstance(r, dict) else r
    check("notifications listed", s == 200 and len(notes) >= 1,
          f"-> {s}, {len(notes)} notifications")

    # 11. Knowledge base search
    s, r = call("GET", "/api/knowledge/?q=wifi", token)
    results = r.get("results", r) if isinstance(r, dict) else r
    check("knowledge search finds wifi article", s == 200 and len(results) >= 1,
          f"-> {s}, {len(results)} results")

    # 12. Dashboard stats (admin)
    s, r = call("GET", "/api/dashboard/stats", admin_token)
    check("admin dashboard stats", s == 200 and "counts" in r
          and r["counts"].get("tickets", 0) >= 1, f"-> {s}")

    # 13. Service request
    s, r = call("POST", "/api/service-requests/", token, payload={
        "service": service_id, "description": "Please set up our new office network.",
        "priority": "medium"})
    check("service request created", s in (200, 201), f"-> {s}")

    print(f"\n{len(PASSED)} passed, {len(FAILED)} failed: {FAILED}")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
