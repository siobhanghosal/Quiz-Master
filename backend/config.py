import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

SECRET_KEY = os.getenv("SECRET_KEY", "super-secret")
SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(BASE_DIR,'quiz.db')}"
SQLALCHEMY_TRACK_MODIFICATIONS = False

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "jwt-secret")

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL

MAIL_SUPPRESS_SEND = True   # switch to False and and real SMTP at the end