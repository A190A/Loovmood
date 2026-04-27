from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
engine = create_engine(f"sqlite:///{os.path.join(BASE_DIR, 'glance.db')}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    email = Column(String, default="")
    secret_question = Column(String, default="")
    secret_answer = Column(String, default="")
    age = Column(Integer, default=18)
    gender = Column(String, default="autre")
    orientation = Column(String, default="les_deux")
    bio = Column(String, default="")
    interests = Column(String, default="")
    photo_profile = Column(String, default="")
    pref_age_min = Column(Integer, default=18)
    pref_age_max = Column(Integer, default=99)
    pref_gender = Column(String, default="les_deux")
    is_active = Column(Integer, default=1)
    is_online = Column(Integer, default=0)
    last_seen = Column(DateTime, default=datetime.utcnow)
    badge = Column(String, default="Nouveau")
    blocked_users = Column(String, default="")
    theme = Column(String, default="dark")
    created_at = Column(DateTime, default=datetime.utcnow)

class Like(Base):
    __tablename__ = "likes"
    id = Column(Integer, primary_key=True, index=True)
    from_user_id = Column(Integer, nullable=False)
    to_user_id = Column(Integer, nullable=False)

class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True, index=True)
    from_user_id = Column(Integer, nullable=False)
    to_user_id = Column(Integer, nullable=False)
    content = Column(String, nullable=False)
    type = Column(String, default="text")
    saved = Column(Integer, default=0)
    seen = Column(Integer, default=0)
    ephemeral = Column(Integer, default=0)
    reaction = Column(String, default="")
    timestamp = Column(DateTime, default=datetime.utcnow)

class Story(Base):
    __tablename__ = "stories"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    image = Column(String, nullable=False)
    is_video = Column(Integer, default=0)
    likes = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

class Post(Base):
    __tablename__ = "posts"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    image = Column(String, nullable=False)
    caption = Column(String, default="")
    likes = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

class PostLike(Base):
    __tablename__ = "post_likes"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    post_id = Column(Integer, nullable=False)

class StoryLike(Base):
    __tablename__ = "story_likes"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    story_id = Column(Integer, nullable=False)

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    from_user_id = Column(Integer, nullable=False)
    type = Column(String, default="message")
    content = Column(String, default="")
    read = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

class VerificationRequest(Base):
    __tablename__ = "verifications"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    selfie = Column(String, nullable=False)
    status = Column(String, default="pending")

class Travel(Base):
    __tablename__ = "travels"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    city = Column(String, nullable=False)

class Quiz(Base):
    __tablename__ = "quizzes"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    q1 = Column(String, default="")
    q2 = Column(String, default="")
    q3 = Column(String, default="")
    q4 = Column(String, default="")
    q5 = Column(String, default="")

class Report(Base):
    __tablename__ = "reports"
    id = Column(Integer, primary_key=True, index=True)
    reporter_id = Column(Integer, nullable=False)
    reported_id = Column(Integer, nullable=False)
    reason = Column(String, default="")

class Group_(Base):
    __tablename__ = "groups"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    creator_id = Column(Integer, nullable=False)
    members = Column(String, default="")

class DateProposal(Base):
    __tablename__ = "date_proposals"
    id = Column(Integer, primary_key=True, index=True)
    from_user_id = Column(Integer, nullable=False)
    to_user_id = Column(Integer, nullable=False)
    place = Column(String, default="")
    time = Column(String, default="")
    status = Column(String, default="pending")

Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
