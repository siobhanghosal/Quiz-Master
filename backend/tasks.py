from celery import Celery
from celery.schedules import crontab
from datetime import datetime, timedelta, date
from flask import Flask
from flask_mail import Mail, Message
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
import csv, os, config


celery = Celery("tasks",
                broker=config.CELERY_BROKER_URL,
                backend=config.CELERY_RESULT_BACKEND)

def make_flask_app():
    from models import db
    app = Flask("celery_mail")
    app.config.from_object("config")
    db.init_app(app)
    Mail(app)                      # init Flask - Mail
    return app

flask_app = make_flask_app()
mail = Mail(flask_app)

def send_mail(subject, recipients, body, attachment_path=None):
    with flask_app.app_context():
        msg = Message(subject, recipients=recipients, body=body)
        if attachment_path:
            with open(attachment_path, "rb") as fp:
                msg.attach(os.path.basename(attachment_path),
                           "application/pdf", fp.read())
        mail.send(msg)
        print(f"[MAIL] Sent to {', '.join(recipients)}  subject='{subject}'")

@celery.task
def send_daily_reminders():
    from models import User, Score, Quiz
    cut = datetime.utcnow() - timedelta(hours=24)
    with flask_app.app_context():
        for u in User.query.filter_by(role="user"):
            if u.last_login and u.last_login > cut:
                continue
            new_quiz = Quiz.query.filter(Quiz.date_of_quiz >= date.today()).first()
            if new_quiz:
                send_mail("Quiz Master Reminder",
                          [u.email],
                          "New quizzes are available! Come practice today.")
def build_pdf(user, rows, avg, fname):
    c = canvas.Canvas(fname, pagesize=A4); w, h = A4
    y = h - 50
    c.setFont("Helvetica-Bold", 16); c.drawString(40, y, "Monthly Activity Report")
    y -= 30; c.setFont("Helvetica", 12)
    c.drawString(40, y, f"User: {user.email}")
    y -= 20; c.drawString(40, y, f"Average Score: {avg:.1f}")
    y -= 30; c.setFont("Helvetica-Bold", 12)
    c.drawString(40, y, "Quiz ID"); c.drawString(120, y, "Date"); c.drawString(220, y, "Score")
    c.setFont("Helvetica", 12); y -= 20
    for qid, qdate, sc in rows:
        c.drawString(40, y, str(qid)); c.drawString(120, y, qdate); c.drawString(220, y, str(sc))
        y -= 18
        if y < 60: c.showPage(); y = h - 50
    c.save()

@celery.task
def send_monthly_reports():
    from models import User, Score
    today = date.today()
    first_this = today.replace(day=1)
    first_prev = (first_this - timedelta(days=1)).replace(day=1)
    with flask_app.app_context():
        for u in User.query.filter_by(role="user"):
            sc = (Score.query.filter(Score.user_id==u.id,
                                     Score.attempted_at >= first_prev,
                                     Score.attempted_at < first_this).all())
            if not sc:
                continue
            rows = [(s.quiz_id, s.attempted_at.strftime("%Y-%m-%d"), s.obtained) for s in sc]
            avg = sum(s.obtained for s in sc)/len(sc)
            os.makedirs("exports", exist_ok=True)
            pdf_path = f"exports/report_{u.id}_{first_prev.strftime('%Y_%m')}.pdf"
            build_pdf(u, rows, avg, pdf_path)
            send_mail("Your Monthly Quiz Report", [u.email],
                      "Attached is your activity report for last month.", pdf_path)

@celery.task
def export_user_csv(uid):
    from models import User, Quiz, Chapter, Subject
    with flask_app.app_context():
        user = User.query.get(uid)
        rows = [["quiz_id","chapter","subject","date","score"]]
        for sc in user.scores:
            q  = Quiz.query.get(sc.quiz_id)
            if not q: continue
            ch = Chapter.query.get(q.chapter_id) or type("Tmp",(),{"name":"?"})()
            sj = Subject.query.get(ch.subject_id) or type("Tmp",(),{"name":"?"})()
            rows.append([q.id, ch.name, sj.name, q.date_of_quiz, sc.obtained])
        os.makedirs("exports", exist_ok=True)
        fn=f"exports/user_{uid}.csv"
        with open(fn,"w",newline="") as f: csv.writer(f).writerows(rows)
        print(f"[EXPORT DONE] {fn} for {user.email}")

@celery.task
def export_all_quizzes_csv():
    from models import User, Score, Quiz, Chapter, Subject
    with flask_app.app_context():
        rows=[["user_email","subject","chapter","quiz_id","date","score"]]
        for u in User.query.filter_by(role="user"):
            for sc in u.scores:
                q = Quiz.query.get(sc.quiz_id);   ch = Chapter.query.get(q.chapter_id) if q else None
                sj = Subject.query.get(ch.subject_id) if ch else None
                rows.append([u.email,
                             sj.name if sj else "?",
                             ch.name if ch else "?",
                             q.id if q else "?",
                             q.date_of_quiz if q else "?",
                             sc.obtained])
        os.makedirs("exports", exist_ok=True)
        fn="exports/all_quizzes.csv"
        with open(fn,"w",newline="") as f: csv.writer(f).writerows(rows)
        print(f"[ADMIN EXPORT] {fn} ready")

celery.conf.beat_schedule = {
    "daily-reminder": {
        "task": "tasks.send_daily_reminders",
        "schedule": crontab(minute=30, hour=12)   # 6:00 pm  (convert from UTC)
    },
    "monthly-report": {
        "task": "tasks.send_monthly_reports",
        "schedule": crontab(minute=30, hour=3, day_of_month=1)  # 9:30 am
    }
}