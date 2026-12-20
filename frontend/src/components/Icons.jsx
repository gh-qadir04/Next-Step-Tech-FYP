// Inline SVG icons (stroke style, currentColor) — no emoji, no icon font.
const PATHS = {
  shield: "M12 3l7 3v5c0 5-3.5 8-7 10-3.5-2-7-5-7-10V6l7-3z M9 12l2 2 4-4",
  chat: "M4 5h16v11H9l-5 4V5z",
  spark: "M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3z M19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8L19 16z",
  card: "M3 7h18v10H3z M3 10h18 M7 15h4",
  ticket: "M4 8a2 2 0 012-2h12a2 2 0 012 2v2a2 2 0 000 4v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2a2 2 0 000-4V8z M13 6v2 M13 11v2 M13 16v2",
  calendar: "M5 5h14v15H5z M5 10h14 M8 3v4 M16 3v4",
  chart: "M4 20V10 M10 20V4 M16 20v-8 M21 20H3",
  users: "M9 11a4 4 0 100-8 4 4 0 000 8z M3 20c0-3 3-5 6-5s6 2 6 5 M16 11a4 4 0 10-2-7.5 M21 20c0-2.5-1.5-4.2-4-4.8",
  cloud: "M7 18h10a4 4 0 000-8 6 6 0 00-11.5 1.5A3.5 3.5 0 007 18z",
  network: "M12 4v4 M6 20v-4 M18 20v-4 M12 8H6v8 M12 8h6v8 M9 4h6v4H9z M3 16h6v4H3z M15 16h6v4h-6z",
  support: "M5 13a7 7 0 0114 0 M5 13v3a2 2 0 002 2h1v-7H7a2 2 0 00-2 2z M19 13v3a2 2 0 01-2 2h-1v-7h1a2 2 0 012 2z M16 18v1a3 3 0 01-3 3h-2",
  briefcase: "M4 8h16v11H4z M9 8V5h6v3 M4 13h16",
  check: "M4 12.5l5 5L20 6.5",
  clock: "M12 21a9 9 0 100-18 9 9 0 000 18z M12 7v5l3 2",
  star: "M12 3l2.7 5.6 6.1.8-4.4 4.3 1 6.1-5.4-2.9-5.4 2.9 1-6.1L3.2 9.4l6.1-.8L12 3z",
  home: "M4 11l8-7 8 7 M6 9v11h12V9",
  grid: "M4 4h7v7H4z M13 4h7v7h-7z M4 13h7v7H4z M13 13h7v7h-7z",
  book: "M5 4h13v16H5z M5 4v16 M9 8h6",
  bell: "M6 16v-5a6 6 0 0112 0v5l1.5 3h-15L6 16z M10 21a2 2 0 004 0",
  arrow: "M4 12h15 M14 6l6 6-6 6",
  wallet: "M4 7h15a1 1 0 011 1v9a1 1 0 01-1 1H4z M4 7V6a2 2 0 012-2h11 M16.5 13h.01",
  feed: "M4 5h16M4 12h16M4 19h10 M18 16l3 3-3 3",
  people: "M9 11a4 4 0 100-8 4 4 0 000 8z M3 20c0-3 3-5 6-5s6 2 6 5 M16 11a4 4 0 10-2-7.5 M21 20c0-2.5-1.5-4.2-4-4.8",
  thumbsup: "M7 11v9H4v-9h3z M7 11l4-7c1.5 0 2.5 1 2.5 2.5L13 10h6l-1.2 8.2A2 2 0 0115.8 20H7",
  comment: "M21 12a8 8 0 01-8 8H4l2-3a8 8 0 1115-5z",
  share: "M13 5l7 6-7 6v-4C7 13 4 15 3 19c0-6 3-10 10-11V5z",
  bookmark: "M6 3h12v18l-6-4-6 4V3z",
  camera: "M4 8h3l2-3h6l2 3h3v11H4V8z M12 16a3.5 3.5 0 100-7 3.5 3.5 0 000 7z",
  video: "M3 7h13v10H3z M16 10l5-3v10l-5-3",
  help: "M12 21a9 9 0 100-18 9 9 0 000 18z M9.5 9.5A2.5 2.5 0 1112 12v1 M12 17h.01",
  smile: "M12 21a9 9 0 100-18 9 9 0 000 18z M8.5 14a4.5 4.5 0 007 0 M9 9.5h.01 M15 9.5h.01",
  pin: "M12 21s-7-5.5-7-11a7 7 0 0114 0c0 5.5-7 11-7 11z M12 12.5a2.5 2.5 0 100-5 2.5 2.5 0 000 5z",
  mail: "M3 6h18v12H3z M3 7l9 6 9-6",
  phone: "M5 4h4l2 5-2.5 1.5a12 12 0 005 5L15 13l5 2v4a2 2 0 01-2 2A16 16 0 013 6a2 2 0 012-2z",
  globe: "M12 21a9 9 0 100-18 9 9 0 000 18z M3 12h18 M12 3c2.5 2.6 3.8 5.7 3.8 9S14.5 18.4 12 21c-2.5-2.6-3.8-5.7-3.8-9S9.5 5.6 12 3z",
  send: "M21 3L10 14 M21 3l-7 18-4-7-7-4 18-7z",
  plus: "M12 5v14M5 12h14",
  x: "M6 6l12 12M18 6L6 18",
  heart: "M12 20s-7-4.5-9-9a5 5 0 019-3 5 5 0 019 3c-2 4.5-9 9-9 9z",
  message: "M4 5h16v11H9l-5 4V5z",
  menu: "M4 7h16M4 12h16M4 17h16",
  search: "M11 5a6 6 0 104.2 10.2L20 20 M11 5a6 6 0 016 6",
  settings: "M12 15a3 3 0 100-6 3 3 0 000 6z M19 12a7 7 0 00-.1-1.2l2-1.6-2-3.4-2.4 1a7 7 0 00-2-1.2L14 3h-4l-.5 2.6a7 7 0 00-2 1.2l-2.4-1-2 3.4 2 1.6A7 7 0 005 12c0 .4 0 .8.1 1.2l-2 1.6 2 3.4 2.4-1a7 7 0 002 1.2L10 21h4l.5-2.6a7 7 0 002-1.2l2.4 1 2-3.4-2-1.6c.1-.4.1-.8.1-1.2z",
};

export function Icon({ name, size = 20, className = "" }) {
  return (
    <svg className={`icon ${className}`} width={size} height={size} viewBox="0 0 24 24"
      fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round"
      strokeLinejoin="round" aria-hidden="true" focusable="false">
      <path d={PATHS[name] || PATHS.check} />
    </svg>
  );
}

const CATEGORY_ICONS = {
  "IT Consulting": "briefcase", Network: "network", Cloud: "cloud",
  Security: "shield", Support: "support",
};
export function CategoryIcon({ category, size = 22 }) {
  return <Icon name={CATEGORY_ICONS[category] || "settings"} size={size} />;
}

export function BrandMark({ size = 30 }) {
  return (
    <svg className="brand-mark" width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
      <circle cx="24" cy="24" r="21" fill="none" stroke="#0B3D2E" strokeWidth="2" />
      <circle cx="24" cy="24" r="17.5" fill="none" stroke="#0DA14E" strokeWidth="1" />
      <path d="M16 33V15l16 18V15" fill="none" stroke="#0B3D2E" strokeWidth="3.4"
        strokeLinecap="round" strokeLinejoin="round" />
      <path d="M16 33h6M26 15h6" stroke="#0DA14E" strokeWidth="2.4" strokeLinecap="round" />
    </svg>
  );
}
