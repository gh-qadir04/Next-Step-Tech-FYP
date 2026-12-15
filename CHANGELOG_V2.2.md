# Changelog — v2.2 (simple classic styling, fully responsive, less text)

Frontend styling/text cleanup only. No backend, API, database or dependency
changes; every v2.1 feature is preserved.

## Styling
- Classic palette: deep navy + white + one blue accent; serif headings,
  plain sans body text, consistent spacing, cards, buttons, inputs, tables
  and status badges. Hero gradient removed (solid navy).

## Responsive
- Breakpoints: 1024, 860 (hamburger nav), 768, 640 and 480 px.
- Grids collapse to one column on phones; dashboard stats go 2-per-row;
  Kanban 4 → 2 → 1 columns; chat room list stacks above the conversation.
- Tables scroll sideways inside their card instead of overflowing the page.
- Forms and toolbar controls go full width on small screens; buttons and
  menu items are at least 40 px tall; no horizontal page overflow at 360 px.
- Fixed the live-chat page's fixed 280 px sidebar grid, which overflowed
  on phones.

## Text removed / shortened
- Home: long hero paragraph shortened to one line; "How it works" section
  removed; "Create Free Account" → "Register".
- AI Assistant: greeting shortened; status line no longer repeats detail +
  host; long local-Ollama footer paragraph removed. Phi-3 via Ollama /
  Offline fallback badges, sources and history kept.
- Marketplace / Kanban / Dashboard / Audit / Chat / Knowledge / Services /
  Contact: explanatory intro paragraphs removed or cut to one short line.
- Payments: demo warning shortened to one line (demo labelling kept).
- Login: demo accounts kept, wording trimmed.
- Footer: shortened to one line (author, roll number, supervisor kept).
- Empty states, errors, form labels, status/priority/SLA labels unchanged.

## Fix 2026-12-14: Live Chat blank page
Cause: useEffect(loadRooms, []) returned a Promise; React treated it as cleanup and crashed (destroy is not a function). Fixed Chat, Appointments, Payments, TicketDetail, Knowledge to useEffect(() => { load(); }, [...]). Frontend build PASS after fix (118 modules).
