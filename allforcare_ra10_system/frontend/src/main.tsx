import React, {useEffect, useState} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';
const API=import.meta.env.VITE_API_URL||'http://localhost:8000';

type Patient={id:number;patient_number:string;first_name:string;last_name:string;nhs_number?:string;phone?:string;safeguarding_alert:boolean;consent_obtained:boolean};
function App(){
 const [token,setToken]=useState(localStorage.getItem('token')||'');
 const [email,setEmail]=useState('admin@allforcare.local'); const [password,setPassword]=useState('ChangeMe123!');
 const [patients,setPatients]=useState<Patient[]>([]); const [stats,setStats]=useState<any>({}); const [q,setQ]=useState('');
 const headers=token?{Authorization:`Bearer ${token}`} as any:{};
 async function login(e:any){e.preventDefault();const body=new URLSearchParams({username:email,password});const r=await fetch(`${API}/auth/token`,{method:'POST',body});if(!r.ok)return alert('Login failed');const d=await r.json();localStorage.setItem('token',d.access_token);setToken(d.access_token)}
 async function load(){const [p,s]=await Promise.all([fetch(`${API}/patients?q=${encodeURIComponent(q)}`,{headers}).then(r=>r.json()),fetch(`${API}/dashboard`,{headers}).then(r=>r.json())]);setPatients(p);setStats(s)}
 useEffect(()=>{if(token)load()},[token,q]);
 if(!token)return <main className="login"><form onSubmit={login}><h1>Allfor Care RA10</h1><p>Ambulance Management System</p><input value={email} onChange={e=>setEmail(e.target.value)} placeholder="Email"/><input type="password" value={password} onChange={e=>setPassword(e.target.value)} placeholder="Password"/><button>Sign in</button><small>Change the default password before use.</small></form></main>;
 return <div><header><strong>Allfor Care RA10 Control Centre</strong><button onClick={()=>{localStorage.removeItem('token');setToken('')}}>Sign out</button></header><main className="wrap"><section className="cards"><article><b>{stats.patients||0}</b><span>Patients</span></article><article><b>{stats.bookings||0}</b><span>Bookings</span></article><article><b>{stats.triage_records||0}</b><span>Triage records</span></article><article><b>{stats['999_escalations']||0}</b><span>999 escalations</span></article></section><section className="panel"><div className="toolbar"><h2>Patient Records</h2><input value={q} onChange={e=>setQ(e.target.value)} placeholder="Search patient, ID or NHS number"/></div><table><thead><tr><th>Patient ID</th><th>Name</th><th>NHS number</th><th>Phone</th><th>Consent</th><th>Alert</th></tr></thead><tbody>{patients.map(p=><tr key={p.id}><td>{p.patient_number}</td><td>{p.first_name} {p.last_name}</td><td>{p.nhs_number||'—'}</td><td>{p.phone||'—'}</td><td>{p.consent_obtained?'Yes':'No'}</td><td>{p.safeguarding_alert?'Safeguarding':'—'}</td></tr>)}</tbody></table></section><p className="hint">Interactive API and record creation forms: <a href={`${API}/docs`} target="_blank">Open API documentation</a></p></main></div>
}
createRoot(document.getElementById('root')!).render(<App/>);
