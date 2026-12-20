import { useEffect, useState } from "react";
import PageHeader from "../components/PageHeader";
import api, { apiError } from "../api";
import { useAuth } from "../AuthContext";
import { toast } from "../components/Toast";
export default function Jobs(){
 const {user}=useAuth(); const [jobs,setJobs]=useState([]); const [apps,setApps]=useState([]); const [q,setQ]=useState("");
 const [form,setForm]=useState({title:"",company:"",location:"",job_type:"Full-time",description:"",skills:""});
 const [applicants,setApplicants]=useState(null);
 const load=()=>{ api.get("/network/jobs/",{params:q?{q}:{}}).then(r=>setJobs(r.data)).catch(()=>{}); api.get("/network/jobs/my-applications/").then(r=>setApps(r.data)).catch(()=>{}); };
 useEffect(load,[]);
 const act=async(fn,msg)=>{ try{ await fn(); toast(msg); load(); }catch(e){ toast(apiError(e,"Failed."),"error"); } };
 return <div className="container"><PageHeader title="Jobs & Internships" subtitle="Find IT jobs and internships, apply in one click."/>
 <div className="toolbar"><input placeholder="Search title, company, skill…" value={q} onChange={e=>setQ(e.target.value)}/><button className="btn small" onClick={load}>Search</button></div>
 <div className="grid">{jobs.map(j=><div className="card" key={j.id}><h3>{j.title}</h3><p className="muted">{j.company} · {j.location} · {j.job_type}</p><p>{j.description}</p><p className="muted">Skills: {j.skills} · {j.applications_count} applicants</p>
  {j.applied?<span className="badge">Applied</span>:<button className="btn small" onClick={()=>act(()=>api.post(`/network/jobs/${j.id}/apply/`,{cover_note:"I am interested in this role."}),"Application submitted.")}>Apply</button>}
  {(user?.role==="admin"||j.posted_by===user?.id)&&<button className="btn small secondary" onClick={()=>api.get(`/network/jobs/${j.id}/applicants/`).then(r=>setApplicants(r.data))}>View applicants</button>}
 </div>)}</div>
 {applicants&&<div className="card"><h2>Applicants</h2>{applicants.length===0?<p className="muted">No applicants yet.</p>:applicants.map(a=><p key={a.id}><strong>{a.applicant.name}</strong> — {a.applicant.headline||a.applicant.role} · {a.status}<br/><span className="muted">{a.cover_note}</span></p>)}</div>}
 <h2>My applications</h2>{apps.length===0?<p className="muted">No applications yet.</p>:apps.map(a=><div className="card" key={a.id}><strong>{a.job_title}</strong> — {a.company} · {a.status}</div>)}
 {(user?.role==="admin"||user?.role==="technician")&&<div className="card"><h2>Post a job</h2>
  {["title","company","location","skills"].map(f=><div className="field" key={f}><label>{f}</label><input value={form[f]} onChange={e=>setForm({...form,[f]:e.target.value})}/></div>)}
  <div className="field"><label>Type</label><select value={form.job_type} onChange={e=>setForm({...form,job_type:e.target.value})}><option>Full-time</option><option>Internship</option><option>Part-time</option><option>Remote</option></select></div>
  <div className="field"><label>Description</label><textarea value={form.description} onChange={e=>setForm({...form,description:e.target.value})}/></div>
  <button className="btn" onClick={()=>act(()=>api.post("/network/jobs/",form),"Job posted.")}>Post job</button></div>}
 </div>;
}
