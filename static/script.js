var mydata={};var pubUid=null;var pc=null;var localStream=null;
function tab(t){
document.querySelectorAll("#auth-screen .tab").forEach(e=>e.classList.remove("active"));
document.querySelectorAll("#auth-screen .form").forEach(e=>e.classList.add("hidden"));
document.getElementById("error").classList.add("hidden");document.getElementById("forgot-reset").classList.add("hidden");
if(t==="login"){document.querySelectorAll("#auth-screen .tab")[0].classList.add("active");document.getElementById("login-form").classList.remove("hidden")}
else if(t==="register"){document.querySelectorAll("#auth-screen .tab")[1].classList.add("active");document.getElementById("register-form").classList.remove("hidden")}
else{document.querySelectorAll("#auth-screen .tab")[2].classList.add("active");document.getElementById("forgot-form").classList.remove("hidden")}}
function err(m){document.getElementById("error").textContent=m;document.getElementById("error").classList.remove("hidden")}

async function doRegister(e){e.preventDefault();
let f=new FormData();f.append("username",document.getElementById("r-user").value);f.append("password",document.getElementById("r-pass").value);
f.append("email",document.getElementById("r-email").value);f.append("secret_question",document.getElementById("r-secret-q").value);
f.append("secret_answer",document.getElementById("r-secret-a").value);f.append("age",document.getElementById("r-age").value);
f.append("gender",document.getElementById("r-gender").value);f.append("orientation",document.getElementById("r-orientation").value);
let p=document.getElementById("r-photo").files[0];if(!p){err("Photo obligatoire");return}
f.append("photo",p);let r=await fetch("/register",{method:"POST",body:f});
if(!r.ok){let d=await r.json();err(d.detail||"Erreur");return}
let d=await r.json();localStorage.setItem("token",d.access_token);goMain(d)}
async function doLogin(e){e.preventDefault();
let f=new FormData();f.append("username",document.getElementById("l-user").value);f.append("password",document.getElementById("l-pass").value);
let r=await fetch("/login",{method:"POST",body:f});
if(!r.ok){let d=await r.json();err(d.detail||"Erreur");return}
let d=await r.json();localStorage.setItem("token",d.access_token);goMain(d)}
async function forgotPassword(e){e.preventDefault();
let f=new FormData();f.append("username",document.getElementById("f-user").value);
let r=await fetch("/forgot-password",{method:"POST",body:f});
if(!r.ok){err("Utilisateur non trouvé");return}
let d=await r.json();document.getElementById("forgot-question").textContent="Question : "+d.question;document.getElementById("forgot-reset").classList.remove("hidden")}
async function resetPassword(){
let f=new FormData();f.append("username",document.getElementById("f-user").value);f.append("answer",document.getElementById("f-answer").value);f.append("new_password",document.getElementById("f-new-pass").value);
let r=await fetch("/reset-password",{method:"POST",body:f});
if(!r.ok){let d=await r.json();err(d.detail);return}
alert("Réinitialisé !");tab("login")}
async function goMain(d){mydata=d;document.getElementById("auth-screen").classList.add("hidden");document.getElementById("main-screen").classList.remove("hidden");updateSidebar();showPage("feed-main");loadAllStories();loadFeed();updateNotifBadge()}
async function logout(){await fetch("/logout",{headers:{"Authorization":"Bearer "+localStorage.getItem("token")}});localStorage.removeItem("token");document.getElementById("auth-screen").classList.remove("hidden");document.getElementById("main-screen").classList.add("hidden");if(chatSocket)chatSocket.close()}

function showPage(p){
document.querySelectorAll(".page").forEach(e=>e.classList.add("hidden"));
document.querySelectorAll(".nav-link").forEach(e=>e.classList.remove("active"));
let el=document.getElementById("page-"+p);if(el)el.classList.remove("hidden");
let links={"feed-main":0,"discover":1,"matches":2,"stories-page":3,"groups":4,"settings":5};
if(links[p]!==undefined)document.querySelectorAll(".nav-link")[links[p]].classList.add("active");
closeSidebar();
if(p==="profile")loadProfile();if(p==="discover")discoverTab("discover");if(p==="matches")loadMatches();
if(p==="travel")loadTravels();if(p==="stories-page")loadAllStories();if(p==="feed-main")loadFeed();
if(p==="blocked")loadBlocked();if(p==="notifications")loadNotifications();if(p==="my-content")myContentTab("posts")}

function toggleSidebar(){document.getElementById("sidebar-left").classList.toggle("open");document.getElementById("overlay").classList.toggle("hidden")}
function closeSidebar(){document.getElementById("sidebar-left").classList.remove("open");document.getElementById("overlay").classList.add("hidden")}
async function updateSidebar(){
document.getElementById("sidebar-avatar").src=mydata.photo_profile||"";document.getElementById("sidebar-name").textContent=mydata.username;
document.getElementById("sidebar-badge").textContent=mydata.badge||"";document.getElementById("sidebar-badge").className="badge "+(mydata.badge||"Nouveau");
document.getElementById("feed-avatar").src=mydata.photo_profile||"";document.getElementById("post-preview-avatar").src=mydata.photo_profile||"";
document.getElementById("post-preview-name").textContent=mydata.username}

async function loadProfile(){
let t=localStorage.getItem("token");if(!t)return;
let r=await fetch("/me",{headers:{"Authorization":"Bearer "+t}});if(!r.ok){logout();return}
let d=await r.json();mydata=d;
document.getElementById("prof-pic").src=d.photo_profile||"";document.getElementById("prof-name").textContent=d.username;
document.getElementById("prof-bio").textContent=d.bio||"";document.getElementById("prof-status").textContent=d.is_online?"En ligne":"Vu le "+new Date(d.last_seen).toLocaleString();
document.getElementById("prof-status-dot").textContent=d.is_online?"🟢":"⚫";
document.getElementById("prof-age-gender").textContent=d.age+" ans · "+d.gender;
document.getElementById("prof-orientation").textContent=d.orientation;document.getElementById("prof-interests").textContent=d.interests?"🏷️ "+d.interests:"";
document.getElementById("prof-city-display").textContent="Ma ville";document.getElementById("prof-badge-display").textContent=d.badge;
document.getElementById("prof-badge-display").className="badge "+d.badge;updateSidebar();sessionStorage.setItem("profile",JSON.stringify(d))}

async function showPublicProfile(uid){pubUid=uid;
let r=await fetch("/user/"+uid);let d=await r.json();
document.querySelectorAll(".page").forEach(e=>e.classList.add("hidden"));document.getElementById("page-public-profile").classList.remove("hidden");
document.getElementById("pub-pic").src=d.photo_profile||"";document.getElementById("pub-name").textContent=d.username;
document.getElementById("pub-status").textContent=d.is_online?"🟢 En ligne":"⚫ Vu le "+new Date(d.last_seen).toLocaleString();
document.getElementById("pub-bio").textContent=d.bio||"";document.getElementById("pub-city").textContent=d.city?"📍 "+d.city:"";
document.getElementById("pub-age-gender").textContent=d.age+" ans · "+d.gender;
document.getElementById("pub-interests").textContent=d.interests?"🏷️ "+d.interests:"";
document.getElementById("pub-badge").textContent=d.badge;document.getElementById("pub-badge").className="badge "+d.badge;
document.getElementById("compat-score").innerHTML=""}
async function showCompatibility(uid){let t=localStorage.getItem("token");let r=await fetch("/compatibility/"+uid,{headers:{"Authorization":"Bearer "+t}});let d=await r.json();document.getElementById("compat-score").textContent=d.score+"% compatible"}
async function openChatFromProfile(uid){let r=await fetch("/user/"+uid);let d=await r.json();openChat(uid,d.username)}

function showEditProfile(){
let d=JSON.parse(sessionStorage.getItem("profile")||"{}");
document.getElementById("e-bio").value=d.bio||"";document.getElementById("e-interests").value=d.interests||"";document.getElementById("e-age").value=d.age||"";
document.getElementById("e-gender").value=d.gender||"";document.getElementById("e-orientation").value=d.orientation||"";document.getElementById("e-email").value=d.email||"";
document.getElementById("e-secret-q").value=d.secret_question||"";document.getElementById("e-pref-age-min").value=d.pref_age_min||18;
document.getElementById("e-pref-age-max").value=d.pref_age_max||99;document.getElementById("e-pref-gender").value=d.pref_gender||"les_deux";showPage("edit")}
async function saveProfile(e){e.preventDefault();
let t=localStorage.getItem("token");let f=new FormData();
let ids=["e-bio","e-interests","e-age","e-gender","e-orientation","e-email","e-secret-q","e-secret-a","e-pref-age-min","e-pref-age-max","e-pref-gender"];
let kys=["bio","interests","age","gender","orientation","email","secret_question","secret_answer","pref_age_min","pref_age_max","pref_gender"];
for(let i=0;i<ids.length;i++){let v=document.getElementById(ids[i]).value;if(v)f.append(kys[i],v)}
let p=document.getElementById("e-photo").files[0];if(p)f.append("photo",p);
let r=await fetch("/profile",{method:"PUT",headers:{"Authorization":"Bearer "+t},body:f});
if(!r.ok){alert(await r.json().then(d=>d.detail));return}showPage("profile")}
async function setTravel(e){e.preventDefault();let t=localStorage.getItem("token");let f=new FormData();f.append("city",document.getElementById("t-city").value);await fetch("/travel",{method:"POST",headers:{"Authorization":"Bearer "+t},body:f});alert("OK !");loadTravels()}
async function loadTravels(){let r=await fetch("/travels");let data=await r.json();let html="";for(let x of data){html+='<div class="profile-card"><div class="info"><strong>'+x.username+'</strong><p>📍 '+x.city+'</p></div></div>'}document.getElementById("travels-list").innerHTML=html}
async function saveQuiz(e){e.preventDefault();let t=localStorage.getItem("token");let f=new FormData();["q1","q2","q3","q4","q5"].forEach(id=>f.append(id,document.getElementById(id).value));await fetch("/quiz",{method:"POST",headers:{"Authorization":"Bearer "+t},body:f});alert("Quiz enregistré !");showPage("profile")}
async function checkBadges(){let t=localStorage.getItem("token");let r=await fetch("/check-badges",{method:"POST",headers:{"Authorization":"Bearer "+t}});let d=await r.json();alert("Badge : "+d.badge);loadProfile()}
async function createGroup(e){e.preventDefault();let t=localStorage.getItem("token");let f=new FormData();f.append("name",document.getElementById("g-name").value);await fetch("/group",{method:"POST",headers:{"Authorization":"Bearer "+t},body:f});alert("Groupe créé !");showPage("profile")}

function discoverTab(t){
document.querySelectorAll("#page-discover .tab").forEach(e=>e.classList.remove("active"));
["discover-sub-profiles","discover-sub-posts","discover-sub-top"].forEach(id=>document.getElementById(id).classList.add("hidden"));
if(t==="discover"){document.querySelectorAll("#page-discover .tab")[0].classList.add("active");document.getElementById("discover-sub-profiles").classList.remove("hidden");loadDiscover()}
if(t==="posts"){document.querySelectorAll("#page-discover .tab")[1].classList.add("active");document.getElementById("discover-sub-posts").classList.remove("hidden");loadPosts()}
if(t==="top"){document.querySelectorAll("#page-discover .tab")[2].classList.add("active");document.getElementById("discover-sub-top").classList.remove("hidden");loadTop()}}

async function loadDiscover(){
let t=localStorage.getItem("token");let q=document.getElementById("search-input")?.value||"";
let r=await fetch("/discover?search="+encodeURIComponent(q),{headers:{"Authorization":"Bearer "+t}});if(!r.ok)return;
let users=await r.json();let html="";if(users.length===0)html='<div style="color:#71717a;padding:2rem;text-align:center">Aucun profil</div>';
for(let u of users){html+='<div class="profile-card"><img src="'+u.photo_profile+'" onclick="openFullscreen(\''+u.photo_profile+'\')"><div class="info"><strong onclick="showPublicProfile('+u.id+')">'+u.username+'</strong> '+(u.is_online?'🟢':'⚫')+', '+u.age+(u.city?' 📍'+u.city:'')+'<p>'+u.bio+'</p>';if(u.interests)html+='<p>🏷️ '+u.interests+'</p>';if(u.badge)html+='<span class="badge '+u.badge+'">'+u.badge+'</span>';if(u.liked)html+='<p style="color:#ec4899">❤️ Liké</p>';html+='</div>';if(!u.liked)html+='<button onclick="likeUser('+u.id+')">❤️</button>';html+='</div>'}document.getElementById("discover-list").innerHTML=html}
async function likeUser(uid){let t=localStorage.getItem("token");let r=await fetch("/like/"+uid,{method:"POST",headers:{"Authorization":"Bearer "+t}});if(!r.ok)return;let d=await r.json();if(d.match){alert("💜 Match avec "+d.match_username+" !");showPage("matches")}else{alert("❤️ Like !")}loadDiscover()}
async function loadMatches(){let t=localStorage.getItem("token");let r=await fetch("/matches",{headers:{"Authorization":"Bearer "+t}});if(!r.ok)return;let users=await r.json();let html="";if(users.length===0)html='<div style="color:#71717a;text-align:center;padding:2rem">Aucun match</div>';for(let u of users){html+='<div class="profile-card"><img src="'+u.photo_profile+'" onclick="openFullscreen(\''+u.photo_profile+'\')"><div class="info"><strong onclick="showPublicProfile('+u.id+')">'+u.username+'</strong> '+(u.is_online?'🟢':'⚫')+', '+u.age+'<p>'+u.bio+'</p></div><button onclick="openChat('+u.id+',\''+u.username+'\')">💬</button></div>'}document.getElementById("matches-list").innerHTML=html}

async function loadPosts(){let t=localStorage.getItem("token");let r=await fetch("/posts",{headers:{"Authorization":"Bearer "+t}});if(!r.ok)return;let p=await r.json();let html="";if(p.length===0)html='<div style="color:#71717a;text-align:center;padding:2rem">Aucun post</div>';for(let x of p){html+='<div class="post-card"><img src="'+x.image+'" onclick="openFullscreen(\''+x.image+'\')"><div class="post-info"><strong onclick="showPublicProfile('+x.user_id+')">'+x.username+'</strong><p>'+x.caption+'</p></div><div class="post-actions"><button onclick="togglePostLike('+x.id+')">'+(x.liked?'❤️':'🤍')+'</button><span style="font-size:.8rem;color:#a1a1aa">'+x.likes+'</span></div></div>'}document.getElementById("posts-list").innerHTML=html}
async function togglePostLike(pid){let t=localStorage.getItem("token");await fetch("/like-post/"+pid,{method:"POST",headers:{"Authorization":"Bearer "+t}});loadPosts();loadFeed()}

async function createPost(e){e.preventDefault();let t=localStorage.getItem("token");let f=new FormData();f.append("caption",document.getElementById("post-caption").value);f.append("photo",document.getElementById("post-photo").files[0]);await fetch("/post",{method:"POST",headers:{"Authorization":"Bearer "+t},body:f});alert("Post publié !");showPage("feed-main");loadFeed()}
async function deletePost(pid){if(!confirm("Supprimer ce post ?"))return;let t=localStorage.getItem("token");await fetch("/post/"+pid,{method:"DELETE",headers:{"Authorization":"Bearer "+t}});showPage("my-content");myContentTab("posts")}

async function loadFeed(){let t=localStorage.getItem("token");let r=await fetch("/feed",{headers:{"Authorization":"Bearer "+t}});if(!r.ok)return;let items=await r.json();let html="";if(items.length===0)html='<div style="color:#71717a;text-align:center;padding:2rem">Aucune actualité</div>';for(let i of items){if(i.type==="story"){if(i.is_video)html+='<div class="feed-item"><video src="'+i.image+'" onclick="openFullscreen(\''+i.image+'\',true)" style="width:100%;max-height:300px;object-fit:cover"></video><div class="feed-info"><strong onclick="showPublicProfile('+i.user_id+')">'+i.username+'</strong><p>📸 Story · '+i.likes+' ❤️</p></div></div>';else html+='<div class="feed-item"><img src="'+i.image+'" onclick="openFullscreen(\''+i.image+'\')"><div class="feed-info"><strong onclick="showPublicProfile('+i.user_id+')">'+i.username+'</strong><p>📸 Story · '+i.likes+' ❤️</p></div></div>'}else html+='<div class="post-card"><img src="'+i.image+'" onclick="openFullscreen(\''+i.image+'\')"><div class="post-info"><strong onclick="showPublicProfile('+i.user_id+')">'+i.username+'</strong><p>'+i.caption+'</p></div><div class="post-actions"><button onclick="togglePostLike('+i.id+')">'+(i.liked?'❤️':'🤍')+'</button><span style="font-size:.8rem;color:#a1a1aa">'+i.likes+'</span></div></div>'}document.getElementById("feed-list").innerHTML=html}
async function loadTop(){let r=await fetch("/top-profiles");let data=await r.json();let html="";for(let u of data){html+='<div class="profile-card"><img src="'+u.photo_profile+'" onclick="openFullscreen(\''+u.photo_profile+'\')"><div class="info"><strong onclick="showPublicProfile('+u.id+')">'+u.username+'</strong><span class="badge '+u.badge+'">'+u.badge+'</span><p>'+u.likes+' ❤️</p></div></div>'}document.getElementById("top-list").innerHTML=html}

async function loadAllStories(){let t=localStorage.getItem("token");let r=await fetch("/stories",{headers:{"Authorization":"Bearer "+t}});if(!r.ok)return;let s=await r.json();let html="";for(let x of s){if(x.is_video)html+='<div class="story-card" onclick="openFullscreen(\''+x.image+'\',true)"><video src="'+x.image+'" muted></video></div>';else html+='<div class="story-card" onclick="openFullscreen(\''+x.image+'\')"><img src="'+x.image+'"></div>'}document.getElementById("all-stories-list").innerHTML=html}
async function loadMyStoriesPage(){let t=localStorage.getItem("token");let r=await fetch("/my-stories",{headers:{"Authorization":"Bearer "+t}});if(!r.ok)return;let s=await r.json();let html="";if(s.length===0)html='<div style="color:#71717a">Aucune</div>';for(let x of s){if(x.is_video)html+='<div class="story-card" onclick="openFullscreen(\''+x.image+'\',true)"><video src="'+x.image+'" muted></video><button class="btn-delete" style="position:absolute;top:2px;right:2px;font-size:.5rem" onclick="event.stopPropagation();deleteStory('+x.id+')">✕</button></div>';else html+='<div class="story-card" onclick="openFullscreen(\''+x.image+'\')"><img src="'+x.image+'"><button class="btn-delete" style="position:absolute;top:2px;right:2px;font-size:.5rem" onclick="event.stopPropagation();deleteStory('+x.id+')">✕</button></div>'}document.getElementById("all-stories-list").innerHTML=html}
async function postStory(e){e.preventDefault();let t=localStorage.getItem("token");let f=new FormData();let p=document.getElementById("story-photo").files[0];f.append("photo",p);f.append("is_video",p.type.startsWith("video")?1:0);await fetch("/story",{method:"POST",headers:{"Authorization":"Bearer "+t},body:f});alert("Publié !");showPage("stories-page");loadAllStories()}
async function deleteStory(sid){if(!confirm("Supprimer ?"))return;let t=localStorage.getItem("token");await fetch("/story/"+sid,{method:"DELETE",headers:{"Authorization":"Bearer "+t}});loadAllStories();loadMyStoriesPage()}

function myContentTab(t){
document.querySelectorAll("#page-my-content .tab").forEach(e=>e.classList.remove("active"));
document.getElementById("my-posts-list").classList.add("hidden");document.getElementById("my-stories-list").classList.add("hidden");
if(t==="posts"){document.querySelectorAll("#page-my-content .tab")[0].classList.add("active");document.getElementById("my-posts-list").classList.remove("hidden");loadMyPostsInline()}
else{document.querySelectorAll("#page-my-content .tab")[1].classList.add("active");document.getElementById("my-stories-list").classList.remove("hidden");loadMyStoriesInline()}}
async function loadMyPostsInline(){let t=localStorage.getItem("token");let r=await fetch("/my-posts",{headers:{"Authorization":"Bearer "+t}});if(!r.ok)return;let p=await r.json();let html="";if(p.length===0)html='<div style="color:#71717a">Aucun post</div>';for(let x of p){html+='<div class="post-card"><img src="'+x.image+'" onclick="openFullscreen(\''+x.image+'\')"><div class="post-info"><strong>Moi</strong><p>'+x.caption+'</p></div><div class="post-actions"><span>'+x.likes+' ❤️</span><button class="btn-delete" onclick="deletePost('+x.id+')">🗑</button></div></div>'}document.getElementById("my-posts-list").innerHTML=html}
async function loadMyStoriesInline(){let t=localStorage.getItem("token");let r=await fetch("/my-stories",{headers:{"Authorization":"Bearer "+t}});if(!r.ok)return;let s=await r.json();let html="";if(s.length===0)html='<div style="color:#71717a">Aucune</div>';for(let x of s){if(x.is_video)html+='<div class="story-card" onclick="openFullscreen(\''+x.image+'\',true)"><video src="'+x.image+'" muted></video></div>';else html+='<div class="story-card" onclick="openFullscreen(\''+x.image+'\')"><img src="'+x.image+'"></div>'}document.getElementById("my-stories-list").innerHTML=html}

function openFullscreen(src,isVideo=false){
document.getElementById("fullscreen-img").style.display=isVideo?"none":"block";document.getElementById("fullscreen-video").style.display=isVideo?"block":"none";
if(isVideo){document.getElementById("fullscreen-video").src=src;document.getElementById("fullscreen-video").play()}
else document.getElementById("fullscreen-img").src=src;
document.getElementById("fullscreen-modal").classList.remove("hidden")}
function closeFullscreen(){document.getElementById("fullscreen-video").pause();document.getElementById("fullscreen-modal").classList.add("hidden")}

async function shareMusicProfile(uid){let link=prompt("Lien Spotify/YouTube :");if(!link)return;let t=localStorage.getItem("token");let f=new FormData();f.append("match_id",uid);f.append("link",link);await fetch("/music",{method:"POST",headers:{"Authorization":"Bearer "+t},body:f});alert("Musique partagée !")}
async function blockUser(uid){let t=localStorage.getItem("token");await fetch("/block/"+uid,{method:"POST",headers:{"Authorization":"Bearer "+t}});alert("Bloqué");history.back()}
async function reportUser(uid){let reason=prompt("Raison :");let t=localStorage.getItem("token");let f=new FormData();f.append("reported_id",uid);f.append("reason",reason||"");await fetch("/report",{method:"POST",headers:{"Authorization":"Bearer "+t},body:f});alert("Signalé");history.back()}
async function proposeDate(uid){let place=prompt("Lieu :");let time=prompt("Heure :");let t=localStorage.getItem("token");let f=new FormData();f.append("to_user_id",uid);f.append("place",place||"");f.append("time",time||"");await fetch("/date-proposal",{method:"POST",headers:{"Authorization":"Bearer "+t},body:f});alert("Rencard proposé !")}
function toggleTheme(){document.body.classList.toggle("light");localStorage.setItem("theme",document.body.classList.contains("light")?"light":"dark")}
async function loadBlocked(){let t=localStorage.getItem("token");let r=await fetch("/me",{headers:{"Authorization":"Bearer "+t}});let d=await r.json();let blocked=(d.blocked_users||"").split(",").filter(x=>x);let html="";if(blocked.length===0)html="<p style='color:#71717a'>Aucun</p>";for(let id of blocked){try{let ur=await fetch("/user/"+id);let u=await ur.json();html+='<div class="profile-card"><img src="'+u.photo_profile+'"><div class="info"><strong>'+u.username+'</strong></div></div>'}catch(e){}}document.getElementById("blocked-list").innerHTML=html}

async function loadNotifications(){
let t=localStorage.getItem("token");let r=await fetch("/notifications",{headers:{"Authorization":"Bearer "+t}});let notifs=await r.json();let html="";
if(notifs.length===0)html='<div style="color:#71717a;text-align:center;padding:2rem">Aucune notification</div>';
for(let n of notifs){html+='<div class="glass-card" style="opacity:'+(n.read?'0.5':'1')+'"><strong>'+n.from_username+'</strong><p style="font-size:.8rem">'+n.content+'</p><small style="color:#555">'+new Date(n.created_at).toLocaleString()+'</small></div>'}
document.getElementById("notifications-list").innerHTML=html}

async function updateNotifBadge(){
let t=localStorage.getItem("token");let r=await fetch("/unread-count",{headers:{"Authorization":"Bearer "+t}});let d=await r.json();
let badge=document.getElementById("notif-badge");if(d.count>0){badge.textContent=d.count;badge.classList.remove("hidden")}else badge.classList.add("hidden")}
setInterval(updateNotifBadge,5000);

function playNotifSound(){try{let ctx=new AudioContext();let o=ctx.createOscillator();let g=ctx.createGain();o.connect(g);g.connect(ctx.destination);o.frequency.value=800;g.gain.value=0.08;o.start();o.stop(ctx.currentTime+0.1)}catch(e){}}
function showToast(msg){let t=document.createElement("div");t.className="notif-toast";t.textContent=msg;document.body.appendChild(t);setTimeout(()=>t.remove(),3000);playNotifSound()}

async function deleteAccount(){
if(!confirm("ATTENTION : Supprimer définitivement votre compte ? Cette action est irréversible. Tous vos messages, posts, stories et données seront effacés."))return;
if(!confirm("Dernière confirmation. Supprimer le compte ?"))return;
let t=localStorage.getItem("token");
let r=await fetch("/delete-account",{method:"DELETE",headers:{"Authorization":"Bearer "+t}});
if(r.ok){alert("Compte supprimé.");localStorage.removeItem("token");location.reload()}
else alert("Erreur lors de la suppression")}

var chatSocket=null;var chatUserId=null;var myUserId=null;var myUsername="";var isRecording=false;var mediaRecorder=null;
async function openChat(uid,uname){
chatUserId=uid;myUserId=mydata.id;myUsername=mydata.username;
document.querySelectorAll(".page").forEach(e=>e.classList.add("hidden"));document.getElementById("page-chat").classList.remove("hidden");
document.getElementById("chat-username").textContent=uname;document.getElementById("chat-messages").innerHTML="";
let r=await fetch("/messages/"+uid,{headers:{"Authorization":"Bearer "+localStorage.getItem("token")}});let msgs=await r.json();
for(let m of msgs)addMessage(m.id,m.username,m.message,m.from===mydata.id,m.type,m.seen,m.reaction,m.ephemeral);
if(chatSocket)chatSocket.close();chatSocket=new WebSocket("ws://"+location.host+"/ws/"+myUserId);
chatSocket.onmessage=function(e){let d=JSON.parse(e.data);
if(d.type==="typing"){document.getElementById("typing-indicator").style.display=d.typing?"block":"none";document.getElementById("typing-indicator").textContent=d.typing?d.username+" écrit...":""}
else if(d.type==="seen"){document.querySelectorAll(".msg.mine .seen").forEach(s=>s.textContent="Vu")}
else if(d.type==="reaction"){let el=document.querySelector('[data-id="'+d.message_id+'"]');if(el){let r=el.querySelector(".reaction");if(r)r.textContent=d.emoji;else{let s=document.createElement("span");s.className="reaction";s.textContent=d.emoji;el.appendChild(s)}}}
else if(d.type==="voice"){addMessage(0,d.username,"",false,"voice",0,"")}
else if(d.type==="webrtc_signal"){handleSignal(d.data)}
else{addMessage(0,d.username,d.message,d.from===myUserId,"text",0,"",d.ephemeral);showToast("💬 Nouveau message de "+d.username)}}
fetch("/read-notifications",{method:"POST",headers:{"Authorization":"Bearer "+localStorage.getItem("token")}});updateNotifBadge()}

function addMessage(id,user,msg,mine,type,seen,reaction,ephemeral){
let div=document.createElement("div");div.className="msg "+(mine?"mine":"other");div.setAttribute("data-id",id||"");
if(type==="music")div.innerHTML="<strong>"+user+"</strong><br>🎵 <a href='"+msg+"' target='_blank'>Écouter</a>";
else if(type==="voice")div.innerHTML="<strong>"+user+"</strong><br><audio controls src='"+msg+"'></audio>";
else div.innerHTML="<strong>"+user+"</strong><br>"+msg;
if(ephemeral){div.style.opacity="0.7";div.innerHTML+=' <span style="font-size:.6rem">⏳</span>';setTimeout(()=>{div.style.display="none"},10000)}
if(reaction){let s=document.createElement("span");s.className="reaction";s.textContent=reaction;div.appendChild(s)}
if(mine&&seen){let s=document.createElement("div");s.className="seen";s.textContent="Vu";div.appendChild(s)}
div.oncontextmenu=function(e){e.preventDefault();let em=prompt("Émoji :");if(em&&chatSocket)chatSocket.send(JSON.stringify({type:"reaction",to:chatUserId,message_id:id,emoji:em,username:myUsername}))};
document.getElementById("chat-messages").appendChild(div);document.getElementById("chat-messages").scrollTop=99999}
function sendMessage(){let i=document.getElementById("chat-input");let m=i.value.trim();if(!m)return;chatSocket.send(JSON.stringify({type:"message",to:chatUserId,message:m,username:myUsername,ephemeral:window._eph?1:0}));addMessage(0,myUsername,m,true,"text",0,"",window._eph?1:0);i.value="";window._eph=0}
function sendTyping(){if(chatSocket)chatSocket.send(JSON.stringify({type:"typing",to:chatUserId,typing:true,username:myUsername}));clearTimeout(window._tt);window._tt=setTimeout(()=>{if(chatSocket)chatSocket.send(JSON.stringify({type:"typing",to:chatUserId,typing:false,username:myUsername}))},1000)}
function promptMusic(){let link=prompt("Lien :");if(!link)return;chatSocket.send(JSON.stringify({type:"message",to:chatUserId,message:link,username:myUsername}));addMessage(0,myUsername,link,true,"music",0,"")}
function promptPoll(){let q=prompt("Question :");let o=prompt("Options (|) :");if(!q)return;chatSocket.send(JSON.stringify({type:"poll",to:chatUserId,question:q,options:o,username:myUsername}))}
function promptTranslate(){let m=prompt("Message :");let l=prompt("Langue :","fr");if(!m)return;chatSocket.send(JSON.stringify({type:"translate",to:chatUserId,message:m,lang:l,username:myUsername}))}
function promptEphemeral(){window._eph=1;alert("Message éphémère activé (10s)")}
async function startVoice(){
if(!navigator.mediaDevices){alert("Audio non supporté");return}
if(isRecording){mediaRecorder.stop();isRecording=false;document.getElementById("voice-btn").classList.remove("recording");document.getElementById("voice-btn").textContent="🎤";return}
try{let stream=await navigator.mediaDevices.getUserMedia({audio:true});mediaRecorder=new MediaRecorder(stream);let chunks=[];mediaRecorder.ondataavailable=e=>chunks.push(e.data);mediaRecorder.onstop=()=>{let blob=new Blob(chunks,{type:"audio/webm"});let reader=new FileReader();reader.onload=()=>{chatSocket.send(JSON.stringify({type:"voice",to:chatUserId,audio:reader.result,username:myUsername}));addMessage(0,myUsername,"",true,"voice",0,"")};reader.readAsDataURL(blob)};mediaRecorder.start();isRecording=true;document.getElementById("voice-btn").classList.add("recording");document.getElementById("voice-btn").textContent="⏹"}catch(e){alert("Micro non disponible")}}
async function startCall(){
try{localStream=await navigator.mediaDevices.getUserMedia({video:true,audio:true});document.getElementById("local-video").srcObject=localStream;document.getElementById("local-video").style.display="block";pc=new RTCPeerConnection({iceServers:[{urls:"stun:stun.l.google.com:19302"}]});localStream.getTracks().forEach(t=>pc.addTrack(t,localStream));pc.onicecandidate=e=>{if(e.candidate)chatSocket.send(JSON.stringify({type:"webrtc_signal",to:chatUserId,data:{candidate:e.candidate},username:myUsername}))};pc.ontrack=e=>{document.getElementById("remote-video").srcObject=e.streams[0];document.getElementById("remote-video").style.display="block"};let offer=await pc.createOffer();await pc.setLocalDescription(offer);chatSocket.send(JSON.stringify({type:"webrtc_signal",to:chatUserId,data:{offer:offer},username:myUsername}))}catch(e){alert("Appel vidéo non supporté")}}
async function handleSignal(data){
if(!pc){pc=new RTCPeerConnection({iceServers:[{urls:"stun:stun.l.google.com:19302"}]});pc.onicecandidate=e=>{if(e.candidate)chatSocket.send(JSON.stringify({type:"webrtc_signal",to:chatUserId,data:{candidate:e.candidate},username:myUsername}))};pc.ontrack=e=>{document.getElementById("remote-video").srcObject=e.streams[0];document.getElementById("remote-video").style.display="block"}}
if(data.offer){await pc.setRemoteDescription(data.offer);let answer=await pc.createAnswer();await pc.setLocalDescription(answer);chatSocket.send(JSON.stringify({type:"webrtc_signal",to:chatUserId,data:{answer:answer},username:myUsername}))}
else if(data.answer){await pc.setRemoteDescription(data.answer)}
else if(data.candidate){await pc.addIceCandidate(data.candidate)}}
function saveChat(){fetch("/save-conversation/"+chatUserId,{method:"POST",headers:{"Authorization":"Bearer "+localStorage.getItem("token")}});alert("Sauvegardé !")}
function deleteChat(){if(confirm("Supprimer ?")){fetch("/delete-conversation/"+chatUserId,{method:"DELETE",headers:{"Authorization":"Bearer "+localStorage.getItem("token")}});showPage("matches")}}
function closeChat(){if(chatSocket)chatSocket.close();if(pc)pc.close();pc=null;document.getElementById("local-video").style.display="none";document.getElementById("remote-video").style.display="none";showPage("matches")}
function gameRPS(){let c=["✊ Pierre","✋ Papier","✌ Ciseaux"];let m="🎮 "+c[Math.floor(Math.random()*3)];chatSocket.send(JSON.stringify({type:"message",to:chatUserId,message:m,username:myUsername}));addMessage(0,myUsername,m,true,"text",0,"")}
function gameQuestion(){let q=["Film préféré ?","Plage ou montagne ?","Thé ou café ?","Chien ou chat ?","Netflix ou sport ?","Voyage ou maison ?"];let m="❓ "+q[Math.floor(Math.random()*q.length)];chatSocket.send(JSON.stringify({type:"message",to:chatUserId,message:m,username:myUsername}));addMessage(0,myUsername,m,true,"text",0,"")}

window.onload=async()=>{
let th=localStorage.getItem("theme");if(th==="light")document.body.classList.add("light");
let t=localStorage.getItem("token");
if(t){let r=await fetch("/me",{headers:{"Authorization":"Bearer "+t}});
if(r.ok){mydata=await r.json();document.getElementById("auth-screen").classList.add("hidden");document.getElementById("main-screen").classList.remove("hidden");updateSidebar();showPage("feed-main");loadAllStories();loadFeed();updateNotifBadge()}
else localStorage.removeItem("token")}}
