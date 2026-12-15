"""V4 smoke test against a running server (daphne on :8000, seeded DB).
Usage: python smoke_test_v4.py [base_url]  — proves checklist APIs once."""
import json, sys, urllib.request
BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000") + "/api"
passed = failed = 0
def check(name, cond):
    global passed, failed
    print(("PASS " if cond else "FAIL ") + name)
    passed, failed = passed + bool(cond), failed + (not cond)
def call(method, path, token=None, data=None):
    req = urllib.request.Request(BASE + path, method=method,
        data=json.dumps(data).encode() if data is not None else None)
    req.add_header("Content-Type", "application/json")
    if token: req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=130) as r:
            body = r.read().decode()
            return r.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        try: return e.code, json.loads(body)
        except Exception: return e.code, {"raw": body}
def login(email, pw):
    s, d = call("POST", "/auth/login", data={"email": email, "password": pw})
    return (d.get("tokens") or {}).get("access") or d.get("access")
admin = login("admin@nextstep.tech", "Admin123!")
tech = login("tech@nextstep.tech", "Tech123!")
user = login("user@nextstep.tech", "User123!")
check("logins admin/tech/user", all([admin, tech, user]))
s, d = call("GET", "/dashboard/analytics", admin); check("analytics", s == 200)
s, d = call("GET", "/audit/", admin); check("audit list", s == 200)
s, d = call("GET", "/tickets/?page_size=5", admin); check("kanban tickets list", s == 200)
tickets = d.get("results", d)
if tickets:
    tid = tickets[0]["id"]
    s, d = call("POST", f"/tickets/{tid}/set_status/", tech, {"status": "in_progress"})
    check("kanban move set_status", s in (200, 201))
s, d = call("GET", "/service-requests/?open=true", tech); check("marketplace open requests", s == 200)
s, d = call("GET", "/payments/", user); check("payments list (invoice source)", s == 200)
pays = d.get("results", d)
if pays:
    s, d = call("GET", f"/payments/{pays[0]['id']}/invoice/", user)
    check("invoice", s == 200)
s, d = call("POST", "/auth/forgot-password", data={"email": "user@nextstep.tech"})
check("forgot password", s == 200)
s, d = call("GET", "/auth/users/", admin); check("admin user management list", s == 200)
s, d = call("GET", "/services/", user); services = d.get("results", d)
if services:
    sid = services[0]["id"]
    s, d = call("POST", "/reviews/", user, {"service": sid, "rating": 5, "comment": "Great service"})
    check("service review write/update", s in (200, 201))
s, d = call("POST", "/ai/chat/", user, {"message": "My wifi is slow"})
check("ai chat + sources_detail", s == 200 and "sources_detail" in d)
# streaming
req = urllib.request.Request(BASE + "/ai/chat/stream/", method="POST",
    data=json.dumps({"message": "My wifi is slow"}).encode())
req.add_header("Content-Type", "application/json")
req.add_header("Authorization", f"Bearer {user}")
with urllib.request.urlopen(req, timeout=130) as r:
    body = r.read().decode()
check("ai streaming tokens+done", '"token"' in body and '"done"' in body)
s, d = call("POST", "/chat/rooms/general/", user, {}); check("chat general room", s == 200)
if s == 200:
    s2, d2 = call("POST", f"/chat/rooms/{d['id']}/send/", user, {"message": "Smoke hello"})
    check("chat REST send fallback", s2 == 201)
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
