"""
Django settings for HimigTube (YouTube to MP3) — New Year 2027 Edition.
Founder & Lead Developer: Fredrex Salac
"""

from pathlib import Path
import os
import dj_database_url  # PostgreSQL support on Render

BASE_DIR = Path(__file__).resolve().parent.parent


def _env_bool(name, default):
    return os.environ.get(name, str(default)).strip().lower() in ('1', 'true', 'yes', 'on')


# ── Security ───────────────────────────────────────────
# Environment variables win. The fallbacks keep the current production behaviour
# until the matching variables are set in the Render dashboard.
SECRET_KEY = os.environ.get(
    'SECRET_KEY',
    'u9-nhe%w41$#iqc&a&sv%xtunspr_+tk&l36gqnh1mckf638r0',
)
DEBUG = _env_bool('DEBUG', True)

SITE_URL = os.environ.get('SITE_URL', 'https://himigtube.onrender.com').rstrip('/')
ALLOWED_HOSTS = ['himigtube.onrender.com', 'localhost', '127.0.0.1', '192.168.0.252']
ALLOWED_HOSTS += [h.strip() for h in os.environ.get('ALLOWED_HOSTS', '').split(',') if h.strip()]
CSRF_TRUSTED_ORIGINS = ['https://himigtube.onrender.com']
CSRF_TRUSTED_ORIGINS += [o.strip() for o in os.environ.get('CSRF_TRUSTED_ORIGINS', '').split(',') if o.strip()]

# Allows the YouTube embedded player to receive the site origin (prevents error 153).
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'

# ── Release / version ──────────────────────────────────
APP_VERSION = '2.1.0'
APP_EDITION = 'New Year 2027 Edition'
APP_TAGLINE = 'New Year. Fresh Beginnings. Endless Music. One HimigTube.'

# Official launch: January 1, 2027, 12:00 AM Asia/Manila (UTC+8, no DST).
NEW_YEAR_RELEASE_AT = os.environ.get('NEW_YEAR_RELEASE_AT', '2027-01-01T00:00:00+08:00')
# Greeting popup activation window (ISO-8601, configurable per deployment).
NEW_YEAR_POPUP_START = os.environ.get('NEW_YEAR_POPUP_START', NEW_YEAR_RELEASE_AT)
NEW_YEAR_POPUP_END = os.environ.get('NEW_YEAR_POPUP_END', '2027-01-31T23:59:59+08:00')
NEW_YEAR_POPUP_STORAGE_KEY = 'himigtube_new_year_2027_greeting_seen'

# ── Apps / middleware ──────────────────────────────────
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sitemaps',
    'converter',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'himigtube.urls'
WSGI_APPLICATION = 'himigtube.wsgi.application'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'converter.context_processors.site_context',
            ],
        },
    },
]

DATABASES = {
    'default': dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}", conn_max_age=600
    )
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-ph'
TIME_ZONE = 'Asia/Manila'
USE_I18N = True
USE_TZ = True

# ── Static & media ─────────────────────────────────────
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'converter' / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Django 5.1+ ignores STATICFILES_STORAGE; STORAGES is the supported setting.
# The non-manifest Whitenoise storage never raises "missing manifest entry" errors.
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage'},
}
WHITENOISE_USE_FINDERS = True
WHITENOISE_AUTOREFRESH = DEBUG

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
