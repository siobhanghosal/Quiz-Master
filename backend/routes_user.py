from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import (create_access_token, get_jwt_identity, jwt_required)
from models import db, User, Subject, Chapter, Quiz, Question, Score
from tasks import export_user_csv

user_bp = Blueprint("user", __name__, url_prefix="/api")

@user_bp.post("/register")
def register():
    data = request.json
    if User.query.filter_by(email=data["email"]).first():
        return {"msg": "Email exists"}, 409
    u = User(email=data["email"])
    u.set_password(data["password"])
    db.session.add(u); db.session.commit()
    return {"msg": "ok"}

@user_bp.post("/login")
def login():
    data = request.json
    u = User.query.filter_by(email=data["email"]).first()
    if not u or not u.check_password(data["password"]):
        return {"msg": "Bad credentials"}, 401

    u.last_login = datetime.utcnow()
    db.session.commit()

    token = create_access_token(identity=str(u.id),
                                expires_delta=timedelta(days=1))
    return {"access_token": token, "role": u.role}

@user_bp.get("/subjects")
def subjects():
    return jsonify([{"id": s.id, "name": s.name} for s in Subject.query.all()])

@user_bp.get("/subjects/<int:sid>/chapters")
def chapters(sid):
    return jsonify([{"id": c.id, "name": c.name}
                    for c in Chapter.query.filter_by(subject_id=sid)])

@user_bp.get("/chapters/<int:cid>/quizzes")
def quizzes(cid):
    return jsonify([{"id": q.id,
                     "date": q.date_of_quiz.isoformat(),
                     "duration": q.duration_secs}
                    for q in Quiz.query.filter_by(chapter_id=cid)])

@user_bp.get("/quizzes/<int:qzid>/questions")
def questions(qzid):
    qs = Question.query.filter_by(quiz_id=qzid).all()
    return jsonify([{
        "id": q.id,
        "statement": q.statement,
        "options": {"a": q.opt_a, "b": q.opt_b,
                    "c": q.opt_c, "d": q.opt_d}
    } for q in qs])

@user_bp.post("/quizzes/<int:qzid>/submit")
@jwt_required()
def submit(qzid):
    answers = {int(k): v for k, v in (request.json or {}).items()}
    uid = int(get_jwt_identity())

    correct = {q.id: q.correct_opt
               for q in Question.query.filter_by(quiz_id=qzid)}
    score = sum(1 for qid, ans in answers.items() if correct.get(qid) == ans)

    db.session.add(Score(quiz_id=qzid, user_id=uid, obtained=score))
    db.session.commit()
    return {"score": score, "total": len(correct)}

@user_bp.get("/scores")
@jwt_required()
def score_history():
    uid = int(get_jwt_identity())
    rows = (Score.query.filter_by(user_id=uid)
                       .order_by(Score.attempted_at).all())
    return jsonify([{
        "date": s.attempted_at.isoformat(),
        "score": s.obtained
    } for s in rows])

@user_bp.post("/export")
@jwt_required()
def export():
    uid = int(get_jwt_identity())
    export_user_csv.delay(uid)
    return {"msg": "Export started, watch backend celery console"}