from flask import Flask, send_from_directory
from flask_caching import Cache
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from models import db, bcrypt
from routes_admin import admin_bp
from routes_user  import user_bp, User
import config


app = Flask(__name__, static_folder="../frontend", static_url_path="/")
app.config.from_object("config")

db.init_app(app)
bcrypt.init_app(app)
JWTManager(app)
CORS(app)
cache = Cache(app, config={"CACHE_TYPE": "RedisCache",
                           "CACHE_REDIS_URL": config.REDIS_URL})

app.register_blueprint(user_bp)
app.register_blueprint(admin_bp)

@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")

def init_db():
    db.create_all()
    admin = User.query.filter_by(role="admin").first()
    if not admin:
        admin = User(email="admin", role="admin", full_name="Quiz Master")
        admin.set_password("admin")
        db.session.add(admin)
    else:                               # overwrite credentials if DB already has admin
        admin.email = "admin"
        admin.set_password("admin")
    db.session.commit()

with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=True)