import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import PersonAvatar, { TimeLabel } from "../components/PersonAvatar";
import api, { apiError } from "../api";
import { useAuth } from "../AuthContext";
import { toast } from "../components/Toast";
import { Icon } from "../components/Icons";

const EMOJIS = ["😊","👍","🎉","💡","🔧","💻","🚀","❤️","👏","🤔"];
const REACTIONS=[["like","Like","👍","#1877f2"],["celebrate","Celebrate","🎉","#f5b921"],["support","Love","❤️","#e0245e"],["insightful","Insightful","💡","#f59e0b"]];
const renderText = (t, onTag) => (t || "").split(/(#\w+)/g).map((w, i) =>
  w.startsWith("#") ? <button type="button" className="hashtag" key={i} onClick={() => onTag && onTag(w.slice(1))} title={`See posts with ${w}`}>{w}</button> : w);

// v35 Community: For You/Following tabs, composer, right profile card (no stories).
export default function Community() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const targetPostId = Number(searchParams.get("post")) || null;
  const [highlightId, setHighlightId] = useState(null);
  const [posts, setPosts] = useState([]);
  const [people, setPeople] = useState([]);
  const [connections, setConnections] = useState([]);
  const [filter, setFilter] = useState("foryou"); // foryou | following | saved
  const [tag, setTag] = useState("");
  const [reactOpen, setReactOpen] = useState(null);
  const [chatUnread, setChatUnread] = useState(0);
  const [me, setMe] = useState(null);
  const [modal, setModal] = useState(false);
  const [text, setText] = useState("");
  const [location, setLocation] = useState("");
  const [showLocation, setShowLocation] = useState(false);
  const [showEmoji, setShowEmoji] = useState(false);
  const [drafts, setDrafts] = useState({});
  const [openComments, setOpenComments] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [mediaFile, setMediaFile] = useState(null);
  const [mediaPreview, setMediaPreview] = useState("");
  const [youtubeUrl, setYoutubeUrl] = useState("");
  const fileRef = useRef(null);
  const centerRef = useRef(null);

  const load = (f = filter, tg = tag) => api.get(`/network/feed/${tg ? `?tag=${encodeURIComponent(tg)}` : f === "saved" ? "?saved=true" : f === "following" ? "?following=true" : ""}`)
    .then((r) => { setPosts(r.data); setError(""); })
    .catch((e) => setError(apiError(e, "Could not load feed.")))
    .finally(() => setLoading(false));
  const loadSide = () => {
    api.get("/network/people/").then((r) => setPeople(r.data)).catch(() => {});
    api.get("/network/connections/").then((r) => setConnections(r.data)).catch(() => {});
    api.get("/network/me/profile/").then((r) => setMe(r.data)).catch(() => {});
    api.get("/chat/rooms/").then((r) => setChatUnread((r.data.results || r.data).reduce((n, x) => n + (x.unread_count || 0), 0))).catch(() => {});
  };
  useEffect(() => { load("foryou"); loadSide(); }, []);
  // Notification deep-link: scroll center feed container explicitly
  const viewTick = searchParams.get("view") || "";
  const mineOnly = searchParams.get("mine") === "1";
  useEffect(() => {
    if (loading) return;
    let id = targetPostId;
    if (!id && mineOnly) {
      const own = posts.find((x) => x.author === user?.id);
      if (own) id = own.id;
    }
    if (!id) return;
    if (!posts.some((x) => x.id === id)) {
      if (targetPostId) api.get(`/network/feed/${id}/`)
        .then((r) => setPosts((ps) => [r.data, ...ps.filter((x) => x.id !== r.data.id)]))
        .catch(() => toast("That post is no longer available.", "error"));
      return;
    }
    setOpenComments((o) => ({ ...o, [id]: true }));
    setHighlightId(id);
    const scroll = () => {
      const el = document.getElementById(`post-${id}`);
      const box = centerRef.current;
      if (el && box && box.scrollHeight > box.clientHeight) {
        box.scrollTo({ top: Math.max(0, el.offsetTop - box.offsetTop - 12), behavior: "smooth" });
      } else if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
    };
    const t1 = setTimeout(scroll, 60);
    const t2 = setTimeout(scroll, 450);
    const timer = setTimeout(() => setHighlightId(null), 5000);
    return () => { clearTimeout(t1); clearTimeout(t2); clearTimeout(timer); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [targetPostId, mineOnly, viewTick, loading, posts.length]);
  const switchFilter = (f) => { setFilter(f); setTag(""); setLoading(true); load(f, ""); };
  const filterTag = (tg) => { setTag(tg); setLoading(true); load(filter, tg); };

  const pickMedia = (file) => {
    if (!file) return;
    const isImg = ["image/jpeg","image/png","image/gif","image/webp"].includes(file.type);
    const isVid = ["video/mp4","video/webm"].includes(file.type);
    if (!isImg && !isVid) { toast("Only JPG/PNG/GIF/WebP photo or MP4/WebM video.", "error"); return; }
    if (isImg && file.size > 5*1024*1024) { toast("Photo must be 5 MB or smaller.", "error"); return; }
    if (isVid && file.size > 20*1024*1024) { toast("Video must be 20 MB or smaller.", "error"); return; }
    setYoutubeUrl(""); setMediaFile(file); setMediaPreview(URL.createObjectURL(file));
  };
  const clearMedia = () => { setMediaFile(null); setMediaPreview(""); setYoutubeUrl("");
    if (fileRef.current) fileRef.current.value = ""; };

  const publish = async () => {
    if ((!text.trim() && !mediaFile && !youtubeUrl.trim()) || busy) return;
    setBusy(true);
    try {
      const form = new FormData();
      form.append("text", text.trim());
      if (location.trim()) form.append("location", location.trim());
      if (mediaFile) form.append("media", mediaFile);
      if (youtubeUrl.trim()) form.append("media_url", youtubeUrl.trim());
      await api.post("/network/feed/", form, { headers: { "Content-Type": "multipart/form-data" } });
      setText(""); setLocation(""); clearMedia(); setModal(false);
      toast("Post published."); switchFilter("foryou"); loadSide();
    } catch (e) { toast(apiError(e, "Could not publish post."), "error"); }
    finally { setBusy(false); }
  };

  const toggleLike = async (p) => {
    setPosts((ps) => ps.map((x) => x.id === p.id
      ? { ...x, liked: !x.liked, likes_count: x.likes_count + (x.liked ? -1 : 1) } : x));
    try {
      const r = await api.post(`/network/feed/${p.id}/like/`);
      setPosts((ps) => ps.map((x) => x.id === p.id ? { ...x, liked: r.data.liked, likes_count: r.data.likes_count, my_reaction: r.data.my_reaction, reactions: r.data.reactions } : x));
    } catch (e) { toast(apiError(e, "Like failed."), "error"); load(); }
  };
  const react = async (p, reaction) => {
    setReactOpen(null);
    try {
      const r = await api.post(`/network/feed/${p.id}/react/`, { reaction });
      setPosts((ps) => ps.map((x) => x.id === p.id ? { ...x, my_reaction: r.data.my_reaction, liked: r.data.liked, likes_count: r.data.likes_count, reactions: r.data.reactions } : x));
    } catch (e) { toast(apiError(e, "Reaction failed."), "error"); }
  };
  const repost = async (p) => {
    try {
      const r = await api.post(`/network/feed/${p.id}/repost/`, {});
      toast("Reposted to your feed.");
      setPosts((ps) => ps.map((x) => x.id === p.id ? { ...x, reposts_count: r.data.reposts_count } : x));
      loadSide();
    } catch (e) { toast(apiError(e, "Repost failed."), "error"); }
  };
  const toggleSave = async (p) => {
    try {
      const r = await api.post(`/network/feed/${p.id}/save/`);
      toast(r.data.saved ? "Post saved." : "Removed from saved.");
      if (filter === "saved" && !r.data.saved) setPosts((ps) => ps.filter((x) => x.id !== p.id));
      else setPosts((ps) => ps.map((x) => x.id === p.id ? { ...x, saved: r.data.saved, saves_count: r.data.saves_count } : x));
    } catch (e) { toast(apiError(e, "Save failed."), "error"); }
  };
  const share = async (p) => {
    const url = `${window.location.origin}/community?post=${p.id}`;
    try { if (navigator.share) await navigator.share({ title: "Next Step Tech post", text: p.text?.slice(0, 120), url });
      else { await navigator.clipboard.writeText(url); toast("Link copied to share."); } }
    catch { /* user cancelled share sheet */ return; }
    try {
      const r = await api.post(`/network/feed/${p.id}/share/`);
      setPosts((ps) => ps.map((x) => x.id === p.id ? { ...x, shares_count: r.data.shares_count } : x));
    } catch { /* count is best-effort */ }
  };
  const addComment = async (p) => {
    const body = (drafts[p.id] || "").trim();
    if (!body) return;
    try {
      await api.post(`/network/feed/${p.id}/comment/`, { text: body });
      setDrafts({ ...drafts, [p.id]: "" }); setOpenComments({ ...openComments, [p.id]: true });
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
  const connect = async (person) => {
    try {
      await api.post(`/network/connect/${person.id}/`);
      toast(`Connection request sent to ${person.name}.`); loadSide();
    } catch (e) { toast(apiError(e, "Connect failed."), "error"); }
  };

  const accepted = connections.filter((c) => c.status === "accepted");
  const pending = connections.filter((c) => c.status === "pending");
  const suggestions = people.filter((p) => p.status === "none").slice(0, 3);

  return (
    <div className="container community-layout">
      {/* Left sidebar */}
      <aside className="community-left" aria-label="Community menu">
        <nav className="side-menu">
          <button className={filter === "foryou" ? "active" : ""} onClick={() => switchFilter("foryou")}><Icon name="feed" size={18} /> Feed</button>
          <Link to="/chat"><Icon name="message" size={18} /> Messaging {chatUnread > 0 && <span className="side-badge">{chatUnread}</span>}</Link>
          <Link to="/network"><Icon name="people" size={18} /> People</Link>
          <Link to="/network"><Icon name="people" size={18} /> Friends / Connections {pending.length > 0 && <span className="side-badge">{pending.length}</span>}</Link>
          <Link to="/jobs"><Icon name="briefcase" size={18} /> Jobs &amp; Internships</Link>
          <button className={filter === "saved" ? "active" : ""} onClick={() => switchFilter("saved")}><Icon name="bookmark" size={18} /> Saved posts</button>
          <Link to="/settings"><Icon name="settings" size={18} /> Settings</Link>
          <Link to="/help"><Icon name="help" size={18} /> Help &amp; Support</Link>
        </nav>
        <button className="btn add-post-btn" onClick={() => setModal(true)}>Add New Post <Icon name="plus" size={18} /></button>
      </aside>

      {/* Center feed */}
      <main className="community-center" ref={centerRef}>

        <div className="feed-tabs" role="tablist" aria-label="Feed tabs">
          <button role="tab" aria-selected={filter === "foryou"}
            className={filter === "foryou" ? "active" : ""} onClick={() => switchFilter("foryou")}>For You</button>
          <button role="tab" aria-selected={filter === "following"}
            className={filter === "following" ? "active" : ""} onClick={() => switchFilter("following")}>Following</button>
        </div>
        <div className="card composer-teaser">
          <PersonAvatar name={user?.name} src={user?.avatar_url} size={46} />
          <button className="teaser-input" onClick={() => setModal(true)}>What's on your mind right now?</button>
          <button className="composer-icon" aria-label="Add emoji" title="Emoji"
            onClick={() => { setShowEmoji(true); setModal(true); }}><Icon name="smile" size={20} /></button>
          <button className="btn small composer-post" onClick={() => setModal(true)}>Post <Icon name="send" size={15} /></button>
        </div>

        {tag && <div className="tag-chip">Posts with <strong>#{tag}</strong>
          <button type="button" aria-label="Clear hashtag filter" onClick={() => { setTag(""); setLoading(true); load(filter, ""); }}>× Clear</button></div>}
        {error && <div className="error" role="alert">{error} <button className="btn small secondary" onClick={() => load()}>Retry</button></div>}
        {loading && <p className="muted">Loading feed…</p>}
        {!loading && posts.length === 0 && !error &&
          <div className="card"><p className="muted">{filter === "saved" ? "No saved posts yet. Tap Save on any post."
              : filter === "following" ? "No posts from your connections yet. Connect with people to see their posts here."
              : "No posts yet. Add the first post."}</p></div>}

        {posts.map((p) => (
          <article className={`card post-card ${highlightId === p.id ? "highlighted" : ""}`} id={`post-${p.id}`} key={p.id}>
            <header className="post-head">
              <PersonAvatar name={p.author_name} src={p.author_avatar} size={52} />
              <div className="post-author">
                <strong>{p.author_name}</strong>
                <span className="muted">{p.author_headline || p.author_role} · <TimeLabel iso={p.created_at} />{p.location ? ` · ${p.location}` : ""}</span>
              </div>
              {p.author !== user?.id &&
                <button className="btn small secondary" onClick={() => message(p.author)}><Icon name="message" size={15} /> Message</button>}
              {(p.author === user?.id || user?.role === "admin") &&
                <button className="btn small secondary" onClick={() => remove(p)}>Delete</button>}
            </header>

            {p.repost_of_detail && <p className="repost-note"><Icon name="share" size={14} /> {p.author_name} reposted</p>}
            {p.text && <p className="post-text">{renderText(p.text, filterTag)}</p>}
            {p.repost_of_detail && (
              <div className="repost-card">
                <strong>{p.repost_of_detail.author_name}</strong>
                <span className="muted"> · <TimeLabel iso={p.repost_of_detail.created_at} /></span>
                {p.repost_of_detail.text && <p className="post-text">{renderText(p.repost_of_detail.text, filterTag)}</p>}
                {p.repost_of_detail.media_type === "image" && p.repost_of_detail.media_url &&
                  <img className="post-media" src={p.repost_of_detail.media_url} alt="Reposted photo" loading="lazy" decoding="async" />}
                {p.repost_of_detail.media_type === "youtube" && p.repost_of_detail.media_url &&
                  <div className="post-youtube"><iframe src={p.repost_of_detail.media_url} title="Reposted YouTube video" loading="lazy" allowFullScreen /></div>}
              </div>)}
            {p.media_type === "image" && p.media_url &&
              <img className="post-media" src={p.media_url} alt="Post photo" loading="lazy" decoding="async" />}
            {p.media_type === "video" && p.media_url &&
              <video className="post-media" src={p.media_url} controls preload="metadata" playsInline />}
            {p.media_type === "youtube" && p.media_url &&
              <div className="post-youtube"><iframe src={p.media_url} title="YouTube video" loading="lazy" decoding="async"
                allow="accelerometer; autoplay; encrypted-media; picture-in-picture" allowFullScreen /></div>}

            <div className="post-stats muted">
              <span title={REACTIONS.map(([k,label]) => `${label}: ${(p.reactions||{})[k]||0}`).join(" · ")}>
                <Icon name="thumbsup" size={16} /> {p.likes_count} Reactions
                {REACTIONS.filter(([k]) => (p.reactions||{})[k]).map(([k,label]) =>
                  <em key={k} className="reaction-count" title={label}> {(REACTIONS.find(([x]) => x === k) || [])[2]} {(p.reactions||{})[k]}</em>)}
              </span>
              <span><Icon name="share" size={16} /> {p.reposts_count || 0} Reposts</span>
              <span><Icon name="comment" size={16} /> {p.comments.length} Comments</span>
              <span><Icon name="share" size={16} /> {p.shares_count || 0} Share</span>
              <span><Icon name="bookmark" size={16} /> {p.saves_count || 0} Saved</span>
              <span title="Post views">👁 {p.views_count || 0} Views</span>
            </div>
            <div className="post-actions">
              <span className="reaction-wrap" onMouseEnter={() => setReactOpen(p.id)} onMouseLeave={() => setReactOpen(null)}>
                <button className={`post-action ${p.my_reaction ? "liked" : ""}`} aria-pressed={!!p.my_reaction}
                  aria-haspopup="true" aria-expanded={reactOpen === p.id}
                  onClick={() => setReactOpen(reactOpen === p.id ? null : p.id)}
                  onDoubleClick={() => react(p, "like")}>
                  <span className="reaction-emoji" aria-hidden="true">{(REACTIONS.find(([k]) => k === p.my_reaction) || REACTIONS[0])[2]}</span>
                  {(REACTIONS.find(([k]) => k === p.my_reaction) || [])[1] || "Like"}</button>
                {reactOpen === p.id && (
                  <span className="reaction-picker" role="menu" aria-label="Choose reaction">
                    {REACTIONS.map(([k,label,emoji,color]) => (
                      <button key={k} type="button" role="menuitem" title={label} aria-label={label}
                        className={`reaction-choice ${p.my_reaction === k ? "active" : ""}`} style={{ "--rc": color }}
                        onClick={() => { react(p, k); setReactOpen(null); }}>
                        <span className="reaction-circle">{emoji}</span><small>{label}</small></button>))}
                  </span>)}
              </span>
              <button className="post-action" aria-expanded={!!openComments[p.id]}
                onClick={() => setOpenComments({ ...openComments, [p.id]: !openComments[p.id] })}><Icon name="comment" size={17} /> Comment</button>
              <button className="post-action" onClick={() => repost(p)}><Icon name="share" size={17} /> Repost</button>
              <button className="post-action" onClick={() => share(p)}><Icon name="send" size={17} /> Share</button>
              <button className={`post-action ${p.saved ? "liked" : ""}`} aria-pressed={p.saved}
                onClick={() => toggleSave(p)}><Icon name="bookmark" size={17} /> {p.saved ? "Saved" : "Save"}</button>
            </div>

            <div className="comment-box">
              {openComments[p.id] && p.comments.map((c) => (
                <div className="comment-row" key={c.id}>
                  <PersonAvatar name={c.author_name} src={c.author_avatar} size={34} />
                  <div className="comment-bubble">
                    <strong>{c.author_name}</strong> <span className="muted"><TimeLabel iso={c.created_at} /></span>
                    <p>{c.text}</p>
                  </div>
                </div>
              ))}
              <div className="comment-form">
                <PersonAvatar name={user?.name} src={user?.avatar_url} size={36} />
                <input placeholder="Write your comment…" aria-label="Write a comment"
                  value={drafts[p.id] || ""}
                  onChange={(e) => setDrafts({ ...drafts, [p.id]: e.target.value })}
                  onFocus={() => setOpenComments({ ...openComments, [p.id]: true })}
                  onKeyDown={(e) => { if (e.key === "Enter") addComment(p); }} />
                <button className="btn small" disabled={!(drafts[p.id] || "").trim()}
                  onClick={() => addComment(p)}>Send</button>
              </div>
            </div>
          </article>
        ))}
      </main>

      {/* Right sidebar */}
      <aside className="community-right" aria-label="Your profile and suggestions">
        <section className="card side-card profile-card">
          <div className="profile-avatar-wrap">
            <PersonAvatar name={me?.name || user?.name} src={me?.avatar_url || user?.avatar_url} size={76} />
            <span className="online-dot" aria-label="Online" title="Online" />
          </div>
          <h3>{me?.name || user?.name}</h3>
          <p className="muted profile-headline">{me?.headline || user?.role}{me?.location ? ` · ${me.location}` : ""}</p>
          <div className="profile-stats">
            <div><strong>{me?.posts_count ?? 0}</strong><span>Posts</span></div>
            <div><strong>{me?.connections_count ?? accepted.length}</strong><span>Connections</span></div>
            <div><strong>{me?.following_count ?? accepted.length}</strong><span>Following</span></div>
            <div><strong>{me?.profile_views_count ?? 0}</strong><span>Profile views</span></div>
          </div>
          {(me?.bio || me?.experience) && (<>
            <h4>About Me</h4>
            <p className="muted">{me.bio || me.experience}</p>
          </>)}
          <h4>Contact Information</h4>
          {me?.email && <p className="contact-row"><Icon name="mail" size={16} /> <a href={`mailto:${me.email}`} title={me.email}>{me.email}</a></p>}
          {me?.phone && <p className="contact-row"><Icon name="phone" size={16} /> {me.phone}</p>}
          {me?.portfolio_url && <p className="contact-row"><Icon name="globe" size={16} /> <a href={me.portfolio_url} target="_blank" rel="noreferrer" title={me.portfolio_url}>{me.portfolio_url.replace(/^https?:\/\//, "")}</a></p>}
          <div className="profile-card-actions">
            <Link to="/profile" className="btn small secondary">Edit profile</Link>
            <Link to="/profile" className="see-more-link">See more</Link>
          </div>
        </section>
        <section className="card side-card">
          <h3>People also viewed</h3>
          {suggestions.length === 0 && <p className="muted">No new suggestions.</p>}
          {suggestions.map((p) => (
            <div className="suggest-row" key={p.id}>
              <PersonAvatar name={p.name} src={p.avatar_url} size={42} />
              <div className="suggest-main"><strong>{p.name}</strong>
                <small className="muted">{p.headline || p.role}</small></div>
              <button className="connect-plus" aria-label={`Connect with ${p.name}`} onClick={() => connect(p)}><Icon name="plus" size={18} /></button>
            </div>
          ))}
          <Link to="/network" className="muted">See all people →</Link>
          {pending.length > 0 && <p className="muted">{pending.length} pending request{pending.length === 1 ? "" : "s"}</p>}
        </section>
        <footer className="mini-footer" aria-label="Footer">
          <nav>
            <Link to="/about">About</Link>
            <Link to="/help">Help</Link>
            <Link to="/privacy">Privacy</Link>
            <Link to="/terms">Terms</Link>
            <Link to="/contact">Contact</Link>
          </nav>
          <p>© {new Date().getFullYear()} Next Step Tech</p>
        </footer>
      </aside>

      {/* Mobile floating Add Post (reachable above bottom nav) */}
      <button type="button" className="mobile-add-post" aria-label="Add new post"
        title="Add new post" onClick={() => setModal(true)}>
        <Icon name="plus" size={22} /><span>Post</span>
      </button>

      {/* Create post modal */}
      {modal && (
        <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Create post"
          onClick={() => setModal(false)}>
          <div className="create-post-modal" onClick={(e) => e.stopPropagation()}>
            <header className="modal-head">
              <h2>Create post</h2>
              <button className="modal-close" aria-label="Close" onClick={() => setModal(false)}><Icon name="x" size={18} /></button>
            </header>
            <div className="modal-author">
              <PersonAvatar name={user?.name} src={user?.avatar_url} size={46} />
              <div><strong>{user?.name}</strong>
                <span className="public-pill"><Icon name="globe" size={14} /> Public</span></div>
            </div>
            <textarea rows={4} autoFocus value={text} onChange={(e) => setText(e.target.value)}
              placeholder="Share an IT tip, question or update… #hashtag" aria-label="Write a post" />
            {showEmoji && (
              <div className="emoji-row">{EMOJIS.map((e) => (
                <button key={e} type="button" aria-label={`Add emoji ${e}`}
                  onClick={() => setText((t) => t + e)}>{e}</button>))}</div>)}
            {showLocation && (
              <input placeholder="Add location, e.g. Bahawalpur" aria-label="Post location"
                value={location} onChange={(e) => setLocation(e.target.value)} />)}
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
            <div className="add-to-post">
              <span>Add to your post</span>
              <div className="add-icons">
                <button type="button" title="Photo / Video" aria-label="Add photo or video" onClick={() => fileRef.current?.click()}><Icon name="camera" size={20} /></button>
                <button type="button" title="Tag people" aria-label="Tag people" onClick={() => navigate("/network")}><Icon name="people" size={20} /></button>
                <button type="button" title="Feeling / emoji" aria-label="Add emoji" onClick={() => setShowEmoji(!showEmoji)}><Icon name="smile" size={20} /></button>
                <button type="button" title="Location" aria-label="Add location" onClick={() => setShowLocation(!showLocation)}><Icon name="pin" size={20} /></button>
                <button type="button" title="GIF (use photo upload)" aria-label="Add GIF" onClick={() => fileRef.current?.click()}>GIF</button>
              </div>
            </div>
            <p className="muted">Photo max 5 MB · Video max 20 MB · or YouTube link</p>
            <button className="btn modal-post-btn" disabled={(!text.trim() && !mediaFile && !youtubeUrl.trim()) || busy} onClick={publish}>
              {busy ? "Posting…" : "Post"}</button>
          </div>
        </div>
      )}
    </div>
  );
}
