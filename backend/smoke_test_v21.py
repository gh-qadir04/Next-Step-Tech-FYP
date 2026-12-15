"""End-to-end smoke test v2.1 for the Next Step Tech Services Platform.

Covers v1 + v2 core plus v2.1: structured AI answers, KB source relevance,
saved AI history, role dashboard summary, ticket attachments (+permission
denial), ticket search/filter/sort, richer seed counts, and SLA-overdue
notification dedupe. Standard library only, against the live dev server:
    python smoke_test_v21.py [base_url]
Exits non-zero if any check fails.
"""
import json
import sys
import urllib.error
import urllib.request
import uuid
from datetime import date, datetime, timedelta

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8000"
PASSED, FAILED = [], []


def call(method, path, token=None, payload=None, raw=None, content_type=None):
    req = urllib.request.Request(BASE + path, method=method)
    req.add_header("Content-Type", content_type or "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    data = raw if raw is not None else (
        json.dumps(payload).encode() if payload is not None else None)
    try:
        with urllib.request.urlopen(req, data=data, timeout=30) as resp:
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


def upload(path, token, filename, content):
    boundary = "----nst" + uuid.uuid4().hex
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
            f"filename=\"{filename}\"\r\nContent-Type: text/plain\r\n\r\n"
            ).encode() + content + f"\r\n--{boundary}--\r\n".encode()
    return call("POST", path, token, raw=body,
                content_type=f"multipart/form-data; boundary={boundary}")


def check(name, ok, detail=""):
    (PASSED if ok else FAILED).append(name)
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")


def results(r):
    return r.get("results", r) if isinstance(r, dict) else r


def login(email, password):
    s, r = call("POST", "/api/auth/login", payload={"email": email, "password": password})
    return (r.get("tokens") or {}).get("access")


def main():
    print(f"Smoke test v2.1 against {BASE}")
    stamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
    email = f"smoke{stamp}@example.com"
    s, r = call("POST", "/api/auth/register", payload={
        "name": "Smoke Tester", "username": f"smoke{stamp}",
        "email": email, "password": "SmokePass123"})
    check("register user", s in (200, 201), f"-> {s}")
    token = login(email, "SmokePass123")
    check("login returns JWT", bool(token))
    if not token:
        print("Cannot continue without a token."); return 1
    admin_token = login("admin@nextstep.tech", "Admin123!")
    tech_token = login("tech@nextstep.tech", "Tech123!")
    check("admin + technician login", bool(admin_token and tech_token))

    s, r = call("GET", "/api/services/", token)
    services = results(r)
    check("list services", s == 200 and len(services) >= 8, f"-> {len(services)}")
    service_id = services[0]["id"] if services else None

    s, r = call("POST", "/api/tickets/", token, payload={
        "title": "Wi-Fi network is down in the office",
        "description": "The office wifi router is offline since this morning.",
        "service": service_id, "priority": "high"})
    ticket_id = r.get("id")
    check("create ticket + auto-classify + SLA label",
          s in (200, 201) and r.get("auto_category") == "Network"
          and bool(r.get("sla_due_at")) and str(r.get("sla_label", "")).startswith("due in"),
          f"-> {s}, {r.get('auto_category')}, sla={r.get('sla_label')}")
    if not ticket_id:
        print("Cannot continue without a ticket."); return 1

    s, r = call("POST", f"/api/tickets/{ticket_id}/set_status/", admin_token,
                payload={"status": "in_progress"})
    check("admin sets ticket in_progress", s == 200 and r.get("status") == "in_progress")
    s, r = call("POST", f"/api/tickets/{ticket_id}/comment/", token,
                payload={"body": "Any update on this?"})
    check("ticket comment", s in (200, 201))

    slot = ["09:00", "10:00", "11:00", "13:00", "14:00", "15:00", "16:00"][datetime.now().second % 7]
    appt = {"consultant": "Ayesha Khan", "service": service_id,
            "date": (date.today() + timedelta(days=3 + datetime.now().minute % 20)).isoformat(), "time_slot": slot}
    s, r = call("POST", "/api/appointments/", token, payload=appt)
    check("create appointment", s in (200, 201), f"-> {s}")
    s, r = call("POST", "/api/appointments/", token, payload=appt)
    check("double-booking rejected", s == 400)

    s, r = call("POST", "/api/payments/", token, payload={
        "service": service_id, "amount": "199.00", "method": "demo_card"})
    check("demo payment completed", s in (200, 201) and r.get("status") == "completed")

    s, r = call("POST", "/api/chat/rooms/general/", token, payload={})
    room_id = r.get("id") if s == 200 else None
    if room_id:
        s, r = call("POST", f"/api/chat/rooms/{room_id}/send/", token,
                    payload={"message": "Hello, I need help with my ticket."})
    check("chat room + message", bool(room_id) and s in (200, 201))

    s, r = call("GET", "/api/knowledge/?q=wifi", token)
    check("knowledge search", s == 200 and len(results(r)) >= 1)
    s, r = call("GET", "/api/dashboard/stats", admin_token)
    check("admin dashboard stats", s == 200 and r.get("counts", {}).get("tickets", 0) >= 1)

    # --- AI v2.1: status, structured answer, relevance, history ---
    s, r = call("GET", "/api/ai/status/", token)
    check("ai status", s == 200 and "reachable" in r, f"reachable={r.get('reachable')}")
    question = "My Wi-Fi is slow, what should I check first?"
    s, r = call("POST", "/api/ai/chat/", token, payload={"message": question})
    answer = r.get("answer") or ""
    check("ai chat structured answer", s == 200
          and "Likely cause" in answer and "Checks to try" in answer
          and "When to open a ticket" in answer
          and r.get("source") in ("ollama-phi3", "fallback-kb"),
          f"-> source={r.get('source')}")
    articles = r.get("articles") or []
    check("ai sources relevance (no phishing for Wi-Fi)",
          any("WiFi is slow" in a for a in articles)
          and not any("phishing" in a.lower() for a in articles),
          f"-> {articles}")
    s, r = call("GET", "/api/ai/history/", token)
    history = r if isinstance(r, list) else results(r)
    check("ai history saved + listed (own only)",
          s == 200 and any(h.get("question") == question for h in history),
          f"-> {len(history)} rows")
    s, r = call("POST", "/api/ai/ticket-suggest/", token, payload={
        "title": "Office Wi-Fi keeps dropping",
        "description": "The wifi router disconnects every hour."})
    check("ai ticket-suggest", s == 200 and bool(r.get("category")) and bool(r.get("steps")),
          f"-> {r.get('category')}/{r.get('priority')} via {r.get('source')}")

    # --- Role dashboard summary ---
    for name, tok, key in [("user", token, "my_tickets"),
                           ("technician", tech_token, "assigned_to_me"),
                           ("admin", admin_token, "overdue_tickets")]:
        s, r = call("GET", "/api/dashboard/summary", tok)
        check(f"dashboard summary ({name})",
              s == 200 and r.get("role") == name and key in r.get("cards", {}),
              f"-> cards={list(r.get('cards', {}))[:4]}")

    # --- Attachments: upload, list, download, validation, permission ---
    s, r = upload(f"/api/tickets/{ticket_id}/attachments/", token,
                  "error-log.txt", b"Router error log line 1\n")
    att_url = r.get("file_url") or ""
    check("attachment upload", s == 201 and r.get("original_name") == "error-log.txt",
          f"-> {s} {att_url}")
    s, r = call("GET", f"/api/tickets/{ticket_id}/attachments/", token)
    check("attachment list", s == 200 and len(r) >= 1)
    if att_url:
        path = att_url[att_url.find("/media/"):] if "/media/" in att_url else att_url
        s, r = call("GET", path, token)
        check("attachment download via media URL",
              s == 200 and "Router error log" in str(r.get("raw", "")), f"-> {s}")
    s, r = upload(f"/api/tickets/{ticket_id}/attachments/", token,
                  "evil.exe", b"MZ")
    check("attachment type rejected", s == 400, f"-> {s}")
    other_email = f"other{stamp}@example.com"
    call("POST", "/api/auth/register", payload={
        "name": "Other User", "username": f"other{stamp}",
        "email": other_email, "password": "OtherPass123"})
    other_token = login(other_email, "OtherPass123")
    s, r = call("GET", f"/api/tickets/{ticket_id}/", other_token)
    check("other user cannot see ticket", s in (403, 404), f"-> {s}")
    s, r = upload(f"/api/tickets/{ticket_id}/attachments/", other_token,
                  "sneaky.txt", b"nope")
    check("other user cannot upload attachment", s in (403, 404), f"-> {s}")
    s, r = call("GET", "/api/ai/history/", other_token)
    check("other user AI history is separate", s == 200 and r == [], f"-> {r}")

    # --- Search / filter / sort (admin sees seeded data) ---
    s, r = call("GET", "/api/tickets/?search=VPN&page_size=100", admin_token)
    rows = results(r)
    check("ticket search", s == 200 and rows
          and all("vpn" in (t["title"] + t["description"]).lower() for t in rows),
          f"-> {len(rows)} rows")
    s, r = call("GET", "/api/tickets/?category=Network&page_size=100", admin_token)
    rows = results(r)
    check("ticket category filter", s == 200 and rows
          and all(t["auto_category"] == "Network" for t in rows), f"-> {len(rows)}")
    s, r = call("GET", "/api/tickets/?status=open&priority=critical&page_size=100", admin_token)
    rows = results(r)
    check("ticket status+priority filter", s == 200
          and all(t["status"] == "open" and t["priority"] == "critical" for t in rows),
          f"-> {len(rows)}")
    s, r = call("GET", "/api/tickets/?ordering=-priority&page_size=100", admin_token)
    rows = results(r)
    rank = {"low": 0, "medium": 1, "high": 2, "critical": 3}
    ranks = [rank[t["priority"]] for t in rows]
    check("ticket sort by priority desc", ranks == sorted(ranks, reverse=True))
    s, r = call("GET", "/api/tickets/?ordering=sla_due_at&page_size=100", admin_token)
    rows = [t for t in results(r) if t.get("sla_due_at")]
    dues = [t["sla_due_at"] for t in rows]
    check("ticket sort by SLA due", dues == sorted(dues))

    # --- Seed richness ---
    s, r = call("GET", "/api/tickets/?page_size=100", admin_token)
    rows = results(r)
    statuses = {t["status"] for t in rows}
    check("seed richness: tickets all Kanban columns",
          len(rows) >= 10 and statuses >= {"open", "in_progress", "resolved", "closed"},
          f"-> {len(rows)} tickets, {sorted(statuses)}")
    s, r = call("GET", "/api/proposals/?page_size=100", admin_token)
    check("seed richness: proposals", len(results(r)) >= 4, f"-> {len(results(r))}")
    s, r = call("GET", "/api/payments/?page_size=100", admin_token)
    check("seed richness: payments", len(results(r)) >= 5, f"-> {len(results(r))}")

    # --- Overdue notification dedupe (seeded overdue ticket, owner client2) ---
    client2_token = login("client2@nextstep.tech", "User123!")
    call("GET", "/api/tickets/?page_size=100", client2_token)
    call("GET", "/api/tickets/?page_size=100", client2_token)
    s, r = call("GET", "/api/notifications/?page_size=100", client2_token)
    overdue_notes = [n for n in results(r)
                     if n["message"].startswith("SLA overdue:") and not n["is_read"]]
    per_ticket = {}
    for n in overdue_notes:
        key = n["message"].split("'")[0]
        per_ticket[key] = per_ticket.get(key, 0) + 1
    check("overdue notification dedupe (1 unread/ticket/day)",
          bool(overdue_notes) and all(v == 1 for v in per_ticket.values()),
          f"-> {len(overdue_notes)} unread overdue")

    # --- Marketplace + analytics + audit (v2 core) ---
    s, r = call("POST", "/api/service-requests/", token, payload={
        "service": service_id, "description": "Marketplace smoke v2.1 request.",
        "priority": "high"})
    sr_id = r.get("id")
    s, r = call("POST", "/api/proposals/", tech_token, payload={
        "service_request": sr_id, "price": "299.00", "estimated_days": 2,
        "message": "Can do it in 2 days."})
    proposal_id = r.get("id")
    check("proposal created", s in (200, 201) and bool(proposal_id))
    s, r = call("POST", "/api/proposals/", admin_token, payload={
        "service_request": sr_id, "price": "399.00", "estimated_days": 4,
        "message": "Admin alternative."})
    admin_proposal_id = r.get("id")
    s, r = call("POST", f"/api/proposals/{proposal_id}/accept/", token, payload={})
    check("owner accepts proposal", s == 200 and r.get("status") == "accepted")
    if admin_proposal_id:
        s, r = call("GET", "/api/proposals/?page_size=100", admin_token)
        other = [p for p in results(r) if p.get("id") == admin_proposal_id]
        check("other proposals rejected on accept",
              bool(other) and other[0].get("status") == "rejected")
    s, r = call("GET", "/api/dashboard/analytics", admin_token)
    check("admin analytics", s == 200 and "tickets_by_category" in r)
    s, r = call("GET", "/api/audit/", admin_token)
    entries = results(r)
    actions = {e.get("action") for e in entries}
    check("audit log entries", s == 200 and "proposal.accept" in actions
          and "ticket.attachment" in actions, f"-> {sorted(actions)[:6]}")

    print(f"\n{len(PASSED)} passed, {len(FAILED)} failed: {FAILED}")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
