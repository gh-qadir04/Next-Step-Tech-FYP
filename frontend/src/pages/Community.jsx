import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import PageHeader from "../components/PageHeader";
import PersonAvatar, { timeAgo } from "../components/PersonAvatar";
import api, { apiError } from "../api";
import { useAuth } from "../AuthContext";
import { toast } from "../components/Toast";

// LinkedIn-style community feed (v32): view, post, like, comment, message.
export default function Community() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [posts, setPosts] = useState([]);
  const [text, setText] = useState("");
  const [drafts, setDrafts] = useState({});
  const [openComments, setOpenComments] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [mediaFile, setMediaFile] = useState(null);
  const [mediaPreview, setMediaPreview] = useState("");
  const [youtubeUrl, setYoutubeUrl] = useState("");
  const fileRef = useRef(null);

  const pickMedia = (file) => {
    if (!file) return;
    const isImg = ["image/jpeg","image/png","image/gif","image/webp"].includes(file.type);
    const isVid = ["video/mp4","video/webm"].includes(file.type);
    if (!isImg && !isVid) { toast("Only JPG/PNG/GIF/WebP photo or MP4/WebM video.", "error"); return; }
    if (isImg && file.size > 5*1024*1024) { toast("Photo must be 5 MB or smaller.", "error"); return; }
    if (isVid && file.size > 20*1024*1024) { toast("Video must be 20 MB or smaller.", "error"); return; }
    setYoutubeUrl(""); setMediaFile(file);
    setMediaPreview(URL.createObjectURL(file));
  };
  const clearMedia = () => { setMediaFile(null); setMediaPreview(""); setYoutubeUrl("");
    if (fileRef.current) fileRef.current.value = ""; };

  const load = () => api.get("/network/feed/")
    .then((r) => { setPosts(r.data); setError(""); })
    .catch((e) => setError(apiError(e, "Could not load feed.")))
    .finally(() => setLoading(false));
  useEffect(() => { load(); }, []);

  const publish = async () => {
    if ((!text.trim() && !mediaFile && !youtubeUrl.trim()) || busy) return;
    setBusy(true);
    try {
      const form = new FormData();
      form.append("text", text.trim());
      if (mediaFile) form.append("media", mediaFile);
      if (youtubeUrl.trim()) form.append("media_url", youtubeUrl.trim());
      await api.post("/network/feed/", form, { headers: { "Content-Type": "multipart/form-data" } });
      setText(""); clearMedia(); toast("Post published."); await load(); }
    catch (e) { toast(apiError(e, "Could not publish post."), "error"); }
    finally { setBusy(false); }
  };

  const toggleLike = async (p) => {
    setPosts((ps) => ps.map((x) => x.id === p.id
      ? { ...x, liked: !x.liked, likes_count: x.likes_count + (x.liked ? -1 : 1) } : x));
    try {
      const r = await api.post(`/network/feed/${p.id}/like/`);
      setPosts((ps) => ps.map((x) => x.id === p.id ? { ...x, liked: r.data.liked, likes_count: r.data.likes_count } : x));
    } catch (e) { toast(apiError(e, "Like failed."), "error"); load(); }
  };

  const addComment = async (p) => {
    const body = (drafts[p.id] || "").trim();
    if (!body) return;
    try {
      await api.post(`/network/feed/${p.id}/comment/`, { text: body });
      setDrafts({ ...drafts, [p.id]: "" });
      setOpenComments({ ...openComments, [p.id]: true });
      toast("Comment added."); await load();
    } catch (e) { toast(apiError(e, "Comment failed."), "error"); }
  };

  const remove = async (p) => {
    if (!window.confirm("Delete this post?")) return;
    try { await api.delete(`/network/feed/${p.id}/`); toast("Post deleted."); load(); }
    catch (e) { toast(apiError(e, "Delete failed."), "error"); }
  };

  const message = async (authorId) => {
    try {
      const r = await api.post("/chat/rooms/direct/", { user_id: authorId });
      navigate(`/chat?room=${r.data.id}`);
    } catch (e) { toast(apiError(e, "Could not open chat."), "error"); }
  };

  return (
    <div className="container feed-wrap">
      <PageHeader title="Community" subtitle="Share IT tips, ask questions, connect with members." />
      {error && <div className="error" role="alert">{error} <button className="btn small secondary" onClick={load}>Retry</button></div>}

      <div className="card post-composer">
        <PersonAvatar name={user?.name} src={user?.avatar_url} size={48} />
        <div className="composer-main">
          <textarea rows={3} value={text} onChange={(e) => setText(e.target.value)}
            placeholder="Share an IT tip, question or update…" aria-label="Write a post" />
          {mediaPreview && (
            <div className="media-preview">
              {mediaFile?.type.startsWith("video")
                ? <video src={mediaPreview} controls preload="metadata" />
                : <img src={mediaPreview} alt="Selected photo preview" />}
              <button className="btn small secondary" type="button" onClick={clearMedia}>Remove</button>
            </div>)}
          <input ref={fileRef} type="file" accept="image/jpeg,image/png,image/gif,image/webp,video/mp4,video/webm"
            aria-label="Add photo or video" style={{ display: "none" }}
            onChange={(e) => pickMedia(e.target.files?.[0])} />
          <input placeholder="…or paste YouTube video link" aria-label="YouTube video link"
            value={youtubeUrl} onChange={(e) => { setYoutubeUrl(e.target.value); if (e.target.value) { setMediaFile(null); setMediaPreview(""); } }} />
          <div className="composer-actions">
            <button className="btn small secondary" type="button" onClick={() => fileRef.current?.click()}>
              📷 Photo / 🎥 Video</button>
            <span className="muted">Photo max 5 MB · Video max 20 MB</span>
            <button className="btn" disabled={(!text.trim() && !mediaFile && !youtubeUrl.trim()) || busy} onClick={publish}>
              {busy ? "Posting…" : "Post"}</button>
          </div>
        </div>
      </div>

      {loading && <p className="muted">Loading feed…</p>}
      {!loading && posts.length === 0 && !error &&
        <div className="card"><p className="muted">No posts yet. Write the first post above.</p></div>}

      {posts.map((p) => (
        <article className="card post-card" key={p.id}>
          <header className="post-head">
            <PersonAvatar name={p.author_name} src={p.author_avatar} size={52} />
            <div className="post-author">
              <strong>{p.author_name}</strong>
              <span className="muted">{p.author_headline || p.author_role} · {timeAgo(p.created_at)}</span>
            </div>
            {p.author !== user?.id &&
              <button className="btn small secondary" onClick={() => message(p.author)}>Message</button>}
            {(p.author === user?.id || user?.role === "admin") &&
              <button className="btn small secondary" onClick={() => remove(p)}>Delete</button>}
          </header>

          {p.text && <p className="post-text">{p.text}</p>}
          {p.media_type === "image" && p.media_url &&
            <img className="post-media" src={p.media_url} alt="Post photo" loading="lazy" />}
          {p.media_type === "video" && p.media_url &&
            <video className="post-media" src={p.media_url} controls preload="metadata" playsInline />}
          {p.media_type === "youtube" && p.media_url &&
            <div className="post-youtube"><iframe src={p.media_url} title="YouTube video" loading="lazy"
              allow="accelerometer; autoplay; encrypted-media; picture-in-picture" allowFullScreen /></div>}
          <p className="muted post-counts">{p.likes_count} likes · {p.comments.length} comments</p>

          <div className="post-actions">
            <button className={`post-action ${p.liked ? "liked" : ""}`} aria-pressed={p.liked}
              onClick={() => toggleLike(p)}>{p.liked ? "♥ Liked" : "♡ Like"} ({p.likes_count})</button>
            <button className="post-action" aria-expanded={!!openComments[p.id]}
              onClick={() => setOpenComments({ ...openComments, [p.id]: !openComments[p.id] })}>
              💬 Comment ({p.comments.length})</button>
          </div>

          {openComments[p.id] && (
            <div className="comment-box">
              {p.comments.length === 0 && <p className="muted">No comments yet. Be first.</p>}
              {p.comments.map((c) => (
                <div className="comment-row" key={c.id}>
                  <PersonAvatar name={c.author_name} src={c.author_avatar} size={34} />
                  <div className="comment-bubble">
                    <strong>{c.author_name}</strong> <span className="muted">{timeAgo(c.created_at)}</span>
                    <p>{c.text}</p>
                  </div>
                </div>
              ))}
              <div className="comment-form">
                <PersonAvatar name={user?.name} src={user?.avatar_url} size={34} />
                <input placeholder="Write a comment…" aria-label="Write a comment"
                  value={drafts[p.id] || ""}
                  onChange={(e) => setDrafts({ ...drafts, [p.id]: e.target.value })}
                  onKeyDown={(e) => { if (e.key === "Enter") addComment(p); }} />
                <button className="btn small" disabled={!(drafts[p.id] || "").trim()}
                  onClick={() => addComment(p)}>Comment</button>
              </div>
            </div>
          )}
        </article>
      ))}
    </div>
  );
}
