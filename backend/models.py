from datetime import datetime, date
from flask_bcrypt import Bcrypt
from flask_sqlalchemy import SQLAlchemy


db      = SQLAlchemy()
bcrypt  = Bcrypt()

class User(db.Model):
    id            = db.Column(db.Integer, primary_key=True)
    email         = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    full_name     = db.Column(db.String(120))
    qualification = db.Column(db.String(120))
    dob           = db.Column(db.Date)
    role          = db.Column(db.String(10), default="user")  # admin or user
    last_login    = db.Column(db.DateTime)     
    scores        = db.relationship("Score", backref="user", lazy=True)

    def set_password(self, pw): self.password_hash = bcrypt.generate_password_hash(pw).decode()
    def check_password(self, pw): return bcrypt.check_password_hash(self.password_hash, pw)

class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text)
    chapters = db.relationship("Chapter", backref="subject", lazy=True, cascade="all,delete")

class Chapter(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text)
    quizzes = db.relationship("Quiz", backref="chapter", lazy=True, cascade="all,delete")

class Quiz(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    chapter_id = db.Column(db.Integer, db.ForeignKey('chapter.id'), nullable=False)
    date_of_quiz = db.Column(db.Date, default=date.today)
    duration_secs = db.Column(db.Integer)
    remarks = db.Column(db.Text)
    questions = db.relationship("Question", backref="quiz", lazy=True, cascade="all,delete")
    scores = db.relationship("Score", backref="quiz", lazy=True, cascade="all,delete")

class Question(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quiz.id'), nullable=False)
    statement = db.Column(db.Text, nullable=False)
    opt_a = db.Column(db.String(255))
    opt_b = db.Column(db.String(255))
    opt_c = db.Column(db.String(255))
    opt_d = db.Column(db.String(255))
    correct_opt = db.Column(db.String(1))

class Score(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quiz.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    attempted_at = db.Column(db.DateTime, default=datetime.utcnow)
    obtained = db.Column(db.Integer)