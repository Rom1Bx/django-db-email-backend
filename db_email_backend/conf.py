# db_email_backend/conf.py
from django.conf import settings

# List of email addresses that should bypass the database backend
# and be sent using the real email backend
DB_EMAIL_BACKEND_BYPASS_EMAILS = getattr(
    settings,
    'DB_EMAIL_BACKEND_BYPASS_EMAILS',
    []
)

# The real email backend to use for bypass emails
DB_EMAIL_BACKEND_REAL_BACKEND = getattr(
    settings,
    'DB_EMAIL_BACKEND_REAL_BACKEND',
    'django.core.mail.backends.smtp.EmailBackend'
)
