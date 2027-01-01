# core: settings, feature switches, errors, uploads, queue, health

## backend/core/celery.py
app = Celery('mitnity')

## backend/core/errors.py
# How errors reach the user. A 500 error shows only the request ID (see core/request_id.py); search the log for that ID...
def exception_handler(exc, context)  # Expected errors become JSON; unexpected ones are logged by module.
def server_error(request)  # Never shows internal details to the user.

## backend/core/health.py
def health(request)  # Can this server do its work? Says nothing about what is broken.

## backend/core/queue.py
RETRY = {'autoretry_for': (Exception,), 'retry_backoff': 10, 'max_retries': 3, 'ignore_result': True}
def queue_task(task, **kwargs)  # Send work to Celery. Returns False if the queue is unreachable.

## backend/core/request_id.py
# Gives every request an ID. It appears in the X-Request-ID response header and in every log line written while that re...
request_id_var = ContextVar('request_id', default='-')
class RequestIDMiddleware()
  def __init__(get_response)
  def __call__(request)
class RequestIDFilter(Filter)
  def filter(record)

## backend/core/settings/base.py
# The basics: apps, middleware, database, language and files.
def get_env(key, default=None, cast=str)  # Read a setting from .env.
def get_env_list(key, default='')  # For values with commas between them.
BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = get_env('DJANGO_DEBUG', False, cast=bool)
SECRET_KEY = (hidden)
if not SECRET_KEY: ...
ALLOWED_HOSTS = get_env_list('ALLOWED_HOSTS', '*' if DEBUG else '')
API_DOCS_ENABLED = get_env('API_DOCS_ENABLED', DEBUG, cast=bool)
DEFAULT_APPS = ['django.contrib.admin', 'django.contrib.auth', 'django.contrib.contenttypes', 'django....
LOCAL_APPS = ['accounts', 'events', 'communication', 'payments', 'verification']
THIRD_PARTY_APPS = ['corsheaders', 'rest_framework', 'rest_framework_simplejwt.token_blacklist', 'phonenum...
INSTALLED_APPS = DEFAULT_APPS + LOCAL_APPS + THIRD_PARTY_APPS
MIDDLEWARE = ['core.request_id.RequestIDMiddleware', 'django.middleware.security.SecurityMiddleware'...
DATABASES = {'default': {'ENGINE': 'django.db.backends.postgresql', 'NAME': get_env('POSTGRES_DB'),...
TIME_ZONE = 'Asia/Dhaka'
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
PHONENUMBER_DEFAULT_REGION = 'BD'

## backend/core/settings/cache.py
# Redis: the cache, admin logins and request limits. Also used by Celery.
REDIS_HOST = get_env('REDIS_HOST', 'redis')
REDIS_PORT = get_env('REDIS_PORT', '6379')
REDIS_PASSWORD = (hidden)
_login = f':{REDIS_PASSWORD}@' if REDIS_PASSWORD else ''
REDIS_BASE_URL = f'redis://{_login}{REDIS_HOST}:{REDIS_PORT}'
CACHES = {'default': {'BACKEND': 'django_redis.cache.RedisCache', 'LOCATION': f'{REDIS_BASE_URL}...
SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
VERIFICATION_SETTINGS = {'EXPIRY_MINUTES': get_env('VERIFICATION_EXPIRY_MINUTES', 10, cast=int), 'MAX_ATTEMPTS'...

## backend/core/settings/features.py
# On/off switches. Change one in .env, for example FEATURE_EVENTS=False. A switched-off feature has no URLs, so nobody ...
FEATURES = {'events': get_env('FEATURE_EVENTS', 'True', cast=bool), 'payments': get_env('FEATURE_P...

## backend/core/settings/schedule.py
# Work that starts by the clock. The celery_beat container runs it.
CELERY_BEAT_SCHEDULE = {'retry-refunds': {'task': 'payments.tasks.retry_refunds', 'schedule': 60 * 60}}
if FEATURES['events']: ...

## backend/core/settings/security.py
# Login, permissions, request limits, HTTPS and logging.
AUTH_USER_MODEL = 'accounts.User'
AUTHENTICATION_BACKENDS = ['accounts.backends.EmailOrPhoneBackend']
REST_FRAMEWORK = {'DEFAULT_AUTHENTICATION_CLASSES': ('rest_framework_simplejwt.authentication.JWTAuthent...
SIMPLE_JWT = {'ACCESS_TOKEN_LIFETIME': timedelta(minutes=get_env('JWT_ACCESS_TOKEN_LIFETIME', 30, ca...
if not DEBUG: ...
DATA_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024

## backend/core/settings/third_party.py
# Other websites and services: the frontend, email, Celery, SMS and Stripe.
CORS_ALLOWED_ORIGINS = get_env_list('CORS_ALLOWED_ORIGINS')
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = get_env_list('CSRF_TRUSTED_ORIGINS')
PUBLIC_URL = get_env('PUBLIC_URL', 'http://localhost:8000').rstrip('/')
ORDER_PAGE_URL = (get_env('ORDER_PAGE_URL') or f'{PUBLIC_URL}/go').rstrip('/')
EMAIL_BACKEND = get_env('EMAIL_BACKEND', 'django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = get_env('EMAIL_HOST')
EMAIL_PORT = get_env('EMAIL_PORT', 587, cast=int)
EMAIL_USE_TLS = get_env('EMAIL_USE_TLS', True, cast=bool)
EMAIL_HOST_USER = get_env('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = (hidden)
DEFAULT_FROM_EMAIL = get_env('DEFAULT_FROM_EMAIL', 'noreply@example.com')
CELERY_BROKER_URL = f'{REDIS_BASE_URL}/0'
CELERY_TASK_PUBLISH_RETRY = False
TWILIO_ACCOUNT_SID = get_env('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = (hidden)
TWILIO_PHONE_NUMBER = get_env('TWILIO_PHONE_NUMBER')
STRIPE_SECRET_KEY = (hidden)
STRIPE_WEBHOOK_SECRET = (hidden)

## backend/core/tests.py
switch controls urls; celery can reach redis; health; crash is traceable but hides details; login is rate limited and header cannot bypass it

## backend/core/uploads.py
MAX_IMAGE_BYTES = 5 * 1024 * 1024
IMAGE_TYPES = {'JPEG': 'jpg', 'PNG': 'png', 'WEBP': 'webp'}
class SafeImageField(ImageField)  # Checks size and real content, and replaces the user's file name.
  def to_internal_value(data)  [raises ValidationError]

## backend/core/urls.py
FEATURE_URLS = {'events': 'events.urls', 'payments': 'payments.urls'}
def feature_urls()  # The API addresses of the features that are switched on.
page_urls = [path('go/<str:code>/', OrderPageView.as_view(), name='order-page')] if settings.FEATUR...
  path('', include('accounts.urls'))
  *feature_urls()
  path('health/', health, name='health')
  *page_urls
  path('admin/', admin.site.urls)
  path('api/v1/', include(api_urls))
if settings.API_DOCS_ENABLED: ...
if settings.DEBUG: ...
handler500 = 'core.errors.server_error'
