// Where a notification click goes (v49). New notifications carry an exact
// link from the backend (post deep-link, chat room, ticket detail...).
// Old notifications with an empty/generic link are derived from type+message
// so clicking anything always views the related item/page.
export function notificationLink(n) {
  const dest = notificationDest(n);
  const sep = dest.includes('?') ? '&' : '?';
  return `${dest}${sep}view=${Date.now()}`;
}
function notificationDest(n) {
  const link = (n?.link || "").trim();
  const msg = (n?.message || "").toLowerCase();
  const ticket = (n?.message || "").match(/ticket #(\d+)/i);
  if (ticket && (!link || link === "/tickets")) return `/tickets/${ticket[1]}`;
  if (link && link !== "/notifications") return link;
  if (msg.includes("your post") || msg.includes("commented on")) return "/community?mine=1&comments=1";
  if (msg.includes("connection") || msg.includes("endorsed") || msg.includes("recommendation")) return "/network";
  if (msg.includes("applied for")) return "/jobs";
  if (msg.includes("sent you a message")) return "/chat";
  if (msg.includes("proposal") || msg.includes("service request")) return "/marketplace";
  return { ticket: "/tickets", appointment: "/appointments", payment: "/payments",
    network: "/network", job: "/jobs", chat: "/chat",
    marketplace: "/marketplace" }[n?.type] || "/dashboard";
}
