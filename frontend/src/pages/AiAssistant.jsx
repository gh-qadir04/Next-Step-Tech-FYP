import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api from "../api";
import { toast } from "../components/Toast";
import { useConfirm } from "../components/ConfirmModal";
import PageHeader from "../components/PageHeader";
import { BrandMark, Icon } from "../components/Icons";

const GREETING = { role: "ai", source: null,
  text: "Hello! Ask a support question, or a general question like 'What is cloud computing?'" };
const SOURCE_LABEL = {
  "ollama-phi3": "Phi-3 via Ollama — knowledge base",
  "ollama-phi3-general": "General answer — not from knowledge base",
  "fallback-kb": "Offline fallback — knowledge base",
  "cloud-ai": "Cloud AI — knowledge base",
  "cloud-ai-general": "Cloud AI general answer",
  "fallback-offline": "AI offline — no knowledge-base match",
};

export default function AiAssistant() {
  const [status, setStatus] = useState(null);
  const [messages, setMessages] = useState([GREETING]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [mode, setMode] = useState("auto");
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [logoLit, setLogoLit] = useState(false);
  const boxRef = useRef(null);
  const abortRef = useRef(null);
  const navigate = useNavigate();
  const [confirm, confirmDialog] = useConfirm();

  const loadStatus = () => api.get("/ai/status/").then((r) => setStatus(r.data)).catch(() => setStatus(null));
  useEffect(() => {
    loadStatus();
    // Saved history (v2.1): reload this user's previous AI chats.
    api.get("/ai/history/").then((r) => {
      const rows = [...(r.data || [])].reverse();
      if (rows.length) {
        setMessages([GREETING, ...rows.flatMap((h) => [
          { role: "user", text: h.question },
          { role: "ai", text: h.answer, source: h.source, mode: h.mode, articles: h.articles, question: h.question, historyId: h.id, feedback: h.feedback },
        ])]);
      }
    }).catch(() => {}).finally(() => setLoadingHistory(false));
  }, []);
  useEffect(() => { boxRef.current?.scrollTo(0, boxRef.current.scrollHeight); }, [messages, busy]);

  const send = async (e, override) => {
    e?.preventDefault();
    const q = (override ?? input).trim();
    if (!q || busy) return;
    setInput(""); setBusy(true);
    const aiIndex = { current: -1 };
    setMessages((m) => { aiIndex.current = m.length + 1;
      return [...m, { role: "user", text: q },
              { role: "ai", text: "", question: q, streaming: true }]; });
    const patchAi = (patch) => setMessages((m) =>
      m.map((row, i) => i === aiIndex.current ? { ...row, ...patch } : row));
    const controller = new AbortController();
    abortRef.current = controller;
    try {
      const res = await fetch(`${import.meta.env.VITE_API_BASE_URL || "/api"}/ai/chat/stream/`, {
        method: "POST", signal: controller.signal,
        headers: { "Content-Type": "application/json",
                   Authorization: `Bearer ${localStorage.getItem("access") || ""}` },
        body: JSON.stringify({ message: q, mode }),
      });
      if (!res.ok || !res.body) throw new Error("stream failed");
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "", answer = "";
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop();
        for (const ev of events) {
          const line = ev.trim().replace(/^data:\s*/, "");
          if (!line) continue;
          const data = JSON.parse(line);
          if (data.type === "token") { answer += data.text; patchAi({ text: answer }); }
          if (data.type === "done") patchAi({ text: answer, streaming: false,
            source: data.source, mode: data.mode, articles: data.articles,
            sourcesDetail: data.sources_detail, searchMethod: data.search_method,
            historyId: data.history_id, feedback: "" });
        }
      }
      patchAi({ streaming: false });
    } catch (err) {
      if (err.name === "AbortError") {
        setMessages((m) => m.map((row, i) => i === aiIndex.current
          ? { ...row, streaming: false, text: (row.text || "") + "\n[Stopped]" } : row));
      } else {
        toast("AI service could not be reached.", "error");
        patchAi({ streaming: false, source: "fallback-kb",
          text: "Sorry, the AI service could not be reached. Please open a support ticket." });
      }
    } finally { setBusy(false); abortRef.current = null; loadStatus(); }
  };
  const stop = () => abortRef.current?.abort();

  const createTicket = (m) => {
    navigate("/tickets", { state: { prefill: {
      title: (m.question || "Support request").slice(0, 120),
      description: `Asked the AI Assistant: ${m.question}\n\nAI answer:\n${m.text}`,
    } } });
  };

  const sendFeedback = async (m, feedback) => {
    if (!m.historyId) return;
    try {
      await api.post(`/ai/history/${m.historyId}/feedback/`, { feedback });
      setMessages((rows) => rows.map((r) => r.historyId === m.historyId ? { ...r, feedback } : r));
      toast("Thanks for your feedback.");
    } catch { toast("Could not save feedback.", "error"); }
  };

  const clearHistory = async () => {
    if (!(await confirm({ title: "Clear AI history?", message: "Your saved AI chats will be deleted.", confirmLabel: "Clear history" }))) return;
    try {
      await api.delete("/ai/history/");
      setMessages([GREETING]);
      toast("AI chat history cleared.");
    } catch { toast("Could not clear history.", "error"); }
  };

  const copyAnswer = async (m) => {
    try { await navigator.clipboard.writeText(m.text); toast("Answer copied."); }
    catch { toast("Copy failed.", "error"); }
  };
  const lastQuestion = [...messages].reverse().find((m) => m.role === "ai" && m.question)?.question;
  const hasChat = messages.some((m) => m.role === "user");
  const phi3Ready = status?.reachable && status?.model_available;
  return (
    <div className="container ai-page">
      <PageHeader title="AI Assistant" subtitle="Knowledge-base answers, or general answers from local Phi-3." crumbs={[{label:"Home",to:"/"},{label:"AI Assistant"}]} />{confirmDialog}
      <div className="ai-status-row">
        <p className="ai-status">
          <span className={`pill ${phi3Ready ? "resolved" : "pending"}`}>
            {status ? (phi3Ready ? "Phi-3 ready via Ollama" : status.cloud_configured ? "Cloud AI ready" : "Ollama offline — knowledge-base fallback") : "Checking AI…"}
          </span>{" "}
          {status && <span className="muted">Model: {status.model} · Semantic search: {status.embed_available ? "ready" : "keyword fallback"}</span>}
        </p>
        <button type="button" className="btn small secondary ai-clear-btn" onClick={clearHistory}>Clear history</button>
      </div>
      {loadingHistory && <p className="muted">Loading your saved AI chats…</p>}
      <div className="ai-thread" ref={boxRef}>
        {!hasChat && !loadingHistory && (
          <div className="ai-empty">
            <button type="button" className={`ai-logo ${logoLit ? "lit" : ""}`} aria-label="Next Step Tech AI Assistant logo"
              onClick={() => { setLogoLit(true); setTimeout(() => setLogoLit(false), 1400); }}>
              <span className="ai-logo-ring" aria-hidden="true" />
              <BrandMark size={104} />
            </button>
            <h2>How can I help today?</h2>
            <p className="muted">Ask a support question, or a general question.</p>
            <div className="ai-chips">
              {["What is cloud computing?", "My WiFi is slow, what should I check first?",
                "How do I reset my password?", "How do I pay by NayaPay?"].map((q) => (
                <button key={q} type="button" className="ai-chip" onClick={() => send(null, q)}>{q}</button>
              ))}
            </div>
          </div>
        )}
        {messages.filter((m) => hasChat || m.role === "user").map((m, i) => m.role === "user" ? (
          <div key={i} className="ai-row user"><div className="ai-user-pill">{m.text}</div></div>
        ) : (
          <div key={i} className="ai-row assistant">
            <span className="ai-avatar" aria-hidden="true"><BrandMark size={22} /></span>
            <div className="ai-answer">
              <div className="ai-answer-text">{m.text || (m.streaming ? "Thinking…" : "")}</div>
              <div className="ai-meta">
                {m.source && <span className={`pill ${m.source === "ollama-phi3" ? "resolved" : "pending"}`}>
                  {SOURCE_LABEL[m.source] || m.source}</span>}
                {m.sourcesDetail?.length > 0
                  ? <span className="muted">Sources ({m.searchMethod === "semantic" ? "semantic" : "keyword"}): {m.sourcesDetail.map((x) => `${x.title} (${x.relevance}%)`).join(", ")}</span>
                  : m.articles?.length > 0 && <span className="muted">Sources: {m.articles.join(", ")}</span>}
              </div>
              {m.question && !m.streaming && (
                <div className="ai-actions">
                  <button type="button" className="ai-icon-btn" title="Copy answer"
                    aria-label="Copy answer" onClick={() => copyAnswer(m)}>
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 012-2h10"/></svg>
                  </button>
                  {m.question === lastQuestion && (
                    <button type="button" className="ai-icon-btn" title="Regenerate answer"
                      aria-label="Regenerate answer" disabled={busy} onClick={() => send(null, m.question)}>
                      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"><path d="M21 12a9 9 0 11-2.6-6.4M21 4v5h-5"/></svg>
                    </button>
                  )}
                  <button type="button" className="btn small secondary" onClick={() => createTicket(m)}>Create ticket</button>
                  <Link className="btn small secondary" to="/chat">Chat with technician</Link>
                  {m.historyId && <>
                    <button type="button" className="btn small secondary"
                      onClick={() => sendFeedback(m, "helpful")}>Helpful{m.feedback === "helpful" ? " ✓" : ""}</button>
                    <button type="button" className="btn small secondary"
                      onClick={() => sendFeedback(m, "not_helpful")}>Not helpful{m.feedback === "not_helpful" ? " ✓" : ""}</button>
                  </>}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
      <form onSubmit={send} className="ai-composer-v7 ai-composer-v47">
        <textarea value={input} onChange={(e) => setInput(e.target.value)} rows={1}
          placeholder="Write a message…" aria-label="Write a message"
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(e); } }} />
        <select className="ai-mode-select" value={mode} onChange={(e) => setMode(e.target.value)} aria-label="Answer mode"
          title="Auto: knowledge base when relevant, otherwise general knowledge">
          <option value="auto">Auto</option>
          <option value="kb">Knowledge base</option>
          <option value="general">General knowledge</option>
        </select>
        {busy
          ? <button type="button" className="ai-send stop" onClick={stop} aria-label="Stop answering" title="Stop">■</button>
          : <button type="submit" className="ai-send" disabled={!input.trim()} aria-label="Send message" title="Send">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 19V5M5 12l7-7 7 7"/></svg>
            </button>}
      </form>
      <p className="muted ai-note">Phi-3 runs locally. Structured answers can take about a minute on this PC.</p>
    </div>
  );
}
