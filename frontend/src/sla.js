// Human SLA countdown from the API's sla_label / sla_due_at.
export function slaText(ticket) {
  if (!ticket?.sla_due_at) return "";
  if (ticket.sla_label) return `SLA ${ticket.sla_label}`;
  return `SLA due ${new Date(ticket.sla_due_at).toLocaleString()}`;
}
