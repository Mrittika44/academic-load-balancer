from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    
    tentative_exam_date = db.Column(db.Date, nullable=True)
    subjects_confirmed = db.Column(db.Boolean, default=False)
    
    subjects = db.relationship('Subject', backref='user', lazy=True)
    study_sessions = db.relationship('StudySession', backref='user', lazy=True)

class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    title = db.Column(db.String(120), nullable=False)
    credits = db.Column(db.Float, default=3.0)
    subject_type = db.Column(db.String(50), default='theory')  # theory, coding, math
    units = db.Column(db.Integer, default=5)
    
    # Auto-calculated difficulty factor (0.5 = very easy, 2.5 = very hard)
    difficulty = db.Column(db.Float, default=1.0)
    
    # JSON-encoded ordered list of topics extracted verbatim from syllabus
    # e.g. '["Introduction", "Process Management", "CPU Scheduling", ...]'
    topics_json = db.Column(db.Text, nullable=True)
    
    # JSON-encoded dict of topic -> difficulty rating: {"topic": "hard", ...}
    topic_difficulties_json = db.Column(db.Text, nullable=True)
    
    # Tracks the index of the NEXT topic to study (serial delivery)
    current_topic_index = db.Column(db.Integer, default=0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Track progress by units (legacy — kept for compatibility)
    completed_units = db.Column(db.Integer, default=0)

    sessions = db.relationship('StudySession', backref='subject', lazy=True)



class StudySession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=False)
    
    date = db.Column(db.Date, nullable=False)
    allocated_hours = db.Column(db.Float, nullable=False)
    completed = db.Column(db.Boolean, default=False)
    
    # The specific topic(s) the student should study in this session
    topic_to_study = db.Column(db.String(500), nullable=True)
    
    # How many topics this session covers (used to advance current_topic_index on complete)
    topics_count = db.Column(db.Integer, default=1)
    
    # The topic_index snapshot when this session was created
    topic_start_index = db.Column(db.Integer, default=0)
