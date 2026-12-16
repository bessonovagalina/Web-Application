import React, {useState, useEffect, createContext, useContext} from 'react';
import {createRoot} from 'react-dom/client';
import {BrowserRouter, Routes, Route, NavLink, Link, Navigate, useNavigate, useParams, useSearchParams, useLocation} from 'react-router-dom';
import {api, getToken, setToken} from './api';
import './style.css';

const AuthContext = createContext(null);
const useAuth = () => useContext(AuthContext);
const dateToday = () => { const d = new Date(); return [d.getFullYear(), String(d.getMonth()+1).padStart(2,'0'), String(d.getDate()).padStart(2,'0')].join('-'); };
const moods = {happy:'☀ Happy', calm:'◉ Calm', energetic:'✦ Energetic', anxious:'≋ Anxious', sad:'☾ Sad', tired:'◒ Tired'};
const elements = ['Fire','Earth','Air','Water'];
function useLoad(fn, deps) {
  const [data,setData] = useState(null), [error,setError] = useState(''), [pending,setPending] = useState(true);
  useEffect(() => { let active = true; setPending(true); setError(''); setData(null);
    fn().then(d => active && setData(d)).catch(e => active && setError(e.message)).finally(() => active && setPending(false));
    return () => {active = false;};
  }, deps);
  return {data,error,pending};
}
function Alert({error}) {return error ? <div className="alert" role="alert">{error}</div> : null;}
function Load({state, children}) {
  if(state.pending) return <p className="muted">Loading…</p>;
  if(state.error) return <Alert error={state.error}/>;
  return children(state.data);
}
function AuthProvider({children}) {
  const [user,setUser] = useState(null), [ready,setReady] = useState(!getToken());
  useEffect(() => {if(getToken()) api.profile().then(setUser).catch(e => {if(e.status === 401) setToken(null);}).finally(() => setReady(true));}, []);
  const authenticate = async (mode,body) => {const result = await api[mode](body);setToken(result.token);setUser(result.profile);};
  const logout = async () => {try {await api.logout();}catch(e){if(e.status !== 401) throw e;}setToken(null);};
  return <AuthContext.Provider value={{user,ready,authenticate,logout,setUser}}>{children}</AuthContext.Provider>;
}
function Shell() {
  const {user,ready,logout} = useAuth(), [error,setError]=useState('');
  async function exit(){try{await logout();window.location.replace('/');}catch(e){setError(e.message);}}
  return <><header className="header"><div className="wrap nav"><Link className="brand" to="/"><span className="brand-orbit">✧</span> AstraLite</Link><nav>
    <NavLink to="/signs">Zodiac</NavLink>{user && <><NavLink to="/moods">Mood tracker</NavLink><NavLink to="/journal">Journal</NavLink><NavLink to="/profile">Profile</NavLink></>}
  </nav><div className="auth-nav">{ready && (user ? <button className="secondary small" onClick={exit}>Log out</button> : <><Link to="/login">Log in</Link><Link className="button small" to="/signup">Sign up</Link></>)}</div></div></header><main className="wrap"><Alert error={error}/><Routes>
    <Route path="/" element={<Home/>}/><Route path="/signs" element={<Signs/>}/><Route path="/signs/:id" element={<SignDetail/>}/>
    <Route path="/login" element={<AuthForm mode="login"/>}/><Route path="/signup" element={<AuthForm mode="signup"/>}/>
    <Route path="/profile" element={<Protected><Profile/></Protected>}/>
    {['moods','journal'].map(kind => <React.Fragment key={kind}><Route path={'/'+kind} element={<Protected><Records key={kind} kind={kind}/></Protected>}/><Route path={'/'+kind+'/new'} element={<Protected><RecordForm key={kind+'new'} kind={kind}/></Protected>}/><Route path={'/'+kind+'/:id'} element={<Protected><RecordDetail key={kind+'detail'} kind={kind}/></Protected>}/><Route path={'/'+kind+'/:id/edit'} element={<Protected><RecordForm key={kind+'edit'} kind={kind}/></Protected>}/></React.Fragment>)}
    <Route path="*" element={<section className="panel"><h1>Page not found</h1><Link to="/">Back home</Link></section>}/>
  </Routes></main><footer className="wrap footer"><span>✧ AstraLite</span><span>A space for personal reflection.</span></footer></>;
}
function Protected({children}) {
  const {user,ready}=useAuth(),loc=useLocation();
  if(!ready) return <p>Loading session…</p>;
  return user ? children : <Navigate to={'/login?next='+encodeURIComponent(loc.pathname+loc.search)} replace/>;
}
function Home(){
  const {user}=useAuth();
  const summary=useLoad(()=>user?api.moods.summary():Promise.resolve(null),[user?.username]);
  return <><section className="hero"><div className="hero-content"><span className="eyebrow">YOUR PERSONAL COSMOS</span><h1>{user ? 'Find your balance, '+(user.display_name || user.username)+'.' : 'A little space for yourself.'}</h1><p>Explore the zodiac, notice your moods, and make time to reflect in a private journal.</p><div className="actions"><Link className="button" to={user?'/moods/new':'/signup'}>{user?'Log a mood':'Create your space'}</Link><Link className="button secondary" to="/signs">Explore zodiac</Link></div></div><div className="cosmos" aria-hidden="true"><div className="orbit one"/><div className="orbit two"/><div className="orbit three"/><div className="moon">☾</div><span className="star s1">✦</span><span className="star s2">✧</span><span className="star s3">✦</span></div></section>
  {user?<><div className="section-head"><h2>Your mood overview</h2><Link to="/moods">See mood history →</Link></div><Load state={summary}>{s=>s && <div className="stats"><div className="panel"><span className="muted">Mood entries</span><h2>{s.total}</h2></div><div className="panel"><span className="muted">Average intensity</span><h2>{s.average_intensity==null?'—':Number(s.average_intensity).toFixed(1)+' / 5'}</h2></div><div className="panel"><span className="muted">Most recorded mood</span><h2>{s.by_mood.length?moods[s.by_mood[0].mood]:'—'}</h2></div></div>}</Load></>:null}
  <div className="section-head"><h2>Make room for reflection</h2></div><div className="features">{[['✺','Zodiac library','Learn about the twelve signs and find a reflection prompt.','/signs'],['◉','Mood tracker','Capture how you feel and discover patterns over time.','/moods'],['✎','Private journal','Record the moments and thoughts that matter to you.','/journal']].map(([icon,title,desc,to])=><Link className="panel feature" key={to} to={to}><span className="feature-icon">{icon}</span><h3>{title}</h3><p>{desc}</p><span className="link-accent">Explore →</span></Link>)}</div></>;
}
function AuthForm({mode}){
  const {authenticate,user}=useAuth(),navigate=useNavigate(),[params]=useSearchParams();
  const [form,setForm]=useState({username:'',password:''}),[error,setError]=useState(''),[busy,setBusy]=useState(false);
  const next=params.get('next'), destination=next?.startsWith('/')&&!next.startsWith('//')?next:'/';
  if(user) return <Navigate to={destination} replace/>;
  async function submit(e){e.preventDefault();setBusy(true);setError('');try{await authenticate(mode,form);navigate(destination,{replace:true});}catch(e){setError(e.message);}finally{setBusy(false);}}
  return <section className="panel form-panel"><div className="eyebrow">ASTRALITE</div><h1>{mode==='signup'?'Create your account':'Welcome back'}</h1><p className="muted">{mode==='signup'?'Your reflections are yours alone.':'Return to your personal space.'}</p><form onSubmit={submit}><Alert error={error}/><label>Username<input autoComplete="username" required value={form.username} onChange={e=>setForm({...form,username:e.target.value})}/></label><label>Password<input type="password" autoComplete={mode==='signup'?'new-password':'current-password'} required minLength={mode==='signup'?8:undefined} value={form.password} onChange={e=>setForm({...form,password:e.target.value})}/></label><button disabled={busy}>{busy?'Please wait…':mode==='signup'?'Sign up':'Log in'}</button></form><p>{mode==='signup'?<>Already registered? <Link to="/login">Log in</Link></>:<>New here? <Link to={'/signup'+(params.get('next')?'?next='+encodeURIComponent(params.get('next')):'')}>Create an account</Link></>}</p></section>;
}
function useFilters(){
  const [params,setParams]=useSearchParams();
  function change(key,value){const n=new URLSearchParams(params);if(value)n.set(key,value);else n.delete(key);if(key!=='page')n.delete('page');setParams(n);}
  return [params,change];
}
function Filters({params,change,kind}){
  const sorts=kind==='signs'?[['position','Zodiac order'],['name','Name A–Z'],['-name','Name Z–A']]:[['-date','Newest date'],['date','Oldest date'],...(kind==='moods'?[['-intensity','Highest intensity'],['intensity','Lowest intensity']]:[['title','Title A–Z'],['-title','Title Z–A']])];
  return <div className="filters"><label>Search<input type="search" value={params.get('search')||''} onChange={e=>change('search',e.target.value)} placeholder="Search…"/></label>
    {kind==='signs'&&<label>Element<select value={params.get('element')||''} onChange={e=>change('element',e.target.value)}><option value="">All elements</option>{elements.map(x=><option key={x}>{x}</option>)}</select></label>}
    {kind==='moods'&&<label>Mood<select value={params.get('mood')||''} onChange={e=>change('mood',e.target.value)}><option value="">All moods</option>{Object.entries(moods).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>}
    {kind!=='signs'&&<label>Date<input type="date" value={params.get('date')||''} onChange={e=>change('date',e.target.value)}/></label>}
    <label>Sort<select value={params.get('ordering')||sorts[0][0]} onChange={e=>change('ordering',e.target.value)}>{sorts.map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></label><label>Per page<select value={params.get('page_size')||'8'} onChange={e=>change('page_size',e.target.value)}>{[4,8,12,24].map(n=><option key={n}>{n}</option>)}</select></label></div>
}
function Pagination({data,params,change}){
  const page=Number(params.get('page')||1), size=Number(params.get('page_size')||8);
  return <div className="pagination"><span className="muted">{data.count} {data.count===1?'result':'results'} · Page {page} of {Math.max(1,Math.ceil(data.count/size))}</span><div className="actions"><button className="secondary small" disabled={!data.previous} onClick={()=>change('page',page-1)}>Previous</button><button className="secondary small" disabled={!data.next} onClick={()=>change('page',page+1)}>Next</button></div></div>;
}
function Signs(){
  const [params,change]=useFilters(),state=useLoad(()=>api.signs.list(params.toString()),[params.toString()]);
  return <><div className="section-head"><div><div className="eyebrow">DISCOVER</div><h1>Zodiac library</h1><p className="muted">Twelve signs, four elements, and a moment for reflection.</p></div></div><Filters params={params} change={change} kind="signs"/><Load state={state}>{data=><><div className="zodiac-grid">{data.results.map(s=><Link className={'panel sign '+s.element.toLowerCase()} to={'/signs/'+s.id} key={s.id}><div className="glyph">{s.symbol}</div><div className="tag">{s.element}</div><h3>{s.name}</h3><p>{s.dates}</p></Link>)}</div>{!data.results.length&&<p>No matching signs.</p>}<Pagination data={data} params={params} change={change}/></>}</Load></>;
}
function SignDetail(){
  const {id}=useParams(),state=useLoad(()=>api.signs.detail(id),[id]);
  return <><Link to="/signs">← Zodiac library</Link><Load state={state}>{s=><div className="panel sign-detail"><div className={'glyph huge '+s.element.toLowerCase()}>{s.symbol}</div><div><span className="tag">{s.element}</span><h1>{s.name}</h1><p className="muted">{s.dates}</p><h3>Reflection prompt</h3><p>{s.description}</p><Link className="button" to="/journal/new">Write a reflection</Link></div></div>}</Load></>;
}
function Profile(){
  const {user,setUser}=useAuth(),signs=useLoad(()=>api.signs.list('page_size=100'),[]),[form,setForm]=useState({display_name:user.display_name,zodiac:user.zodiac||'',bio:user.bio}),[error,setError]=useState(''),[saved,setSaved]=useState(false),[busy,setBusy]=useState(false);
  async function save(e){e.preventDefault();setBusy(true);setError('');setSaved(false);try{setUser(await api.updateProfile({...form,zodiac:form.zodiac?Number(form.zodiac):null}));setSaved(true);}catch(e){setError(e.message);}finally{setBusy(false);}}
  return <section className="panel form-panel"><h1>Your profile</h1><p className="muted">@{user.username}</p><Alert error={error}/>{saved&&<p role="status" className="success">Profile saved.</p>}<form onSubmit={save}><label>Display name<input maxLength="80" value={form.display_name} onChange={e=>setForm({...form,display_name:e.target.value})}/></label><label>Zodiac sign<select value={form.zodiac} onChange={e=>setForm({...form,zodiac:e.target.value})}><option value="">Not selected</option>{signs.data?.results.map(s=><option key={s.id} value={s.id}>{s.symbol} {s.name}</option>)}</select></label><Alert error={signs.error}/><label>About you<textarea rows="4" maxLength="300" value={form.bio} onChange={e=>setForm({...form,bio:e.target.value})}/></label><button disabled={busy}>Save profile</button></form></section>;
}
function Records({kind}){
  const isMood=kind==='moods', [params,change]=useFilters(), [refresh,setRefresh]=useState(0),[error,setError]=useState('');
  const state=useLoad(()=>api[kind].list(params.toString()),[kind,params.toString(),refresh]);
  const summary=useLoad(()=>isMood?api.moods.summary():Promise.resolve(null),[kind,refresh]);
  async function remove(id){if(!window.confirm('Delete this entry permanently?'))return;try{await api[kind].remove(id);if(state.data?.results.length===1&&Number(params.get('page')||1)>1)change('page',Number(params.get('page'))-1);setRefresh(n=>n+1);}catch(e){setError(e.message);}}
  return <><div className="section-head"><div><div className="eyebrow">YOUR PRIVATE SPACE</div><h1>{isMood?'Mood tracker':'Journal'}</h1><p className="muted">{isMood?'Notice how your feelings change over time.':'Reflect on your days at your own pace.'}</p></div><Link className="button" to={'/'+kind+'/new'}>+ {isMood?'Log mood':'New entry'}</Link></div>
    {isMood&&summary.data&&<div className="panel mood-summary"><div><span className="muted">All-time mood entries</span><strong>{summary.data.total}</strong></div><div className="mood-bars">{summary.data.by_mood.map(m=><div className="bar-row" key={m.mood}><span>{moods[m.mood]}</span><div className="bar"><i style={{width:100*m.count/summary.data.total+'%'}}/></div><span>{m.count}</span></div>)}</div></div>}
    <Filters params={params} change={change} kind={kind}/><Alert error={error}/><Load state={state}>{data=><><div className="record-list">{data.results.map(item=><article className="panel record" key={item.id}><div><span className="muted">{item.date}</span><h3><Link to={'/'+kind+'/'+item.id}>{isMood?moods[item.mood]:item.title}</Link></h3><p>{isMood?(item.zodiac_name+' · Intensity '+item.intensity+'/5 · '+item.note):item.body.slice(0,160)+(item.body.length>160?'…':'')}</p></div><div className="actions"><Link className="button secondary small" to={'/'+kind+'/'+item.id+'/edit'}>Edit</Link><button className="danger small" onClick={()=>remove(item.id)}>Delete</button></div></article>)}</div>{!data.results.length&&<div className="panel empty">No entries match your filters. <Link to={'/'+kind+'/new'}>Create an entry</Link></div>}<Pagination data={data} params={params} change={change}/></>}</Load></>;
}
function RecordDetail({kind}){
  const {id}=useParams(),state=useLoad(()=>api[kind].detail(id),[kind,id]),isMood=kind==='moods',navigate=useNavigate(),[error,setError]=useState('');
  async function remove(){if(!window.confirm('Delete this entry permanently?'))return;try{await api[kind].remove(id);navigate('/'+kind);}catch(e){setError(e.message);}}
  return <><Link to={'/'+kind}>← Back to {kind}</Link><Load state={state}>{item=><article className="panel detail"><span className="muted">{item.date}</span><h1>{isMood?moods[item.mood]:item.title}</h1><p className="detail-body">{isMood?item.note||'No note added.':item.body}</p>{isMood?<p>{item.zodiac_name} · Intensity {item.intensity}/5</p>:item.mood_entry&&<Link to={'/moods/'+item.mood_entry}>Linked mood: {moods[item.mood_label]}</Link>}<Alert error={error}/><div className="actions"><Link className="button" to={'/'+kind+'/'+id+'/edit'}>Edit</Link><button className="danger" onClick={remove}>Delete</button></div></article>}</Load></>;
}
function RecordForm({kind}){
  const {id}=useParams(),{user}=useAuth(),isMood=kind==='moods',navigate=useNavigate();
  const options=useLoad(()=>isMood?api.signs.list('page_size=100'):api.moods.list('page_size=100'),[kind]);
  const existing=useLoad(()=>id?api[kind].detail(id):Promise.resolve(null),[kind,id]);
  const [form,setForm]=useState(null),[error,setError]=useState(''),[busy,setBusy]=useState(false);
  useEffect(()=>{if(!existing.pending&&!existing.error){const item=existing.data;setForm(isMood?{mood:item?.mood||'calm',intensity:item?.intensity||3,zodiac:item?.zodiac||user.zodiac||'',date:item?.date||dateToday(),note:item?.note||''}:{title:item?.title||'',body:item?.body||'',date:item?.date||dateToday(),mood_entry:item?.mood_entry||''});}},[existing.pending,existing.data,kind,id]);
  function field(k,v){setForm(f=>({...f,[k]:v}));}
  async function save(e){e.preventDefault();setBusy(true);setError('');try{const body=isMood?{...form,intensity:Number(form.intensity),zodiac:Number(form.zodiac)}:{...form,mood_entry:form.mood_entry?Number(form.mood_entry):null};const item=await(id?api[kind].update(id,body):api[kind].create(body));navigate('/'+kind+'/'+item.id);}catch(e){setError(e.message);}finally{setBusy(false);}}
  return <><Link to={'/'+kind}>← Back to {kind}</Link><section className="panel form-panel"><h1>{id?'Edit entry':isMood?'Log a mood':'New journal entry'}</h1><Alert error={existing.error||options.error||error}/>{form&&<form onSubmit={save}>{isMood?<><label>Mood<select value={form.mood} onChange={e=>field('mood',e.target.value)}>{Object.entries(moods).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label><label>Intensity: {form.intensity}/5<input type="range" min="1" max="5" value={form.intensity} onChange={e=>field('intensity',e.target.value)}/></label><label>Zodiac sign<select required value={form.zodiac} onChange={e=>field('zodiac',e.target.value)}><option value="">Select a sign</option>{options.data?.results.map(s=><option key={s.id} value={s.id}>{s.symbol} {s.name}</option>)}</select></label><label>Note<textarea rows="4" maxLength="500" value={form.note} onChange={e=>field('note',e.target.value)}/></label></>:<><label>Title<input required maxLength="120" value={form.title} onChange={e=>field('title',e.target.value)}/></label><label>Your reflection<textarea required maxLength="10000" rows="9" value={form.body} onChange={e=>field('body',e.target.value)}/></label><label>Link a mood (optional)<select value={form.mood_entry} onChange={e=>field('mood_entry',e.target.value)}><option value="">No linked mood</option>{options.data?.results.map(m=><option key={m.id} value={m.id}>{m.date} · {moods[m.mood]}</option>)}</select></label></>}<label>Date<input type="date" required value={form.date} onChange={e=>field('date',e.target.value)}/></label><button disabled={busy||options.pending}>{busy?'Saving…':'Save entry'}</button></form>}</section></>;
}
createRoot(document.getElementById('root')).render(<BrowserRouter><AuthProvider><Shell/></AuthProvider></BrowserRouter>);
