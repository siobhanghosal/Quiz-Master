from datetime import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import db, User, Subject, Chapter, Quiz, Question, Score
from tasks import export_all_quizzes_csv


admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")

def admin_only(fn):
    @jwt_required()
    def wrap(*a, **kw):
        if User.query.get(int(get_jwt_identity())).role != "admin":
            return {"msg":"Admins only"}, 403
        return fn(*a, **kw)
    wrap.__name__ = fn.__name__
    return wrap

@admin_bp.post("/subjects")
@admin_only
def add_subject():
    data = request.json
    s = Subject(name=data["name"], description=data.get("description"))
    db.session.add(s); db.session.commit()
    return {"id": s.id}

@admin_bp.get("/subjects")
@admin_only
def list_subjects():
    return jsonify([{"id": s.id, "name": s.name} for s in Subject.query.all()])

@admin_bp.delete("/subjects/<int:sid>")
@admin_only
def delete_subject(sid):
    Subject.query.filter_by(id=sid).delete()
    db.session.commit()
    return {"deleted": sid}

@admin_bp.post("/chapters")
@admin_only
def add_chapter():
    data = request.json
    c = Chapter(subject_id=data["subject_id"],
                name=data["name"],
                description=data.get("description"))
    db.session.add(c); db.session.commit()
    return {"id": c.id}

@admin_bp.get("/chapters")
@admin_only
def list_chapters():
    sid = request.args.get("subject_id", type=int)
    q = Chapter.query.filter_by(subject_id=sid) if sid else Chapter.query
    return jsonify([{"id": c.id, "name": c.name, "subject_id": c.subject_id}
                    for c in q.all()])

@admin_bp.delete("/chapters/<int:cid>")
@admin_only
def delete_chapter(cid):
    Chapter.query.filter_by(id=cid).delete()
    db.session.commit()
    return {"deleted": cid}

@admin_bp.post("/quizzes")
@admin_only
def add_quiz():
    data = request.json
    q = Quiz(chapter_id=data["chapter_id"],
             date_of_quiz=datetime.fromisoformat(data["date_of_quiz"]).date(),
             duration_secs=data["duration_secs"],
             remarks=data.get("remarks"))
    db.session.add(q); db.session.commit()
    return {"id": q.id}

@admin_bp.get("/quizzes")
@admin_only
def list_quizzes():
    cid = request.args.get("chapter_id", type=int)
    q = Quiz.query.filter_by(chapter_id=cid) if cid else Quiz.query
    return jsonify([{"id": z.id, "chapter_id": z.chapter_id,
                     "date": z.date_of_quiz.isoformat(),
                     "duration_secs": z.duration_secs,
                     "remarks": z.remarks}
                    for z in q.all()])

@admin_bp.delete("/quizzes/<int:qzid>")
@admin_only
def delete_quiz(qzid):
    Quiz.query.filter_by(id=qzid).delete()
    db.session.commit()
    return {"deleted": qzid}

@admin_bp.post("/questions")
@admin_only
def add_question():
    data = request.json
    if data.get("correct_opt") not in ("a", "b", "c", "d"):
        return {"msg": "correct_opt must be a,b,c,or d"}, 400
    q = Question(quiz_id=data["quiz_id"],
                 statement=data["statement"],
                 opt_a=data["opt_a"], opt_b=data["opt_b"],
                 opt_c=data["opt_c"], opt_d=data["opt_d"],
                 correct_opt=data["correct_opt"])
    db.session.add(q); db.session.commit()
    return {"id": q.id}

@admin_bp.get("/questions")
@admin_only
def list_questions():
    qid = request.args.get("quiz_id", type=int)
    q = Question.query.filter_by(quiz_id=qid) if qid else Question.query
    return jsonify([{"id": x.id, "quiz_id": x.quiz_id,
                     "statement": x.statement}
                    for x in q.all()])

@admin_bp.delete("/questions/<int:qid>")
@admin_only
def delete_question(qid):
    Question.query.filter_by(id=qid).delete()
    db.session.commit()
    return {"deleted": qid}

@admin_bp.get("/search")
@admin_only
def search():
    term = request.args.get("q", "").lower()
    typ  = request.args.get("type", "user")
    if typ == "user":
        res = [{"id": u.id, "email": u.email}
               for u in User.query.filter(User.email.ilike(f"%{term}%"))]
    elif typ == "subject":
        res = [{"id": s.id, "name": s.name}
               for s in Subject.query.filter(Subject.name.ilike(f"%{term}%"))]
    elif typ == "quiz":
        res = [{"id": z.id, "remarks": z.remarks}
               for z in Quiz.query.filter(Quiz.remarks.ilike(f"%{term}%"))]
    else:
        res = []
    return jsonify(res)

@admin_bp.post("/export")
@admin_only
def admin_export():
    export_all_quizzes_csv.delay()
    return {"msg": "Admin export started – watch backend console"}


@admin_bp.delete("/users/<int:uid>")
@admin_only
def delete_user(uid):
    u = User.query.get(uid)
    if not u or u.role == "admin":
        return {"msg": "Cannot delete admin or unknown user"}, 400
    Score.query.filter_by(user_id=uid).delete()
    User.query.filter_by(id=uid).delete()
    db.session.commit()
    return {"deleted": uid}