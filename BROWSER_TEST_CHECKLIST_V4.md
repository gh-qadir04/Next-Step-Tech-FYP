# Browser Test Checklist v4 — prove every feature once
Mark PASS/FAIL. Accounts: user@nextstep.tech/User123!,
tech@nextstep.tech/Tech123!, admin@nextstep.tech/Admin123!
Use a normal window for user, Incognito for technician where stated.

## Core features
- [ ] Kanban move: login user → Kanban → move a ticket Open → In Progress
      (drag or button) → refresh. Expected: card stays In Progress. PASS/FAIL
- [ ] Marketplace accept: login tech (Incognito) → Marketplace → submit
      proposal (price 150, days 3) on an open request → login user →
      Marketplace → Accept. Expected: others rejected, request In Progress.
- [ ] Analytics: login admin → Analytics. Expected: real charts/numbers,
      CSV export downloads. PASS/FAIL
- [ ] Audit: login admin → Audit. Expected: rows for ticket/proposal/chat
      actions, filter works, CSV downloads. PASS/FAIL
- [ ] Attachment: login user → open own ticket → upload a small .txt/.png.
      Expected: file listed, opens/downloads; .exe rejected. PASS/FAIL
- [ ] Invoice: login user → Payments → open invoice → Print view.
      Expected: printable invoice, demo payment labelled. PASS/FAIL
- [ ] Forgot password: logout → Forgot password → user@nextstep.tech.
      Expected: local reset link shown on page → set new password → login
      works. (Reset demo password back afterwards if needed.) PASS/FAIL
- [ ] Admin user management: login admin → Admin/Users → search, change a
      test user role/active. Expected: saves; cannot deactivate yourself /
      last admin. PASS/FAIL
- [ ] Service review: login user → Services → open a service → 5 stars +
      comment → Submit. Expected: review + average shown; submit again
      updates, Delete removes. PASS/FAIL

## V4 new features
- [ ] Email notification: with backend terminal visible, create a ticket /
      change status. Expected: notification email printed in backend
      terminal (console mode) or received (SMTP). Profile toggle off →
      no email. PASS/FAIL
- [ ] AI streaming: AI Assistant → ask Wi-Fi question. Expected: words
      appear gradually, green Phi-3 via Ollama badge at end, sources with
      relevance %. PASS/FAIL
- [ ] AI Stop: ask again → click Stop mid-answer. Expected: streaming
      stops, partial answer kept. PASS/FAIL
- [ ] Semantic search: after `ollama pull nomic-embed-text` +
      `embed_knowledge`, AI status shows Semantic search ready and sources
      labelled semantic. Without it: keyword fallback labelled. PASS/FAIL
- [ ] Chat presence: user window + tech Incognito both open same chat.
      Expected: Live badge, Technician online, names in chat. PASS/FAIL
- [ ] Chat typing: type in tech window. Expected: user sees
      "… is typing…". PASS/FAIL
- [ ] Chat read ticks: user sends message → ✓ sent; tech opens chat →
      user side becomes ✓✓ read without refresh. PASS/FAIL
- [ ] Chat instant: tech replies. Expected: appears on user side
      immediately (no 5-second wait). PASS/FAIL
