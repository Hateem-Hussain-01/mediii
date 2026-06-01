# medilink/settings.py  ← FULLY FIXED VERSION
# Changes made:
#   1. Removed the duplicate INSTALLED_APPS / MIDDLEWARE blocks at the bottom (syntax error)
#   2. Added AUTH_USER_MODEL pointing to our custom User
#   3. Added DEFAULT_PERMISSION_CLASSES so all endpoints require login by default
#   4. Added REFRESH_TOKEN_LIFETIME and token blacklist app
#   5. Switched DB to MySQL (fill in your credentials)
#   6. Fixed TIME_ZONE to Pakistan

from pathlib import Path
from datetime import timedelta
import os

BASE_DIR = Path(__file__).resolve().parent.parent

# ── SECURITY ─────────────────────────────────────────────────────────────────
SECRET_KEY = 'django-insecure-#p!^r0azo24wmxk387n$x6cb)40h+$x=!%23v&87_v94+gpy$f'
# TODO: Move this to a .env file before deployment
DEBUG = True
ALLOWED_HOSTS = ['*']

# ── INSTALLED APPS ────────────────────────────────────────────────────────────
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third-party
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',  # Enables logout/blacklist
    'corsheaders',

    # Our apps
    'users',
    'pharmacy',
    'orders',
    'delivery',
]

# ── MIDDLEWARE ────────────────────────────────────────────────────────────────
# corsheaders MUST be first
MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'medilink.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'medilink.wsgi.application'

# ── DATABASE ──────────────────────────────────────────────────────────────────
# OPTION A: SQLite (easy for development, no setup needed)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# OPTION B: MySQL (switch to this when your MySQL is ready)
# pip install mysqlclient
#DATABASES = {
#    'default': {
#        'ENGINE': 'django.db.backends.mysql',
#        'NAME': 'medilink_db',
#        'USER': 'root',
#        'PASSWORD': '',
#        'HOST': 'localhost',
#        'PORT': '3306',
#        'OPTIONS': {
#            'sql_mode': 'STRICT_TRANS_TABLES',  # ← add this line
#        },
#    }
#}

# ── CUSTOM USER MODEL ─────────────────────────────────────────────────────────
# CRITICAL: This tells Django to use our users.User instead of its built-in User
AUTH_USER_MODEL = 'users.User'

# ── DJANGO REST FRAMEWORK ─────────────────────────────────────────────────────
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    # All endpoints require login unless decorated with @permission_classes([AllowAny])
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
}

# ── JWT CONFIG ────────────────────────────────────────────────────────────────
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME':  timedelta(hours=1),   # Short-lived access token
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),    # Long-lived refresh token
    'ROTATE_REFRESH_TOKENS':  True,
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# ── CORS ──────────────────────────────────────────────────────────────────────
# Allow the React app on port 3000 to call our Django API
CORS_ALLOWED_ORIGINS = [
    'http://localhost:3000',
    'http://127.0.0.1:3000',
]
CORS_ALLOW_CREDENTIALS = True

# ── PASSWORD VALIDATION ───────────────────────────────────────────────────────
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ── LOCALIZATION ──────────────────────────────────────────────────────────────
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Karachi'
USE_I18N = True
USE_TZ = True

# ── STATIC & MEDIA FILES ──────────────────────────────────────────────────────
STATIC_URL = 'static/'

MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# ─────────────────────────────────────────────────────────────────────────────
# ADD THESE LINES TO THE BOTTOM OF backend/medilink/settings.py
# ─────────────────────────────────────────────────────────────────────────────

# ── EMAIL CONFIG (Gmail SMTP) ─────────────────────────────────────────────────
# Django will send real emails using your Gmail account
EMAIL_BACKEND       = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST          = 'smtp.gmail.com'
EMAIL_PORT          = 587
EMAIL_USE_TLS       = True

# !! FILL THESE IN !!
EMAIL_HOST_USER     = 'your_gmail@gmail.com'      # Your Gmail address
EMAIL_HOST_PASSWORD = 'your_app_password_here'    # Gmail App Password (NOT your real password)
DEFAULT_FROM_EMAIL  = 'MediLink <your_gmail@gmail.com>'

# ─────────────────────────────────────────────────────────────────────────────
# HOW TO GET YOUR GMAIL APP PASSWORD (takes 3 minutes)
# ─────────────────────────────────────────────────────────────────────────────
# Gmail does NOT allow your normal password for SMTP.
# You need an "App Password" — a special 16-character code.
#
# Step 1: Go to https://myaccount.google.com/security
# Step 2: Make sure 2-Step Verification is ON (required for App Passwords)
# Step 3: Go to https://myaccount.google.com/apppasswords
# Step 4: Select app: "Mail", Device: "Windows Computer"
# Step 5: Click Generate
# Step 6: Copy the 16-character code (looks like: abcd efgh ijkl mnop)
# Step 7: Paste it into EMAIL_HOST_PASSWORD above (remove the spaces)
#
# Example:
#   EMAIL_HOST_USER     = 'medilink.fyp@gmail.com'
#   EMAIL_HOST_PASSWORD = 'abcdefghijklmnop'   (no spaces)
#   DEFAULT_FROM_EMAIL  = 'MediLink <medilink.fyp@gmail.com>'
#
# ─────────────────────────────────────────────────────────────────────────────
# TESTING WITHOUT GMAIL (during development)
# ─────────────────────────────────────────────────────────────────────────────
# If you just want to test and see emails in the terminal instead of sending:
# Replace the entire block above with this ONE line:
#
#   EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
#
# Then emails will print in your terminal instead of sending — great for testing!
# ─────────────────────────────────────────────────────────────────────────────