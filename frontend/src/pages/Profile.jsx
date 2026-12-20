import { useEffect, useState } from "react";
import PageHeader from "../components/PageHeader";
import api, { apiError } from "../api";
import { Link } from "react-router-dom";
import { useAuth } from "../AuthContext";

export default function Profile() {
  const { user, setUser } = useAuth();
  const [form, setForm] = useState({ name: "", phone: "", company: "",
    address: "", bio: "", email: "" });
  const [emailNotifications, setEmailNotifications] = useState(true);
  const [avatarFile, setAvatarFile] = useState(null);
  const [avatarPreview, setAvatarPreview] = useState("");
  const [removeAvatar, setRemoveAvatar] = useState(false);
  const [currentPassword, setCurrentPassword] = useState("");
  const [pw, setPw] = useState({ current_password: "", new_password: "" });
  const [error, setError] = useState("");
  const [notifications, setNotifications] = useState([]);
  const [msg, setMsg] = useState("");

  useEffect(() => {
    if (user) {
      setForm({ name: user.name || "", phone: user.phone || "",
        company: user.company || "", address: user.address || "",
        bio: user.bio || "", email: user.email || "" });
      setEmailNotifications(user.email_notifications !== false);
      setAvatarPreview(user.avatar_url || "");
    }
    api.get("/notifications/").then((res) => setNotifications(res.data.results || res.data)).catch(() => {});
  }, [user]);

  const initials = (form.name || user?.name || "?").split(/\s+/).slice(0, 2)
    .map((w) => w[0]?.toUpperCase()).join("") || "?";
  const emailChanged = user && form.email.trim().toLowerCase() !== user.email.toLowerCase();

  const pickAvatar = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (!file.type.startsWith("image/")) { setError("Avatar must be an image."); return; }
    if (file.size > 2 * 1024 * 1024) { setError("Avatar must be 2 MB or smaller."); return; }
    setError(""); setAvatarFile(file); setRemoveAvatar(false);
    setAvatarPreview(URL.createObjectURL(file));
  };

  const save = async (e) => {
    e.preventDefault(); setError(""); setMsg("");
    const data = new FormData();
    data.append("name", form.name);
    data.append("phone", form.phone);
    data.append("company", form.company);
    data.append("address", form.address);
    data.append("bio", form.bio);
    data.append("email_notifications", emailNotifications ? "true" : "false");
    if (emailChanged) {
      data.append("email", form.email.trim());
      data.append("current_password", currentPassword);
    }
    if (avatarFile) data.append("avatar", avatarFile);
    if (removeAvatar) data.append("avatar_remove", "true");
    try {
      const res = await api.patch("/auth/me", data,
        { headers: { "Content-Type": "multipart/form-data" } });
      setUser(res.data);
      localStorage.setItem("user", JSON.stringify(res.data));
      setAvatarFile(null); setRemoveAvatar(false); setCurrentPassword("");
      setMsg("Profile updated.");
    } catch (err) { setError(apiError(err, "Could not update profile.")); }
  };
  const changePassword = async (e) => {
    e.preventDefault(); setError("");
    try {
      const res = await api.post("/auth/change-password", pw);
      setMsg(res.data.detail); setPw({ current_password: "", new_password: "" });
    } catch (err) { setError(apiError(err, "Could not change password.")); }
  };
  const markAllRead = async () => {
    await api.post("/notifications/mark_all_read/");
    const res = await api.get("/notifications/");
    setNotifications(res.data.results || res.data);
  };
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  return (
    <div className="container">
      <PageHeader title="Profile" subtitle="Your account details, picture and preferences." />
      <p><Link className="btn small secondary" to="/network">Professional profile & connections</Link></p>
      <div className="card">
        {msg && <div className="success">{msg}</div>}
        {error && <div className="error">{error}</div>}
        <form onSubmit={save}>
          <div className="field">
            <label>Profile picture</label>
            <div className="profile-avatar-row">
              {avatarPreview && !removeAvatar
                ? <img loading="lazy" decoding="async" className="avatar avatar-large" src={avatarPreview} alt="Your profile" onError={(e)=>{e.currentTarget.style.display="none";}} />
                : <span className="avatar avatar-large" aria-hidden="true">{initials}</span>}
              <span>
                <input type="file" accept="image/png,image/jpeg,image/gif,image/webp"
                  onChange={pickAvatar} aria-label="Upload profile picture" />
                {(user?.avatar_url || avatarFile) && !removeAvatar && (
                  <button type="button" className="btn small secondary"
                    onClick={() => { setRemoveAvatar(true); setAvatarFile(null); setAvatarPreview(""); }}>
                    Remove picture</button>)}
                <span className="muted"> PNG/JPG/GIF/WebP, max 2 MB.</span>
              </span>
            </div>
          </div>
          <div className="field"><label>Full name</label>
            <input value={form.name} onChange={set("name")} required /></div>
          <div className="field"><label>Email</label>
            <input type="email" value={form.email} onChange={set("email")} required /></div>
          {emailChanged && (
            <div className="field"><label>Current password (to change email)</label>
              <input type="password" value={currentPassword} required
                onChange={(e) => setCurrentPassword(e.target.value)} /></div>)}
          <div className="field"><label>Phone</label>
            <input value={form.phone} onChange={set("phone")} placeholder="+92 ..." /></div>
          <div className="field"><label>Company</label>
            <input value={form.company} onChange={set("company")} placeholder="Your company" /></div>
          <div className="field"><label>Address</label>
            <input value={form.address} onChange={set("address")} placeholder="City, country" /></div>
          <div className="field"><label>About</label>
            <textarea value={form.bio} onChange={set("bio")} maxLength={1000}
              placeholder="A short line about you" /></div>
          <div className="field"><label>Role</label>
            <input value={user?.role || ""} disabled /></div>
          <div className="field"><label>
            <input type="checkbox" checked={emailNotifications}
              onChange={(e) => setEmailNotifications(e.target.checked)} />{" "}
            Email notifications</label></div>
          <button className="btn" type="submit">Save profile</button>
        </form>
      </div>
      <div className="card">
        <h3>Change password</h3>
        <form onSubmit={changePassword}>
          <div className="field"><label>Current password</label>
            <input type="password" value={pw.current_password} required
              onChange={(e) => setPw({ ...pw, current_password: e.target.value })} /></div>
          <div className="field"><label>New password</label>
            <input type="password" value={pw.new_password} required
              onChange={(e) => setPw({ ...pw, new_password: e.target.value })} /></div>
          <button className="btn" type="submit">Change password</button>
        </form>
      </div>
      <div className="card">
        <h3>Notifications</h3>
        <button className="btn small secondary" onClick={markAllRead}>Mark all as read</button>
        {notifications.map((n) => (
          <p key={n.id}>{n.is_read ? "✓" : "●"} <strong>[{n.type}]</strong> {n.message}
            <span className="muted"> — {new Date(n.created_at).toLocaleString()}</span></p>
        ))}
        {notifications.length === 0 && <p className="muted">No notifications.</p>}
      </div>
    </div>
  );
}
