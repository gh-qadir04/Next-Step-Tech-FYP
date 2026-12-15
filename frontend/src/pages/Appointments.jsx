import { useEffect, useState } from "react";
import api, { apiError } from "../api";
import { useConfirm } from "../components/ConfirmModal";
import PageHeader from "../components/PageHeader";
import { SkeletonCards } from "../components/Skeleton";

export default function Appointments() {
  const [list, setList] = useState([]);
  const [services, setServices] = useState([]);
  const [slots, setSlots] = useState([]);
  const [form, setForm] = useState({ consultant: "Ahmed Raza", service: "", date: "", time_slot: "10:00", notes: "" });
  const [msg, setMsg] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [resched, setResched] = useState({});
  const [view, setView] = useState("list");
  const [monthOffset, setMonthOffset] = useState(0);
  const [confirm, confirmDialog] = useConfirm();

  const load = () => api.get("/appointments/").then((res) => setList(res.data.results || res.data)).catch(() => {}).finally(() => setLoading(false));
  useEffect(() => { load(); }, []);
  useEffect(() => {
    api.get("/services/").then((res) => setServices(res.data.results || res.data)).catch(() => {});
  }, []);

  useEffect(() => {
    if (form.consultant && form.date) {
      api.get("/appointments/availability/", { params: { consultant: form.consultant, date: form.date } })
        .then((res) => setSlots(res.data.slots)).catch(() => setSlots([]));
    }
  }, [form.consultant, form.date]);

  const book = async (e) => {
    e.preventDefault();
    setError(""); setMsg("");
    try {
      await api.post("/appointments/", { ...form, service: form.service ? Number(form.service) : null });
      setMsg("Appointment booked! Staff will confirm it — watch your notifications.");
      load();
    } catch (err) {
      setError(apiError(err, "Booking failed."));
    }
  };

  const cancel = async (a) => {
    if (!(await confirm({ title: "Cancel appointment?", message: "The time slot will become available again.", confirmLabel: "Cancel appointment" }))) return;
    try { await api.post(`/appointments/${a.id}/cancel/`); setMsg("Appointment cancelled."); load(); }
    catch (err) { setError(apiError(err, "Could not cancel.")); }
  };
  const reschedule = async (a) => {
    const r = resched[a.id] || {};
    try {
      await api.post(`/appointments/${a.id}/reschedule/`,
        { date: r.date || a.date, time_slot: r.time_slot || a.time_slot, consultant: a.consultant });
      setMsg("Appointment rescheduled. Staff will confirm it."); load();
    } catch (err) { setError(apiError(err, "Could not reschedule — that slot may be booked.")); }
  };


  const renderCalendar = () => {
    const base = new Date(); base.setDate(1); base.setMonth(base.getMonth() + monthOffset);
    const year = base.getFullYear(), month = base.getMonth();
    const firstDay = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const byDate = {};
    list.forEach((a) => { (byDate[a.date] = byDate[a.date] || []).push(a); });
    const cells = [...Array(firstDay).fill(null), ...Array.from({ length: daysInMonth }, (_, i) => i + 1)];
    const label = base.toLocaleString(undefined, { month: "long", year: "numeric" });
    return (
      <div className="card calendar-card">
        <div className="toolbar calendar-head">
          <button className="btn small secondary" onClick={() => setMonthOffset(monthOffset - 1)}>← Prev</button>
          <strong>{label}</strong>
          <button className="btn small secondary" onClick={() => setMonthOffset(0)}>Today</button>
          <button className="btn small secondary" onClick={() => setMonthOffset(monthOffset + 1)}>Next →</button>
        </div>
        <div className="calendar-grid" role="grid" aria-label={`Appointments ${label}`}>
          {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((d) => <div key={d} className="cal-dow">{d}</div>)}
          {cells.map((day, i) => {
            if (!day) return <div key={i} className="cal-cell empty" />;
            const key = `${year}-${String(month + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
            const items = byDate[key] || [];
            return (<div key={i} className={`cal-cell ${items.length ? "has" : ""}`}>
              <span className="cal-day">{day}</span>
              {items.map((a) => <span key={a.id} className={`cal-item ${a.status}`}>{a.time_slot} {a.consultant}</span>)}
            </div>);
          })}
        </div>
      </div>
    );
  };
  return (
    <div className="container">
      <PageHeader title="Appointments" subtitle="Book, reschedule or cancel a consulting session." crumbs={[{label:"Home",to:"/"},{label:"Appointments"}]} />{confirmDialog}
      <div className="card">
        <h3>Book an appointment</h3>
        {loading && <SkeletonCards count={2} />}
      {msg && <div className="success">{msg}</div>}
        {error && <div className="error">{error}</div>}
        <form onSubmit={book}>
          <div className="field"><label>Consultant</label>
            <select value={form.consultant} onChange={(e) => setForm({ ...form, consultant: e.target.value })}>
              {["Ahmed Raza", "Ayesha Khan", "Bilal Ahmed", "Sara Malik"].map((c) => (
                <option key={c} value={c}>{c}</option>))}
            </select></div>
          <div className="field"><label>Service</label>
            <select value={form.service} onChange={(e) => setForm({ ...form, service: e.target.value })}>
              <option value="">— None —</option>
              {services.map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}
            </select></div>
          <div className="field"><label>Date</label>
            <input type="date" value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} required /></div>
          <div className="field"><label>Time slot</label>
            <select value={form.time_slot} onChange={(e) => setForm({ ...form, time_slot: e.target.value })}>
              {slots.length > 0 ? slots.map((s) => (
                <option key={s.slot} value={s.slot} disabled={!s.available}>
                  {s.label}{s.available ? "" : " (booked)"}
                </option>
              )) : ["09:00", "10:00", "11:00", "13:00", "14:00", "15:00", "16:00"].map((s) => (
                <option key={s} value={s}>{s}</option>))}
            </select></div>
          <div className="field"><label>Notes</label>
            <textarea value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></div>
          <button className="btn" type="submit">Book Appointment</button>
        </form>
      </div>
      <div className="toolbar"><h3 className="grow">My appointments</h3>
        {[["list", "List"], ["calendar", "Calendar"]].map(([v, label]) => (
          <button key={v} className={`btn small ${view === v ? "" : "secondary"}`}
            aria-pressed={view === v} onClick={() => setView(v)}>{label}</button>))}
      </div>
      {view === "calendar" && renderCalendar()}
      {list.map((a) => (
        <div className="card" key={a.id}>
          <strong>{a.consultant}</strong> — {a.date} at {a.time_slot} — <span className={`pill ${a.status}`}>{a.status}</span>
          <p className="muted">{a.service_title || "No service"} • {a.notes}</p>
          {a.status !== "cancelled" && (
            <>
              <div className="toolbar">
                <input type="date" aria-label="New date"
                  value={(resched[a.id] || {}).date || a.date}
                  onChange={(e) => setResched({ ...resched, [a.id]: { ...(resched[a.id] || {}), date: e.target.value } })} />
                <select aria-label="New time slot"
                  value={(resched[a.id] || {}).time_slot || a.time_slot}
                  onChange={(e) => setResched({ ...resched, [a.id]: { ...(resched[a.id] || {}), time_slot: e.target.value } })}>
                  {["09:00","10:00","11:00","13:00","14:00","15:00","16:00"].map((s) =>
                    <option key={s} value={s}>{s}</option>)}
                </select>
                <button className="btn small secondary" onClick={() => reschedule(a)}>Reschedule</button>
                <button className="btn small danger" onClick={() => cancel(a)}>Cancel</button>
              </div>
            </>
          )}
        </div>
      ))}
      {list.length === 0 && <p className="muted">No appointments yet.</p>}
    </div>
  );
}
