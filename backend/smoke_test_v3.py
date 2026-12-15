"""End-to-end smoke test v3 Professional. Standard library only.

Against a running dev server with seed_demo data and Ollama absent
(fallback path):  python smoke_test_v3.py [base_url]
Exits non-zero if any check fails.
"""
import json
import sys
import urllib.error
import urllib.request
import uuid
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
        with urllib.request.urlopen(req, data=data, timeout=60) as resp:
            body = resp.read().decode(errors="replace")
            try:
                return resp.status, json.loads(body) if body else {}
            except json.JSONDecodeError:
                return resp.status, {"raw": body}
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        try:
            return e.code, json.loads(body)
        except json.JSONDecodeError:
            return e.code, {"raw": body}


def check(name, ok, detail=""):
    (PASSED if ok else FAILED).append(name)
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def results(r):
    return r.get("results", r) if isinstance(r, dict) else r


def login(email, password):
    s, r = call("POST", "/api/auth/login",
                payload={"email": email, "password": password})
    return (r.get("tokens") or {}).get("access")


def main():
    print(f"Smoke test v3 against {BASE}")
    stamp = uuid.uuid4().hex[:10]
    email = f"smoke{stamp}@example.com"
    s, r = call("POST", "/api/auth/register", payload={
        "name": "Smoke Tester", "username": f"smoke{stamp}",
        "email": email, "password": "SmokePass123"})
    check("register", s in (200, 201), f"-> {s}")
    token = login(email, "SmokePass123")
    admin = login("admin@nextstep.tech", "Admin123!")
    tech = login("tech@nextstep.tech", "Tech123!")
    demo = login("user@nextstep.tech", "User123!")
    check("logins (user/admin/tech/demo)", all([token, admin, tech, demo]))
    if not token:
        return 1

    # Profile phone + change password + forgot/reset guards
    s, r = call("PATCH", "/api/auth/me", token, {"phone": "+92 300 9999999"})
    check("profile phone edit", s == 200 and r.get("phone") == "+92 300 9999999")
    s, r = call("POST", "/api/auth/forgot-password", payload={"email": "nobody@example.com"})
    check("forgot password no enumeration", s == 200 and "If that email" in r.get("detail", ""))
    s, r = call("POST", "/api/auth/reset-password",
                payload={"uid": "bad", "token": "bad", "new_password": "Whatever123!"})
    check("reset invalid token rejected", s == 400)
    s, r = call("POST", "/api/auth/change-password", token,
                {"current_password": "SmokePass123", "new_password": "SmokePass456!"})
    check("change password", s == 200)
    token = login(email, "SmokePass456!")
    check("login with new password", bool(token))

    # Core: services, ticket, AI fallback/history/feedback
    s, r = call("GET", "/api/services/", token)
    services = results(r)
    check("services list", s == 200 and len(services) >= 8, f"({len(services)})")
    s, ticket = call("POST", "/api/tickets/", token, {
        "title": "Office Wi-Fi keeps dropping",
        "description": "Wi-Fi disconnects every few minutes", "priority": "high"})
    check("ticket create + classify", s == 201 and ticket.get("auto_category") == "Network")
    tid = ticket["id"]
    s, r = call("POST", "/api/ai/chat/", token,
                {"message": "My Wi-Fi is slow, what should I check first?"})
    check("AI structured fallback", s == 200 and "Likely cause" in r.get("answer", ""))
    check("AI source relevance (no phishing)",
          "phishing" not in " ".join(r.get("articles", [])).lower())
    hid = r.get("history_id")
    s, r = call("POST", f"/api/ai/history/{hid}/feedback/", token,
                {"feedback": "helpful"})
    check("AI feedback saved", s == 200 and r.get("feedback") == "helpful")
    s, r = call("GET", "/api/ai/history/", token)
    check("AI history with feedback", bool(r) and r[0].get("feedback") == "helpful")

    # Chat ack + unread
    s, room = call("POST", "/api/chat/rooms/general/", token, {})
    room_id = room["id"]
    system = [m for m in room.get("messages", []) if m.get("is_system")]
    check("chat system acknowledgement", len(system) == 1
          and system[0]["sender_name"] == "System")
    call("POST", f"/api/chat/rooms/{room_id}/send/", token,
         {"message": "Hello, Wi-Fi help please"})
    s, room2 = call("GET", f"/api/chat/rooms/{room_id}/", token)
    check("chat ack not duplicated",
          len([m for m in room2["messages"] if m["is_system"]]) == 1)
    s, rooms = call("GET", "/api/chat/rooms/?page_size=100", tech)
    row = [x for x in results(rooms) if x["id"] == room_id]
    check("staff unread + customer/last message",
          bool(row) and row[0]["unread_count"] >= 1
          and bool(row[0]["customer_name"]) and "Wi-Fi help" in row[0]["last_message"])

    # Ticket staff flow: assign, internal note privacy, resolve, rating, CSV
    s, techs = call("GET", "/api/auth/technicians", admin)
    tech_id = results(techs)[0]["id"]
    s, r = call("POST", f"/api/tickets/{tid}/assign/", admin,
                {"technician_id": tech_id})
    check("admin assign ticket", s == 200 and r.get("assigned_to") == tech_id)
    s, r = call("POST", f"/api/tickets/{tid}/internal-notes/", tech,
                {"body": "Internal: check AP logs"})
    check("staff internal note", s == 201)
    s, r = call("GET", f"/api/tickets/{tid}/", token)
    check("customer cannot see internal notes", r.get("internal_notes") == [])
    s, r = call("GET", f"/api/tickets/{tid}/internal-notes/", token)
    check("customer internal-notes 403", s == 403)
    s, r = call("POST", f"/api/tickets/{tid}/set_status/", tech,
                {"status": "resolved"})
    check("staff resolve ticket", s == 200 and r.get("status") == "resolved")
    s, r = call("POST", f"/api/tickets/{tid}/rate/", token,
                {"score": 5, "comment": "Fixed quickly"})
    check("customer rating", s == 201 and r.get("score") == 5)
    s, r = call("GET", "/api/tickets/export-csv/", admin)
    check("tickets CSV export", s == 200 and "Office Wi-Fi" in r.get("raw", ""))
    s, r = call("GET", "/api/tickets/export-csv/", token)
    check("tickets CSV staff only", s == 403)

    # Appointments reschedule + double-book
    day = str(date.today() + timedelta(days=9))
    s, a1 = call("POST", "/api/appointments/", token, {
        "consultant": "Sara Malik", "date": day, "time_slot": "10:00"})
    s2, a2 = call("POST", "/api/appointments/", demo, {
        "consultant": "Sara Malik", "date": day, "time_slot": "11:00"})
    check("appointments booked", s == 201 and s2 == 201)
    s, r = call("POST", f"/api/appointments/{a1['id']}/reschedule/", token,
                {"date": day, "time_slot": "11:00"})
    check("reschedule double-book rejected", s == 400)
    s, r = call("POST", f"/api/appointments/{a1['id']}/reschedule/", token,
                {"date": day, "time_slot": "13:00"})
    check("reschedule ok", s == 200 and r.get("time_slot") == "13:00")
    s, r = call("POST", f"/api/appointments/{a1['id']}/cancel/", token, {})
    check("appointment cancel", s == 200 and r.get("status") == "cancelled")

    # Payments filter + invoice
    svc_id = services[0]["id"]
    s, pay = call("POST", "/api/payments/", token,
                  {"service": svc_id, "amount": "149.00", "method": "demo_card"})
    check("demo payment", s == 201 and pay.get("status") == "completed")
    s, rows = call("GET", "/api/payments/?status=completed", token)
    check("payment status filter",
          s == 200 and all(p["status"] == "completed" for p in results(rows)))
    s, inv = call("GET", f"/api/payments/{pay['id']}/invoice/", token)
    check("invoice data", s == 200 and inv.get("demo") is True
          and inv.get("reference") == pay["reference"])

    # Marketplace proposal accept (seeded demo request owned by demo user)
    s, reqs = call("GET", "/api/service-requests/?open=true&page_size=100", tech)
    open_reqs = results(reqs)
    check("marketplace open requests", s == 200 and len(open_reqs) >= 1)
    if open_reqs:
        s, prop = call("POST", "/api/proposals/", tech, {
            "service_request": open_reqs[0]["id"], "price": "199.00",
            "estimated_days": 2, "message": "Smoke proposal"})
        check("proposal create", s in (200, 201), f"-> {s}")

    # Admin: user guard, KB CRUD, audit/analytics CSV
    s, me = call("GET", "/api/auth/me", admin)
    s, r = call("PATCH", f"/api/auth/users/{me['id']}/", admin,
                {"is_active": False})
    check("admin cannot deactivate self", s == 400)
    s, users = call("GET", "/api/auth/users/?search=Smoke", admin)
    check("admin user search", s == 200 and len(results(users)) >= 1)
    s, art = call("POST", "/api/knowledge/", admin, {
        "title": f"Smoke article {stamp}", "body": "Smoke body",
        "category": "General", "tags": "smoke"})
    check("KB create (admin)", s == 201)
    if s == 201:
        s, r = call("PATCH", f"/api/knowledge/{art['id']}/", admin,
                    {"title": f"Smoke article {stamp} edited"})
        check("KB edit", s == 200 and "edited" in r.get("title", ""))
        s, r = call("DELETE", f"/api/knowledge/{art['id']}/", admin)
        check("KB delete", s == 204)
    s, r = call("POST", "/api/knowledge/", token,
                {"title": "Nope", "body": "x"})
    check("KB write admin only", s == 403)
    s, r = call("GET", "/api/audit/?action=ticket", admin)
    check("audit filter", s == 200 and isinstance(r, list))
    s, r = call("GET", "/api/audit/export.csv", admin)
    check("audit CSV", s == 200 and "created_at,actor,action" in r.get("raw", ""))
    s, r = call("GET", "/api/dashboard/analytics/export.csv", admin)
    check("analytics CSV", s == 200 and "tickets_by_status" in r.get("raw", ""))
    s, r = call("GET", "/api/dashboard/analytics", admin)
    check("analytics JSON", s == 200 and "revenue_total" in r)
    s, r = call("GET", "/api/dashboard/summary", token)
    check("role dashboard summary", s == 200 and r.get("role") == "user")

    print(f"\n{len(PASSED)} passed, {len(FAILED)} failed: {FAILED}")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
