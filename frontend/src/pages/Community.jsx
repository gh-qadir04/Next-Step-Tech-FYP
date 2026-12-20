import { useEffect, useState } from "react";
import PageHeader from "../components/PageHeader";
import api, { apiError } from "../api";
import { useAuth } from "../AuthContext";
import { toast } from "../components/Toast";
export default function Community(){
 const {user}=useAuth(); const [posts,setPosts]=useState([]); const [text,setText]=useState(""); const [comments,setComments]=useState({});
 const load=()=>api.get("/network/feed/").then(r=>setPosts(r.data)).catch(()=>{});
 useEffect(load,[]);
 const act=async(fn,msg)=>{ try{ await fn(); if(msg)toast(msg); load(); }catch(e){ toast(apiError(e,"Failed."),"error"); } };
 return <div className="container"><PageHeader title="Community" subtitle="Share IT tips, ask questions, connect with members."/>
 <div className="card"><div className="field"><label>Write a post</label><textarea value={text} onChange={e=>setText(e.target.value)} placeholder="Share an IT tip…"/></div>
 <button className="btn" disabled={!text.trim()} onClick={()=>act(async()=>{await api.post("/network/feed/",{text}); setText("");},"Post published.")}>Post</button></div>
 {posts.map(p=><div className="card" key={p.id}><strong>{p.author_name}</strong> <span className="muted">({p.author_role}) · {new Date(p.created_at).toLocaleString()}</span>
  <p>{p.text}</p>
  <button className="btn small secondary" onClick={()=>act(()=>api.post(`/network/feed/${p.id}/like/`))}>{p.liked?"Liked":"Like"} ({p.likes_count})</button>
  {(p.author===user?.id||user?.role==="admin")&&<button className="btn small secondary" onClick={()=>act(()=>api.delete(`/network/feed/${p.id}/`),"Post deleted.")}>Delete</button>}
  {p.comments.map(c=><p key={c.id} className="muted"><strong>{c.author_name}:</strong> {c.text}</p>)}
  <div className="toolbar"><input placeholder="Write a comment…" value={comments[p.id]||""} onChange={e=>setComments({...comments,[p.id]:e.target.value})}/>
  <button className="btn small" onClick={()=>act(()=>api.post(`/network/feed/${p.id}/comment/`,{text:comments[p.id]}),"Comment added.")}>Comment</button></div>
 </div>)}
 </div>;
}
