"""URL Shortening Service の設定。

本編（リポジトリ直下の config/）とは別の設定。このフォルダ専用の .env だけを読む。
"""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")  # projects/url-shortening-service/.env（本編の .env は読まない）

SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "corsheaders",  # 画面（localhost:5174）から API（localhost:8001）を呼べるようにする
    "shortener",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",  # 応答を作る CommonMiddleware より前に置く
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "shortener_project.urls"

# Ninja の /docs（Swagger UI）が HTML を作るのに使う。API そのものには使わない
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
    }
]
WSGI_APPLICATION = "shortener_project.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": os.environ["DB_NAME"],  # shortener（本編の blog とは別）
        "USER": os.environ["DB_USER"],
        "PASSWORD": os.environ["DB_PASSWORD"],
        "HOST": os.environ["DB_HOST"],
        "PORT": os.environ["DB_PORT"],
        "OPTIONS": {"charset": "utf8mb4"},
    }
}

LANGUAGE_CODE = "ja"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

CORS_ALLOWED_ORIGINS = ["http://localhost:5174"]

# 学習用: ブラウザに事前の確認（OPTIONS）の結果を覚えさせない。
# 毎回 Network タブで OPTIONS が見えるようにするため。既定の 86400（1日）のままだと、
# 2回目以降は確認が省かれて POST だけになる。本番では既定のままでよい
CORS_PREFLIGHT_MAX_AGE = 0

# ログをターミナル（runserver を動かしている所）に出す。本編の config/settings.py と同じ形
# django.db.backends: 実行した SQL。Django は DEBUG = True のときだけ記録する。
#   SQL_LOG=0 を付けて起動すると止められる
# shortener: このアプリのログ。api.py などで logging.getLogger(__name__) して使う
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {
        "django.db.backends": {
            "handlers": ["console"],
            "level": "DEBUG" if os.environ.get("SQL_LOG", "1") == "1" else "INFO",
            "propagate": False,
        },
        "shortener": {
            "handlers": ["console"],
            "level": "DEBUG",
            "propagate": False,
        },
    },
}
