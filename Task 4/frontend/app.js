"use strict";
const app = document.getElementById("app");
const nav = document.getElementById("nav");
let token = sessionStorage.getItem("planner_token") || "";
let tab = "tasks", editing = null, routeVersion = 0, flash = "";
const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const page = () => location.hash.slice(1) || "/catalog";
const protectedPages = new Set(["/planner", "/profile"]);
const setToken = value => {token=value; if(value)sessionStorage.setItem("planner_token",value);else sessionStorage.removeItem("planner_token");};
function go(path) { if(page() === path) render(); else location.hash = path; }
function logout() { setToken(""); editing=null; tab="tasks"; flash=""; go("/login"); }
function message(text, good=false) {
  const el=document.querySelector("#message");
  if(el){el.textContent=text;el.hidden=!text;el.classList.toggle("success",good);}
}
function banner(){return '<div id="message" class="alert" role="alert" hidden></div>';}
function errorText(data, status) {
  if(Array.isArray(data?.detail)) return data.detail.map(e=>e.loc?.slice(1).join(".")+": "+e.msg).join("; ");
  return typeof data?.detail==="string"?data.detail:"Request failed ("+status+")";
}
async function api(path, method="GET", body, auth=true) {
  const headers={}; if(auth && token) headers.Authorization="Bearer "+token;
  if(body!==undefined)headers["Content-Type"]="application/json";
  let response;
  try{response=await fetch("/api"+path,{method,headers,body:body===undefined?undefined:JSON.stringify(body)});}
  catch{throw new Error("Unable to connect. Check that the backend is running.");}
  const data=response.status===204?null:await response.json().catch(()=>null);
  if(!response.ok){
    if(response.status===401 && auth){setToken("");flash="Your session expired. Please sign in again.";go("/login");}
    throw new Error(errorText(data,response.status));
  }
  return data;
}
function navigation(){
  const p=page(), link=(name,path)=>'<a class="'+(p===path?'active':'')+'" href="#'+path+'">'+name+'</a>';
  nav.innerHTML=link("Catalog","/catalog")+(token?link("Planner","/planner")+link("Profile","/profile")+'<button class="secondary small" id="logout">Log out</button>':link("Sign in","/login")+'<a class="btn small" href="#/signup">Sign up</a>');
  document.querySelector("#logout")?.addEventListener("click",logout);
}
function loading(text="Loading…"){app.innerHTML='<div class="loading" role="status">'+esc(text)+'</div>';}
function errorPage(err){app.innerHTML='<div class="card">'+banner()+'<button class="secondary" id="retry">Retry</button></div>';message(err.message);document.querySelector("#retry").onclick=render;}
function field(label,name,value="",type="text",extra=""){return '<label>'+esc(label)+'<input name="'+esc(name)+'" type="'+type+'" value="'+esc(value)+'" '+extra+'></label>';}
function area(label,name,value=""){return '<label>'+esc(label)+'<textarea name="'+name+'" maxlength="500">'+esc(value)+'</textarea></label>';}
function submitForm(id,handler){
  document.querySelector("#"+id)?.addEventListener("submit",async e=>{
    e.preventDefault();const form=e.currentTarget,button=form.querySelector('button[type="submit"]'), label=button.textContent;
    button.disabled=true;button.textContent="Saving…";message("");
    try{await handler(new FormData(form));}catch(err){message(err.message);}
    finally{button.disabled=false;button.textContent=label;}
  });
}
async function catalog(version){
  const courses=await api("/catalog","GET",undefined,false);
  if(version!==routeVersion)return;
  app.innerHTML='<section class="hero"><div><h1>Make room for learning.</h1><p class="muted">Explore shared courses and organize your own classes, deadlines and priorities in one workspace.</p><a class="btn" href="#'+(token?'/planner':'/signup')+'">'+(token?'Open your planner':'Create your planner')+'</a></div><div class="hero-art" aria-hidden="true">✳</div></section><h2>Public course catalog</h2><div class="grid">'+courses.map(c=>'<article class="card course-card"><h3>'+esc(c.title)+'</h3><p class="muted">'+esc(c.description||"No description")+'</p></article>').join("")+'</div>';
}
function authPage(signup){
  app.innerHTML='<section class="auth-wrap card"><h1>'+(signup?'Create an account':'Welcome back')+'</h1><p class="muted">'+(signup?'Start organizing your coursework.':'Sign in to access your courses and assignments.')+'</p>'+banner()+'<form id="auth-form">'+field("Username","username","","text",'required minlength="3" maxlength="30" pattern="[A-Za-z0-9_]+" autocomplete="username"')+field("Password","password","","password",'required minlength="8" maxlength="128" autocomplete="'+(signup?'new-password':'current-password')+'"')+'<button type="submit">'+(signup?'Create account':'Sign in')+'</button></form><p class="form-note" style="margin-top:18px">'+(signup?'Already registered? <a href="#/login">Sign in</a>':'New here? <a href="#/signup">Create an account</a>')+'</p>'+(!signup?'<button class="secondary" id="demo">Use demo account</button>':'')+'</section>';
  if(flash){message(flash);flash="";}
  document.querySelector("#demo")?.addEventListener("click",()=>{const f=document.querySelector("#auth-form");f.username.value="demo01";f.password.value="DemoPass123!";});
  submitForm("auth-form",async form=>{const data=await api("/auth/"+(signup?"signup":"login"),"POST",Object.fromEntries(form),false);setToken(data.access_token);go("/planner");});
}
async function profile(version){
  const me=await api("/users/me");let p;
  try{p=await api("/profile");}catch(err){if(err.message!=="Profile not found")throw err;p=null;}
  if(version!==routeVersion)return;
  app.innerHTML='<div class="heading"><div><h1>Profile</h1><p class="muted">Manage your account and personal information.</p></div></div>'+banner()+'<div class="profile-grid"><div><section class="card"><h2>Account</h2><p class="muted">User ID: '+me.id+'</p><form id="username-form">'+field("Username","username",me.username,"text",'required minlength="3" maxlength="30" pattern="[A-Za-z0-9_]+"')+'<button type="submit">Update username</button></form></section><section class="card"><h2>Personal details</h2><form id="profile-form">'+field("Display name","display_name",p?.display_name||"","text",'required maxlength="80"')+area("Bio","bio",p?.bio||"")+'<button type="submit">'+(p?"Save profile":"Create profile")+'</button></form>'+(p?'<p><button id="delete-profile" class="danger small">Delete profile</button></p>':'')+'</section></div><div><section class="card"><h2>Change password</h2><form id="password-form">'+field("Current password","current_password","","password",'required minlength="8" maxlength="128" autocomplete="current-password"')+field("New password","new_password","","password",'required minlength="8" maxlength="128" autocomplete="new-password"')+'<button type="submit">Change password</button></form><p class="form-note">Your previous access token is revoked after a password change.</p></section><section class="card"><h2>Delete account</h2><p class="muted">Permanently removes your profile, courses, tasks and tags.</p><button id="delete-account" class="danger">Delete account</button></section></div></div>';
  if(flash){message(flash,true);flash="";}
  submitForm("username-form",async f=>{await api("/users/me","PATCH",Object.fromEntries(f));message("Username updated.",true);});
  submitForm("profile-form",async f=>{await api("/profile",p?"PUT":"POST",Object.fromEntries(f));flash="Profile saved.";render();});
  submitForm("password-form",async f=>{const result=await api("/users/me/password","POST",Object.fromEntries(f));setToken(result.access_token);document.querySelector("#password-form").reset();message("Password changed successfully.",true);});
  document.querySelector("#delete-profile")?.addEventListener("click",async()=>{if(confirm("Delete your personal details?"))try{await api("/profile","DELETE");flash="Profile deleted.";render();}catch(e){message(e.message);}});
  document.querySelector("#delete-account").onclick=async()=>{if(confirm("Permanently delete your account and all your data?"))try{await api("/users/me","DELETE");logout();}catch(e){message(e.message);}};
}
async function planner(version){
  const [courses,tasks,tags,me]=await Promise.all(["/courses","/tasks","/tags","/users/me"].map(path=>api(path)));
  if(version!==routeVersion)return;
  const all={tasks,courses,tags},items=all[tab],current=items.find(x=>x.id===editing);
  const courseName=id=>courses.find(x=>x.id===id)?.title||"Course";
  const tagName=id=>tags.find(x=>x.id===id)?.name||"Tag";
  const cards=items.map(x=>{
    let main="";
    if(tab==="tasks")main='<h3>'+esc(x.title)+'</h3><p class="muted">'+esc(courseName(x.course_id))+' · Due '+esc(x.due_date)+'</p>'+x.tag_ids.map(id=>'<span class="pill">'+esc(tagName(id))+'</span>').join("");
    if(tab==="courses")main='<h3>'+esc(x.title)+'</h3><p class="muted">'+esc(x.description||"No description")+'</p><span class="pill">'+(x.is_public?"Public":"Private")+'</span>';
    if(tab==="tags")main='<h3>'+esc(x.name)+'</h3><p class="muted">'+tasks.filter(t=>t.tag_ids.includes(x.id)).length+' tasks</p>';
    return '<article class="card item '+(tab==="tasks"&&x.completed?"completed":"")+'"><div class="item-main">'+main+'</div><div class="actions">'+(tab==="tasks"?'<button class="secondary small" data-toggle="'+x.id+'">'+(x.completed?"Reopen":"Done")+'</button>':'')+'<button class="secondary small" data-edit="'+x.id+'">Edit</button><button class="danger small" data-delete="'+x.id+'">Delete</button></div></article>';
  }).join("");
  let form="";
  if(tab==="courses")form=field("Course title","title",current?.title,"text",'required maxlength="120"')+area("Description","description",current?.description||"")+'<label class="check"><input type="checkbox" name="is_public" '+(current?.is_public?'checked':'')+'> Show in public catalog</label>';
  if(tab==="tags")form=field("Tag name","name",current?.name,"text",'required maxlength="40"');
  if(tab==="tasks")form=field("Task title","title",current?.title,"text",'required maxlength="120"')+'<label>Course<select name="course_id" required><option value="">Choose a course</option>'+courses.map(c=>'<option value="'+c.id+'" '+(c.id===current?.course_id?'selected':'')+'>'+esc(c.title)+'</option>').join("")+'</select></label>'+field("Due date","due_date",current?.due_date||"","date","required")+'<label>Tags<select name="tag_ids" multiple size="4">'+tags.map(t=>'<option value="'+t.id+'" '+(current?.tag_ids.includes(t.id)?'selected':'')+'>'+esc(t.name)+'</option>').join("")+'</select><span class="form-note">Hold Ctrl / Cmd to select multiple tags.</span></label><label class="check"><input type="checkbox" name="completed" '+(current?.completed?'checked':'')+'> Completed</label>';
  app.innerHTML='<div class="heading"><div><h1>My planner</h1><p class="muted">Welcome, '+esc(me.username)+'. Keep your coursework on track.</p></div></div><div class="stats"><div class="stat"><strong>'+courses.length+'</strong><span>Courses</span></div><div class="stat"><strong>'+tasks.filter(t=>!t.completed).length+'</strong><span>Open tasks</span></div><div class="stat"><strong>'+tasks.filter(t=>t.completed).length+'</strong><span>Completed</span></div></div>'+banner()+'<div class="tabs" aria-label="Planner sections">'+["tasks","courses","tags"].map(t=>'<button class="tab '+(tab===t?"active":"")+'" data-tab="'+t+'">'+t[0].toUpperCase()+t.slice(1)+'</button>').join("")+'</div><div class="workspace"><section class="list">'+(cards||'<div class="card empty">No '+tab+' yet. Add your first record.</div>')+'</section><section class="card"><h2>'+(current?"Edit ":"New ")+tab.slice(0,-1)+'</h2>'+(tab==="tasks"&&!courses.length?'<p class="muted">Create a course before adding a task.</p><button id="add-course">Go to courses</button>':'<form id="record-form">'+form+'<div class="inline"><button type="submit">'+(current?"Save changes":"Create "+tab.slice(0,-1))+'</button>'+(current?'<button type="button" class="secondary" id="cancel">Cancel</button>':'')+'</div></form>')+'</section></div>';
  if(flash){message(flash,true);flash="";}
  document.querySelectorAll("[data-tab]").forEach(b=>b.onclick=()=>{tab=b.dataset.tab;editing=null;render();});
  document.querySelector("#add-course")?.addEventListener("click",()=>{tab="courses";editing=null;render();});
  document.querySelector("#cancel")?.addEventListener("click",()=>{editing=null;render();});
  document.querySelectorAll("[data-edit]").forEach(b=>b.onclick=()=>{editing=Number(b.dataset.edit);render();});
  document.querySelectorAll("[data-delete]").forEach(b=>b.onclick=async()=>{if(!confirm(tab==="courses"?"Delete this course and all its tasks?":"Delete this record?"))return;b.disabled=true;try{await api("/"+tab+"/"+b.dataset.delete,"DELETE");editing=null;flash="Record deleted.";render();}catch(e){message(e.message);b.disabled=false;}});
  document.querySelectorAll("[data-toggle]").forEach(b=>b.onclick=async()=>{b.disabled=true;try{const task=tasks.find(t=>t.id===Number(b.dataset.toggle));await api("/tasks/"+task.id,"PATCH",{completed:!task.completed});flash="Task updated.";render();}catch(e){message(e.message);b.disabled=false;}});
  submitForm("record-form",async f=>{
    let body=Object.fromEntries(f);
    if(tab==="courses")body.is_public=f.has("is_public");
    if(tab==="tasks")body={...body,course_id:Number(f.get("course_id")),completed:f.has("completed"),tag_ids:f.getAll("tag_ids").map(Number)};
    await api("/"+tab+(current?"/"+current.id:""),current?"PUT":"POST",body);
    editing=null;flash=current?"Changes saved.":"Record created.";render();
  });
}
async function render(){
  const version=++routeVersion,p=page();
  if(protectedPages.has(p)&&!token){flash="Sign in to access this page.";go("/login");return;}
  if(token&&(p==="/login"||p==="/signup")){go("/planner");return;}
  navigation();loading();
  try{
    if(p==="/catalog")await catalog(version);
    else if(p==="/login"||p==="/signup")authPage(p==="/signup");
    else if(p==="/profile")await profile(version);
    else if(p==="/planner")await planner(version);
    else go("/catalog");
  }catch(err){if(version===routeVersion && !(protectedPages.has(p)&&!token))errorPage(err);}
}
window.addEventListener("hashchange",()=>{editing=null;render();});
render();
