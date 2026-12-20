import { useEffect, useState } from "react";
import PageHeader from "../components/PageHeader";
import api, { apiError } from "../api";
import { toast } from "../components/Toast";
export default function Network(){
 const [people,setPeople]=useState([]); const [conns,setConns]=useState([]);
 const [me,setMe]=useState({headline:"",skills:"",experience:"",portfolio_url:"",location:""});
 const [q,setQ]=useState(""); const [detail,setDetail]=useState(null); const [rec,setRec]=useState("");
 const load=()=>{ api.get("/network/people/",{params:q?{q}:{}}).then(r=>setPeople(r.data)).catch(()=>{}); api.get("/network/connections/").then(r=>setConns(r.data)).catch(()=>{}); };
 useEffect(()=>{ load(); api.get("/network/me/profile/").then(r=>setMe(r.data)).catch(()=>{}); },[]);
 const act=async(fn,msg)=>{ try{ await fn(); toast(msg); load(); }catch(e){ toast(apiError(e,"Failed."),"error"); } };
 const saveProfile=()=>act(()=>api.put("/network/me/profile/",me),"Professional profile saved.");
 const view=(id)=>api.get(`/network/people/${id}/`).then(r=>setDetail(r.data)).catch(()=>toast("Could not load profile.","error"));
 return <div className="container"><PageHeader title="Network" subtitle="Professional profiles, connections, endorsements and recommendations."/>
 <div className="card"><h2>My professional profile</h2>
  <div className="field"><label>Headline</label><input value={me.headline||""} onChange={e=>setMe({...me,headline:e.target.value})} placeholder="IT Support Technician"/></div>
  <div className="field"><label>Skills (comma separated)</label><input value={me.skills||""} onChange={e=>setMe({...me,skills:e.target.value})} placeholder="Python, Django, Networking"/></div>
  <div className="field"><label>Location</label><input value={me.location||""} onChange={e=>setMe({...me,location:e.target.value})}/></div>
  <div className="field"><label>Portfolio link</label><input value={me.portfolio_url||""} onChange={e=>setMe({...me,portfolio_url:e.target.value})} placeholder="https://"/></div>
  <div className="field"><label>Experience</label><textarea value={me.experience||""} onChange={e=>setMe({...me,experience:e.target.value})}/></div>
  <button className="btn" onClick={saveProfile}>Save profile</button></div>
 <h2>My connections</h2>{conns.length===0?<p className="muted">No connections yet.</p>:<div className="grid">{conns.map(c=><div className="card" key={c.id}><strong>{c.person.name}</strong><p className="muted">{c.person.headline||c.person.role} · {c.status} ({c.direction})</p>
  {c.status==="pending"&&c.direction==="received"&&<><button className="btn small" onClick={()=>act(()=>api.post(`/network/connections/${c.id}/accept/`),"Connection accepted.")}>Accept</button> <button className="btn small secondary" onClick={()=>act(()=>api.post(`/network/connections/${c.id}/reject/`),"Rejected.")}>Reject</button></>}
  <button className="btn small secondary" onClick={()=>act(()=>api.post(`/network/connections/${c.id}/remove/`),"Removed.")}>Remove</button></div>)}</div>}
 <h2>People</h2><div className="toolbar"><input placeholder="Search name, headline, skill…" value={q} onChange={e=>setQ(e.target.value)}/><button className="btn small" onClick={load}>Search</button></div>
 <div className="grid">{people.map(p=><div className="card" key={p.id}><h3>{p.name}</h3><p className="muted">{p.headline||p.role}{p.location?` · ${p.location}`:""}</p>
  <p>{p.skills.map(s=><span className="chip" key={s}>{s}</span>)}</p>
  <p className="muted">{p.endorsements} endorsements · {p.recommendations} recommendations</p>
  {p.status==="none"&&<button className="btn small" onClick={()=>act(()=>api.post(`/network/connect/${p.id}/`),"Connection request sent.")}>Connect</button>}
  {p.status==="connected"&&<span className="badge">Connected</span>}
  {p.status.startsWith("pending")&&<span className="badge">Pending</span>}
  <button className="btn small secondary" onClick={()=>view(p.id)}>View profile</button>
  {p.skills[0]&&<button className="btn small secondary" onClick={()=>act(()=>api.post(`/network/endorse/${p.id}/`,{skill:p.skills[0]}),"Skill endorsed.")}>Endorse {p.skills[0]}</button>}
 </div>)}</div>
 {detail&&<div className="card"><h2>{detail.name}</h2><p className="muted">{detail.headline} · {detail.location}</p><p>{detail.experience}</p>
  {detail.portfolio_url&&<p><a href={detail.portfolio_url} target="_blank" rel="noreferrer">Portfolio</a></p>}
  <h3>Endorsements</h3>{detail.endorsement_list.map((e,i)=><p key={i}>{e.skill} — {e.endorser_name}</p>)}
  <h3>Recommendations</h3>{detail.recommendation_list.map(r=><p key={r.id}>“{r.text}” — {r.author_name}</p>)}
  <div className="field"><label>Write recommendation</label><textarea value={rec} onChange={e=>setRec(e.target.value)}/></div>
  <button className="btn" onClick={()=>act(async()=>{await api.post(`/network/recommend/${detail.id}/`,{text:rec}); setRec(""); view(detail.id);},"Recommendation added.")}>Add recommendation</button></div>}
 </div>;
}
