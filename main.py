from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, WebSocket
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from database import *
from auth import hash_pwd, check_pwd, create_token, current_user
from chat import manager
from datetime import datetime, timedelta
from deep_translator import GoogleTranslator
import os, uuid

app = FastAPI(title="Glance")
UPLOAD = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD, exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

@app.get("/", response_class=HTMLResponse)
def home():
    with open("static/index.html", encoding="utf-8") as f: return f.read()

@app.post("/register")
async def register(username: str = Form(...), password: str = Form(...), email: str = Form(""), secret_question: str = Form(""), secret_answer: str = Form(""), age: int = Form(...), gender: str = Form(...), orientation: str = Form(...), photo: UploadFile = File(...), db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == username).first(): raise HTTPException(400, "Pseudo déjà pris")
    if not photo or not photo.filename: raise HTTPException(400, "Photo obligatoire")
    ext = os.path.splitext(photo.filename)[1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp", ".mp4"): raise HTTPException(400, "Format invalide")
    fname = f"{uuid.uuid4().hex}{ext}"
    content = await photo.read()
    if len(content) > 10_000_000: raise HTTPException(400, "Trop lourd")
    with open(os.path.join(UPLOAD, fname), "wb") as f: f.write(content)
    user = User(username=username, password_hash=hash_pwd(password), email=email, secret_question=secret_question,
                secret_answer=hash_pwd(secret_answer.lower()) if secret_answer else "", age=age, gender=gender,
                orientation=orientation, photo_profile=f"/uploads/{fname}")
    db.add(user); db.commit(); db.refresh(user)
    return {"access_token": create_token({"sub": user.id}), "username": user.username, "photo": user.photo_profile}

@app.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form.username).first()
    if not user or not check_pwd(form.password, user.password_hash): raise HTTPException(400, "Identifiants incorrects")
    user.is_online = 1; user.last_seen = datetime.utcnow(); db.commit()
    return {"access_token": create_token({"sub": user.id}), "username": user.username, "photo": user.photo_profile}

@app.get("/logout")
def logout(user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.is_online = 0; user.last_seen = datetime.utcnow(); db.commit()
    return {"message": "OK"}

@app.post("/forgot-password")
def forgot_password(username: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == username).first()
    if not user: raise HTTPException(404, "Non trouvé")
    return {"question": user.secret_question or "Aucune"}

@app.post("/reset-password")
def reset_password(username: str = Form(...), answer: str = Form(...), new_password: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == username).first()
    if not user or not user.secret_answer or not check_pwd(answer.lower(), user.secret_answer): raise HTTPException(400, "Réponse incorrecte")
    user.password_hash = hash_pwd(new_password); db.commit()
    return {"message": "OK"}

@app.get("/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "username": user.username, "email": user.email, "age": user.age, "gender": user.gender,
            "orientation": user.orientation, "bio": user.bio, "interests": user.interests, "photo_profile": user.photo_profile,
            "badge": user.badge, "is_online": user.is_online, "last_seen": user.last_seen.isoformat(), "theme": user.theme,
            "blocked_users": user.blocked_users, "pref_age_min": user.pref_age_min, "pref_age_max": user.pref_age_max,
            "pref_gender": user.pref_gender, "is_active": user.is_active}

@app.get("/user/{uid}")
def get_user(uid: int, db: Session = Depends(get_db)):
    u = db.query(User).filter(User.id == uid).first()
    if not u: raise HTTPException(404, "Non trouvé")
    t = db.query(Travel).filter(Travel.user_id == uid).first()
    return {"id": u.id, "username": u.username, "age": u.age, "gender": u.gender, "orientation": u.orientation,
            "bio": u.bio, "interests": u.interests, "photo_profile": u.photo_profile, "badge": u.badge,
            "is_online": u.is_online, "last_seen": u.last_seen.isoformat(), "city": t.city if t else ""}

@app.put("/profile")
async def update_profile(bio: str = Form(None), interests: str = Form(None), age: int = Form(None), gender: str = Form(None),
                          orientation: str = Form(None), email: str = Form(None), secret_question: str = Form(None),
                          secret_answer: str = Form(None), theme: str = Form(None), pref_age_min: int = Form(None),
                          pref_age_max: int = Form(None), pref_gender: str = Form(None), photo: UploadFile = File(None),
                          user: User = Depends(current_user), db: Session = Depends(get_db)):
    for f, v in {"bio": bio, "interests": interests, "age": age, "gender": gender, "orientation": orientation,
                  "email": email, "secret_question": secret_question, "theme": theme, "pref_age_min": pref_age_min,
                  "pref_age_max": pref_age_max, "pref_gender": pref_gender}.items():
        if v is not None: setattr(user, f, v)
    if secret_answer: user.secret_answer = hash_pwd(secret_answer.lower())
    if photo and photo.filename:
        ext = os.path.splitext(photo.filename)[1].lower()
        if ext not in (".jpg", ".jpeg", ".png", ".webp"): raise HTTPException(400, "Format invalide")
        fname = f"{uuid.uuid4().hex}{ext}"
        with open(os.path.join(UPLOAD, fname), "wb") as f: f.write(await photo.read())
        old = os.path.join(os.path.dirname(__file__), (user.photo_profile or "").lstrip("/"))
        if os.path.exists(old): os.remove(old)
        user.photo_profile = f"/uploads/{fname}"
    db.commit(); return {"message": "OK"}

@app.get("/discover")
def discover(search: str = "", user: User = Depends(current_user), db: Session = Depends(get_db)):
    blocked = [int(x) for x in (user.blocked_users or "").split(",") if x]
    users = db.query(User).filter(User.id != user.id, User.is_active == 1, ~User.id.in_(blocked)).all()
    if search: users = [u for u in users if search.lower() in u.username.lower()]
    liked = [l.to_user_id for l in db.query(Like).filter(Like.from_user_id == user.id).all()]
    r = []
    for u in users:
        if user.pref_gender == "homme" and u.gender != "homme": continue
        if user.pref_gender == "femme" and u.gender != "femme": continue
        if u.age < (user.pref_age_min or 18) or u.age > (user.pref_age_max or 99): continue
        if u.orientation == "homme" and user.gender != "homme": continue
        if u.orientation == "femme" and user.gender != "femme": continue
        t = db.query(Travel).filter(Travel.user_id == u.id).first()
        r.append({"id": u.id, "username": u.username, "age": u.age, "bio": u.bio, "interests": u.interests,
                   "photo_profile": u.photo_profile, "badge": u.badge, "is_online": u.is_online,
                   "city": t.city if t else "", "liked": u.id in liked})
    return r

@app.post("/like/{tid}")
def like_user(tid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    t = db.query(User).filter(User.id == tid).first()
    if not t: raise HTTPException(404, "Non trouvé")
    if db.query(Like).filter(Like.from_user_id == user.id, Like.to_user_id == tid).first(): raise HTTPException(400, "Déjà liké")
    db.add(Like(from_user_id=user.id, to_user_id=tid)); db.commit()
    rec = db.query(Like).filter(Like.from_user_id == tid, Like.to_user_id == user.id).first()
    if rec:
        db.add(Message(from_user_id=user.id, to_user_id=tid, content="💜 Match ! Commencez à discuter..."))
        db.add(Notification(user_id=tid, from_user_id=user.id, type="match", content=f"Match avec {user.username} !"))
        db.commit()
    return {"message": "OK", "match": rec is not None, "match_username": t.username if rec else None}

@app.get("/matches")
def matches(user: User = Depends(current_user), db: Session = Depends(get_db)):
    my = [l.to_user_id for l in db.query(Like).filter(Like.from_user_id == user.id).all()]
    m = db.query(Like).filter(Like.from_user_id.in_(my), Like.to_user_id == user.id).all()
    return [{"id": x.from_user_id, "username": db.query(User).filter(User.id == x.from_user_id).first().username,
              "age": db.query(User).filter(User.id == x.from_user_id).first().age,
              "photo_profile": db.query(User).filter(User.id == x.from_user_id).first().photo_profile,
              "bio": db.query(User).filter(User.id == x.from_user_id).first().bio,
              "is_online": db.query(User).filter(User.id == x.from_user_id).first().is_online} for x in m]

@app.websocket("/ws/{uid}")
async def ws_endpoint(ws: WebSocket, uid: int):
    await manager.connect(uid, ws)
    try:
        while True:
            data = await ws.receive_json()
            tgt = data.get("to")
            tp = data.get("type", "message")
            db = next(get_db())
            if tp == "typing": await manager.send_typing(uid, tgt, data.get("typing", False), data.get("username", ""))
            elif tp == "seen":
                for m in db.query(Message).filter(Message.from_user_id == tgt, Message.to_user_id == uid).all(): m.seen = 1
                db.commit()
            elif tp == "reaction":
                msg = db.query(Message).filter(Message.id == data.get("message_id")).first()
                if msg: msg.reaction = data.get("emoji"); db.commit()
                await manager.send_message(uid, tgt, {"type": "reaction", "message_id": data.get("message_id"), "emoji": data.get("emoji"), "from": uid}, data.get("username", ""))
            elif tp == "voice": await manager.send_message(uid, tgt, {"type": "voice", "audio": data.get("audio"), "from": uid}, data.get("username", ""))
            elif tp == "webrtc_signal": await manager.send_signal(uid, tgt, {"type": "webrtc_signal", "from": uid, "data": data.get("data")})
            elif tp == "poll":
                q = data.get("question"); opts = data.get("options", "")
                db.add(Message(from_user_id=uid, to_user_id=tgt, content=f"📊 {q} | {opts}", type="poll"))
                db.add(Notification(user_id=tgt, from_user_id=uid, type="poll", content=q[:50]))
                db.commit()
                await manager.send_message(uid, tgt, {"type": "message", "message": f"📊 {q} | {opts}", "from": uid}, data.get("username", ""))
            elif tp == "translate":
                content = data.get("message"); lang = data.get("lang", "fr")
                try: translated = GoogleTranslator(source="auto", target=lang).translate(content)
                except: translated = content
                db.add(Message(from_user_id=uid, to_user_id=tgt, content=f"🌐 {translated}"))
                db.commit()
                await manager.send_message(uid, tgt, {"type": "message", "message": f"🌐 {translated}", "from": uid}, data.get("username", ""))
            else:
                content = data.get("message")
                if tgt and content:
                    eph = data.get("ephemeral", 0)
                    db.add(Message(from_user_id=uid, to_user_id=tgt, content=content, ephemeral=eph))
                    db.add(Notification(user_id=tgt, from_user_id=uid, type="message", content=content[:50]))
                    db.commit()
                    await manager.send_message(uid, tgt, {"type": "message", "message": content, "from": uid, "ephemeral": eph}, data.get("username", ""))
    except: manager.disconnect(uid)

@app.get("/messages/{mid}")
def get_msgs(mid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    msgs = db.query(Message).filter(((Message.from_user_id == user.id) & (Message.to_user_id == mid)) | ((Message.from_user_id == mid) & (Message.to_user_id == user.id))).order_by(Message.timestamp).all()
    return [{"id": m.id, "from": m.from_user_id, "username": db.query(User).filter(User.id == m.from_user_id).first().username,
              "message": m.content, "type": m.type, "saved": m.saved, "seen": m.seen, "ephemeral": m.ephemeral, "reaction": m.reaction} for m in msgs]

@app.post("/save-conversation/{mid}")
def save_conv(mid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    for m in db.query(Message).filter(((Message.from_user_id == user.id) & (Message.to_user_id == mid)) | ((Message.from_user_id == mid) & (Message.to_user_id == user.id))).all(): m.saved = 1
    db.commit(); return {"message": "OK"}

@app.delete("/delete-conversation/{mid}")
def del_conv(mid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.query(Message).filter(((Message.from_user_id == user.id) & (Message.to_user_id == mid)) | ((Message.from_user_id == mid) & (Message.to_user_id == user.id))).delete()
    db.commit(); return {"message": "OK"}

@app.post("/story")
async def post_story(photo: UploadFile = File(...), is_video: int = Form(0), user: User = Depends(current_user), db: Session = Depends(get_db)):
    ext = os.path.splitext(photo.filename)[1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp", ".mp4"): raise HTTPException(400, "Format invalide")
    fname = f"story_{uuid.uuid4().hex}{ext}"
    with open(os.path.join(UPLOAD, fname), "wb") as f: f.write(await photo.read())
    db.add(Story(user_id=user.id, image=f"/uploads/{fname}", is_video=is_video)); db.commit()
    return {"message": "OK"}

@app.get("/stories")
def get_stories(user: User = Depends(current_user), db: Session = Depends(get_db)):
    cutoff = datetime.utcnow() - timedelta(hours=24)
    stories = db.query(Story).filter(Story.user_id != user.id, Story.created_at >= cutoff).all()
    liked = [sl.story_id for sl in db.query(StoryLike).filter(StoryLike.user_id == user.id).all()]
    return [{"id": s.id, "user_id": s.user_id, "username": db.query(User).filter(User.id == s.user_id).first().username,
              "image": s.image, "is_video": s.is_video, "likes": s.likes, "liked": s.id in liked} for s in stories]

@app.get("/my-stories")
def my_stories(user: User = Depends(current_user), db: Session = Depends(get_db)):
    cutoff = datetime.utcnow() - timedelta(hours=24)
    stories = db.query(Story).filter(Story.user_id == user.id, Story.created_at >= cutoff).all()
    return [{"id": s.id, "image": s.image, "is_video": s.is_video, "likes": s.likes} for s in stories]

@app.delete("/story/{sid}")
def delete_story(sid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = db.query(Story).filter(Story.id == sid, Story.user_id == user.id).first()
    if not s: raise HTTPException(404, "Non trouvé")
    old = os.path.join(os.path.dirname(__file__), (s.image or "").lstrip("/"))
    if os.path.exists(old): os.remove(old)
    db.delete(s); db.commit()
    return {"message": "OK"}

@app.post("/like-story/{sid}")
def like_story(sid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = db.query(Story).filter(Story.id == sid).first()
    if not s: raise HTTPException(404, "Non trouvé")
    ex = db.query(StoryLike).filter(StoryLike.user_id == user.id, StoryLike.story_id == sid).first()
    if ex: db.delete(ex); s.likes -= 1
    else: db.add(StoryLike(user_id=user.id, story_id=sid)); s.likes += 1
    db.commit(); return {"likes": s.likes}

@app.post("/post")
async def create_post(caption: str = Form(""), photo: UploadFile = File(...), user: User = Depends(current_user), db: Session = Depends(get_db)):
    ext = os.path.splitext(photo.filename)[1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp"): raise HTTPException(400, "Format invalide")
    fname = f"post_{uuid.uuid4().hex}{ext}"
    with open(os.path.join(UPLOAD, fname), "wb") as f: f.write(await photo.read())
    db.add(Post(user_id=user.id, image=f"/uploads/{fname}", caption=caption)); db.commit()
    return {"message": "OK"}

@app.get("/posts")
def get_posts(user: User = Depends(current_user), db: Session = Depends(get_db)):
    posts = db.query(Post).order_by(Post.created_at.desc()).all()
    liked = [pl.post_id for pl in db.query(PostLike).filter(PostLike.user_id == user.id).all()]
    return [{"id": p.id, "user_id": p.user_id, "username": db.query(User).filter(User.id == p.user_id).first().username,
              "image": p.image, "caption": p.caption, "likes": p.likes, "liked": p.id in liked} for p in posts]

@app.get("/my-posts")
def my_posts(user: User = Depends(current_user), db: Session = Depends(get_db)):
    posts = db.query(Post).filter(Post.user_id == user.id).order_by(Post.created_at.desc()).all()
    return [{"id": p.id, "image": p.image, "caption": p.caption, "likes": p.likes} for p in posts]

@app.delete("/post/{pid}")
def delete_post(pid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.query(Post).filter(Post.id == pid, Post.user_id == user.id).first()
    if not p: raise HTTPException(404, "Non trouvé")
    old = os.path.join(os.path.dirname(__file__), (p.image or "").lstrip("/"))
    if os.path.exists(old): os.remove(old)
    db.delete(p); db.commit()
    return {"message": "OK"}

@app.post("/like-post/{pid}")
def like_post(pid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.query(Post).filter(Post.id == pid).first()
    if not p: raise HTTPException(404, "Non trouvé")
    ex = db.query(PostLike).filter(PostLike.user_id == user.id, PostLike.post_id == pid).first()
    if ex: db.delete(ex); p.likes -= 1
    else: db.add(PostLike(user_id=user.id, post_id=pid)); p.likes += 1
    db.commit(); return {"likes": p.likes, "liked": not ex}

@app.get("/feed")
def feed(user: User = Depends(current_user), db: Session = Depends(get_db)):
    cutoff = datetime.utcnow() - timedelta(hours=24)
    stories = db.query(Story).filter(Story.created_at >= cutoff).order_by(Story.created_at.desc()).all()
    posts = db.query(Post).order_by(Post.created_at.desc()).all()
    liked_posts = [pl.post_id for pl in db.query(PostLike).filter(PostLike.user_id == user.id).all()]
    liked_stories = [sl.story_id for sl in db.query(StoryLike).filter(StoryLike.user_id == user.id).all()]
    items = []
    for s in stories:
        u = db.query(User).filter(User.id == s.user_id).first()
        items.append({"type": "story", "id": s.id, "user_id": s.user_id, "username": u.username if u else "",
                       "image": s.image, "is_video": s.is_video, "likes": s.likes, "liked": s.id in liked_stories,
                       "time": s.created_at.isoformat()})
    for p in posts:
        u = db.query(User).filter(User.id == p.user_id).first()
        items.append({"type": "post", "id": p.id, "user_id": p.user_id, "username": u.username if u else "",
                       "image": p.image, "caption": p.caption, "likes": p.likes, "liked": p.id in liked_posts,
                       "time": p.created_at.isoformat()})
    return sorted(items, key=lambda x: x["time"], reverse=True)

@app.get("/notifications")
def get_notifications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    notifs = db.query(Notification).filter(Notification.user_id == user.id).order_by(Notification.created_at.desc()).limit(30).all()
    return [{"id": n.id, "type": n.type, "content": n.content,
              "from_username": db.query(User).filter(User.id == n.from_user_id).first().username,
              "read": n.read, "created_at": n.created_at.isoformat()} for n in notifs]

@app.get("/unread-count")
def unread_count(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"count": db.query(Notification).filter(Notification.user_id == user.id, Notification.read == 0).count()}

@app.post("/read-notifications")
def read_notifications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    for n in db.query(Notification).filter(Notification.user_id == user.id, Notification.read == 0).all(): n.read = 1
    db.commit(); return {"message": "OK"}

@app.post("/request-verification")
async def request_verification(selfie: UploadFile = File(...), user: User = Depends(current_user), db: Session = Depends(get_db)):
    ext = os.path.splitext(selfie.filename)[1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp"): raise HTTPException(400, "Format invalide")
    fname = f"selfie_{uuid.uuid4().hex}{ext}"
    with open(os.path.join(UPLOAD, fname), "wb") as f: f.write(await selfie.read())
    db.add(VerificationRequest(user_id=user.id, selfie=f"/uploads/{fname}")); db.commit()
    return {"message": "OK"}

@app.post("/verify-user/{uid}")
def verify_user(uid: int, db: Session = Depends(get_db)):
    v = db.query(VerificationRequest).filter(VerificationRequest.user_id == uid, VerificationRequest.status == "pending").first()
    if v: v.status = "approved"
    u = db.query(User).filter(User.id == uid).first()
    if u: u.badge = "Vérifié"
    db.commit(); return {"message": "OK"}

@app.post("/travel")
def set_travel(city: str = Form(...), user: User = Depends(current_user), db: Session = Depends(get_db)):
    t = db.query(Travel).filter(Travel.user_id == user.id).first()
    if t: t.city = city
    else: db.add(Travel(user_id=user.id, city=city))
    db.commit(); return {"message": "OK"}

@app.get("/travels")
def get_travels(db: Session = Depends(get_db)):
    return [{"user_id": t.user_id, "city": t.city, "username": db.query(User).filter(User.id == t.user_id).first().username} for t in db.query(Travel).all()]

@app.post("/quiz")
def save_quiz(q1: str = Form(""), q2: str = Form(""), q3: str = Form(""), q4: str = Form(""), q5: str = Form(""),
              user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = db.query(Quiz).filter(Quiz.user_id == user.id).first()
    if q: q.q1, q.q2, q.q3, q.q4, q.q5 = q1, q2, q3, q4, q5
    else: db.add(Quiz(user_id=user.id, q1=q1, q2=q2, q3=q3, q4=q4, q5=q5))
    db.commit(); return {"message": "OK"}

@app.get("/compatibility/{uid}")
def compatibility(uid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    my_q = db.query(Quiz).filter(Quiz.user_id == user.id).first()
    their_q = db.query(Quiz).filter(Quiz.user_id == uid).first()
    if not my_q or not their_q: return {"score": 0}
    score = 0
    for attr in ["q1","q2","q3","q4","q5"]:
        if getattr(my_q, attr) and getattr(their_q, attr) and getattr(my_q, attr).lower() == getattr(their_q, attr).lower(): score += 20
    return {"score": score}

@app.get("/top-profiles")
def top_profiles(db: Session = Depends(get_db)):
    users = db.query(User).filter(User.is_active == 1).all()
    lc = {}
    for u in users: lc[u.id] = db.query(Like).filter(Like.to_user_id == u.id).count()
    top = sorted(users, key=lambda u: lc.get(u.id, 0), reverse=True)[:10]
    return [{"id": u.id, "username": u.username, "photo_profile": u.photo_profile, "badge": u.badge, "likes": lc.get(u.id, 0)} for u in top]

@app.post("/check-badges")
def check_badges(user: User = Depends(current_user), db: Session = Depends(get_db)):
    lc = db.query(Like).filter(Like.to_user_id == user.id).count()
    if lc >= 10: user.badge = "Populaire"
    db.commit(); return {"badge": user.badge}

@app.post("/music")
def share_music(match_id: int = Form(...), link: str = Form(...), user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.add(Message(from_user_id=user.id, to_user_id=match_id, content=link, type="music"))
    db.add(Notification(user_id=match_id, from_user_id=user.id, type="music", content="A partagé une musique"))
    db.commit()
    return {"message": "OK"}

@app.post("/block/{uid}")
def block_user(uid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    blocked = (user.blocked_users or "").split(",")
    if str(uid) not in blocked: blocked.append(str(uid))
    user.blocked_users = ",".join([x for x in blocked if x])
    db.commit(); return {"message": "Bloqué"}

@app.post("/report")
def report_user(reported_id: int = Form(...), reason: str = Form(""), user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.add(Report(reporter_id=user.id, reported_id=reported_id, reason=reason)); db.commit()
    return {"message": "Signalé"}

@app.post("/group")
def create_group(name: str = Form(...), user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.add(Group_(name=name, creator_id=user.id, members=str(user.id))); db.commit()
    return {"message": "Groupe créé"}

@app.post("/date-proposal")
def propose_date(to_user_id: int = Form(...), place: str = Form(""), time: str = Form(""), user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.add(DateProposal(from_user_id=user.id, to_user_id=to_user_id, place=place, time=time))
    db.add(Notification(user_id=to_user_id, from_user_id=user.id, type="date", content=f"Rencard proposé: {place} à {time}"))
    db.commit()
    return {"message": "Rencard proposé"}
@app.delete("/delete-account")
def delete_account(user: User = Depends(current_user), db: Session = Depends(get_db)):
    # Supprimer tous les messages
    db.query(Message).filter((Message.from_user_id == user.id) | (Message.to_user_id == user.id)).delete()
    # Supprimer les likes reçus et envoyés
    db.query(Like).filter((Like.from_user_id == user.id) | (Like.to_user_id == user.id)).delete()
    # Supprimer les posts et leurs likes
    for p in db.query(Post).filter(Post.user_id == user.id).all():
        db.query(PostLike).filter(PostLike.post_id == p.id).delete()
        old = os.path.join(os.path.dirname(__file__), (p.image or "").lstrip("/"))
        if os.path.exists(old): os.remove(old)
        db.delete(p)
    # Supprimer les stories et leurs likes
    for s in db.query(Story).filter(Story.user_id == user.id).all():
        db.query(StoryLike).filter(StoryLike.story_id == s.id).delete()
        old = os.path.join(os.path.dirname(__file__), (s.image or "").lstrip("/"))
        if os.path.exists(old): os.remove(old)
        db.delete(s)
    # Supprimer les notifications
    db.query(Notification).filter((Notification.user_id == user.id) | (Notification.from_user_id == user.id)).delete()
    # Supprimer quiz, voyages, vérifications, signalements, groupes, rencards
    db.query(Quiz).filter(Quiz.user_id == user.id).delete()
    db.query(Travel).filter(Travel.user_id == user.id).delete()
    db.query(VerificationRequest).filter(VerificationRequest.user_id == user.id).delete()
    db.query(Report).filter((Report.reporter_id == user.id) | (Report.reported_id == user.id)).delete()
    db.query(Group_).filter(Group_.creator_id == user.id).delete()
    db.query(DateProposal).filter((DateProposal.from_user_id == user.id) | (DateProposal.to_user_id == user.id)).delete()
    # Supprimer la photo de profil
    if user.photo_profile:
        old = os.path.join(os.path.dirname(__file__), user.photo_profile.lstrip("/"))
        if os.path.exists(old): os.remove(old)
    # Supprimer l'utilisateur
    db.delete(user); db.commit()
    return {"message": "Compte supprimé avec succès"}
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
