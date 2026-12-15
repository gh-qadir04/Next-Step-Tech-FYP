import { useEffect, useState } from "react";
import PageHeader from "../components/PageHeader";
import api from "../api";

export default function Knowledge() {
  const [articles, setArticles] = useState([]);
  const [q, setQ] = useState("");
  const [openId, setOpenId] = useState(null);
  const [loading, setLoading] = useState(true);

  const load = (query) => {
    const params = {};
    if (query) params.q = query;
    api.get("/knowledge/", { params }).then((res) => setArticles(res.data.results || res.data)).catch(() => {}).finally(() => setLoading(false));
  };
  useEffect(() => { load(""); }, []);

  return (
    <>{loading && <div className="container"><p className="muted">Loading articles…</p></div>}
    <div className="container">
      <PageHeader title="Knowledge Base" subtitle="Guides and answers from our support team." />
      <div className="toolbar">
        <input placeholder="Search articles…" value={q} onChange={(e) => setQ(e.target.value)} className="grow" />
        <button className="btn small" onClick={() => load(q)}>Search</button>
      </div>
      {articles.map((a) => (
        <div className="card" key={a.id}>
          <h3 style={{ cursor: "pointer" }} onClick={() => setOpenId(openId === a.id ? null : a.id)}>
            {a.title} <span className="muted">({a.category})</span>
          </h3>
          {openId === a.id && <p>{a.body}</p>}
          {openId !== a.id && <p className="muted">{a.body.slice(0, 120)}…</p>}
          <p className="muted">Tags: {a.tags || "—"}</p>
        </div>
      ))}
      {articles.length === 0 && <p>No articles found for your search.</p>}
    </div>
  </>);
}
