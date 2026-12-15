import { useEffect, useState } from "react";
import { pkr } from "../format";
import api, { apiError } from "../api";
import { useConfirm } from "../components/ConfirmModal";
import PageHeader from "../components/PageHeader";

export default function Admin() {
  const [tab, setTab] = useState("users");
  const [users, setUsers] = useState([]);
  const [services, setServices] = useState([]);
  const [contacts, setContacts] = useState([]);
  const [tickets, setTickets] = useState([]);
  const [msg, setMsg] = useState("");
  const [svcForm, setSvcForm] = useState({ id: null, title: "", description: "", price: "1", category: "Support" });
  const [userSearch, setUserSearch] = useState("");
  const [articles, setArticles] = useState([]);
  const [kbForm, setKbForm] = useState({ id: null, title: "", body: "", category: "General", tags: "" });
  const [error, setError] = useState("");
  const [confirm, confirmDialog] = useConfirm();

  const load = () => {
    api.get("/auth/users/?page_size=100").then((res) => setUsers(res.data.results || res.data)).catch(() => {});
    api.get("/services/").then((res) => setServices(res.data.results || res.data)).catch(() => {});
    api.get("/contact/").then((res) => setContacts(res.data.results || res.data)).catch(() => {});
    api.get("/tickets/").then((res) => setTickets(res.data.results || res.data)).catch(() => {});
    api.get("/knowledge/?page_size=100").then((res) => setArticles(res.data.results || res.data)).catch(() => {});
  };
  useEffect(load, []);

  const changeRole = async (id, role) => {
    setError("");
    try { await api.patch(`/auth/users/${id}/`, { role }); setMsg("Role updated."); load(); }
    catch (err) { setError(apiError(err, "Could not change role.")); }
  };
  const toggleActive = async (u) => {
    if (u.is_active && !(await confirm({ title: "Deactivate user?",
      message: `${u.name} will no longer be able to log in.`, confirmLabel: "Deactivate" }))) return;
    setError("");
    try {
      await api.patch(`/auth/users/${u.id}/`, { is_active: !u.is_active });
      setMsg(u.is_active ? "User deactivated." : "User activated."); load();
    } catch (err) { setError(apiError(err, "Could not update user.")); }
  };
  const saveArticle = async (e) => {
    e.preventDefault(); setError("");
    const payload = { title: kbForm.title, body: kbForm.body, category: kbForm.category, tags: kbForm.tags };
    try {
      if (kbForm.id) await api.patch(`/knowledge/${kbForm.id}/`, payload);
      else await api.post("/knowledge/", payload);
      setMsg("Knowledge article saved.");
      setKbForm({ id: null, title: "", body: "", category: "General", tags: "" }); load();
    } catch (err) { setError(apiError(err, "Could not save article.")); }
  };
  const deleteArticle = async (id) => {
    if (!(await confirm({ title: "Delete article?", message: "This knowledge article will be removed.", confirmLabel: "Delete" }))) return;
    try { await api.delete(`/knowledge/${id}/`); setMsg("Article deleted."); load(); }
    catch (err) { setError(apiError(err, "Could not delete article.")); }
  };
  const createService = async (e) => {
    e.preventDefault(); setError("");
    const payload = { title: svcForm.title, description: svcForm.description,
      price: svcForm.price, category: svcForm.category };
    try {
      if (svcForm.id) await api.patch(`/services/${svcForm.id}/`, payload);
      else await api.post("/services/", payload);
      setMsg(svcForm.id ? "Service updated." : "Service created.");
      setSvcForm({ id: null, title: "", description: "", price: "1", category: "Support" });
      load();
    } catch (err) { setError(apiError(err, "Could not save service.")); }
  };
  const deleteService = async (id) => {
    if (!(await confirm({ title: "Delete service?", message: "This service will be removed from the catalog.", confirmLabel: "Delete" }))) return;
    await api.delete(`/services/${id}/`);
    load();
  };
  const markHandled = async (id) => {
    await api.patch(`/contact/${id}/`, { handled: true });
    load();
  };

  return (
    <div className="container">
      <PageHeader title="Admin Panel" subtitle="Users, services, knowledge base and messages." crumbs={[{label:"Home",to:"/"},{label:"Admin"}]} />{confirmDialog}
      {msg && <div className="success">{msg}</div>}
      {error && <div className="error">{error}</div>}
      <div className="toolbar">
        {["users", "services", "knowledge", "tickets", "contacts"].map((t) => (
          <button key={t} className={`btn small ${tab === t ? "" : "secondary"}`} onClick={() => setTab(t)}>
            {t[0].toUpperCase() + t.slice(1)}
          </button>
        ))}
      </div>

      {tab === "users" && (
        <>
          <div className="toolbar">
            <input type="search" placeholder="Search users by name or email…" value={userSearch}
              onChange={(e) => setUserSearch(e.target.value)} className="grow" />
          </div>
          <div className="card table-wrap"><table>
            <thead><tr><th>Name</th><th>Email</th><th>Phone</th><th>Role</th><th>Status</th><th>Joined</th><th>Action</th></tr></thead>
            <tbody>{users.filter((u) => !userSearch ||
              `${u.name} ${u.email}`.toLowerCase().includes(userSearch.toLowerCase())).map((u) => (
              <tr key={u.id}><td>{u.name}</td><td>{u.email}</td><td>{u.phone || "—"}</td>
                <td><select value={u.role} onChange={(e) => changeRole(u.id, e.target.value)}>
                  <option value="user">user</option><option value="technician">technician</option><option value="admin">admin</option>
                </select></td>
                <td><span className={`pill ${u.is_active ? "completed" : "cancelled"}`}>{u.is_active ? "active" : "deactivated"}</span></td>
                <td>{new Date(u.date_joined).toLocaleDateString()}</td>
                <td><button className={`btn small ${u.is_active ? "danger" : "secondary"}`}
                  onClick={() => toggleActive(u)}>{u.is_active ? "Deactivate" : "Activate"}</button></td></tr>
            ))}</tbody>
          </table></div>
        </>
      )}

      {tab === "knowledge" && (
        <>
          <div className="card"><h3>{kbForm.id ? "Edit article" : "Add knowledge article"}</h3>
            <form onSubmit={saveArticle}>
              <div className="field"><label>Title</label>
                <input value={kbForm.title} required onChange={(e) => setKbForm({ ...kbForm, title: e.target.value })} /></div>
              <div className="field"><label>Body</label>
                <textarea value={kbForm.body} required onChange={(e) => setKbForm({ ...kbForm, body: e.target.value })} /></div>
              <div className="field"><label>Category</label>
                <input value={kbForm.category} onChange={(e) => setKbForm({ ...kbForm, category: e.target.value })} /></div>
              <div className="field"><label>Tags (comma-separated)</label>
                <input value={kbForm.tags} onChange={(e) => setKbForm({ ...kbForm, tags: e.target.value })} /></div>
              <div className="toolbar">
                <button className="btn" type="submit">{kbForm.id ? "Save article" : "Create article"}</button>
                {kbForm.id && <button className="btn secondary" type="button"
                  onClick={() => setKbForm({ id: null, title: "", body: "", category: "General", tags: "" })}>Cancel edit</button>}
              </div>
            </form>
          </div>
          {articles.map((a) => (
            <div className="card" key={a.id}>
              <strong>{a.title}</strong> <span className="muted">({a.category})</span>
              <p className="muted">{a.body.slice(0, 140)}…</p>
              <div className="toolbar">
                <button className="btn small secondary" onClick={() => setKbForm({ ...a })}>Edit</button>
                <button className="btn small danger" onClick={() => deleteArticle(a.id)}>Delete</button>
              </div>
            </div>))}
          {articles.length === 0 && <p className="muted">No knowledge articles yet.</p>}
        </>
      )}

      {tab === "services" && (
        <>
          <div className="card"><h3>{svcForm.id ? "Edit service" : "Add service"}</h3>
            <form onSubmit={createService}>
              <div className="field"><label>Title</label>
                <input value={svcForm.title} onChange={(e) => setSvcForm({ ...svcForm, title: e.target.value })} required /></div>
              <div className="field"><label>Description</label>
                <textarea value={svcForm.description} onChange={(e) => setSvcForm({ ...svcForm, description: e.target.value })} required /></div>
              <div className="field"><label>Price (PKR)</label>
                <input type="number" step="0.01" value={svcForm.price} onChange={(e) => setSvcForm({ ...svcForm, price: e.target.value })} required /></div>
              <div className="field"><label>Category</label>
                <select value={svcForm.category} onChange={(e) => setSvcForm({ ...svcForm, category: e.target.value })}>
                  {["IT Consulting", "Network", "Cloud", "Security", "Support"].map((c) => <option key={c} value={c}>{c}</option>)}
                </select></div>
              <button className="btn" type="submit">{svcForm.id ? "Save service" : "Create Service"}</button>{svcForm.id && <> <button className="btn secondary" type="button" onClick={() => setSvcForm({ id: null, title: "", description: "", price: "1", category: "Support" })}>Cancel</button></>}
            </form>
          </div>
          {services.map((s) => (
            <div className="card" key={s.id}>
              <strong>{s.title}</strong> — {s.category} — {pkr(s.price)}{" "}
              <button className="btn small secondary" onClick={() => setSvcForm({ ...s })}>Edit</button>{" "}
              <button className="btn small danger" onClick={() => deleteService(s.id)}>Delete</button>
            </div>
          ))}
        </>
      )}

      {tab === "tickets" && (
        <div className="card table-wrap"><table>
          <thead><tr><th>ID</th><th>Title</th><th>User</th><th>Status</th><th>Priority</th><th>Assigned</th></tr></thead>
          <tbody>{tickets.map((t) => (
            <tr key={t.id}><td>{t.id}</td><td><a href={`/tickets/${t.id}`}>{t.title}</a></td>
              <td>{t.user_name}</td><td><span className={`pill ${t.status}`}>{t.status}</span></td>
              <td>{t.priority}</td><td>{t.assigned_name || "—"}</td></tr>
          ))}</tbody>
        </table></div>
      )}

      {tab === "contacts" && (
        contacts.length === 0 ? <p className="muted">No contact messages.</p> : contacts.map((c) => (
          <div className="card" key={c.id}>
            <strong>{c.subject}</strong> — {c.name} ({c.email})
            <p>{c.message}</p>
            <p className="muted">{new Date(c.created_at).toLocaleString()} • {c.handled ? "Handled ✓" : "Not handled"}</p>
            {!c.handled && <button className="btn small" onClick={() => markHandled(c.id)}>Mark Handled</button>}
          </div>
        ))
      )}
    </div>
  );
}
