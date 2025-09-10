# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.core.files.base import ContentFile
from django.core.mail.backends.base import BaseEmailBackend
from django.utils.module_loading import import_string

from .models import Email, EmailAlternative, EmailAttachment
from .conf import DB_EMAIL_BACKEND_BYPASS_EMAILS, DB_EMAIL_BACKEND_REAL_BACKEND

class DBEmailBackend(BaseEmailBackend):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Initialize the real email backend for bypass emails
        if DB_EMAIL_BACKEND_BYPASS_EMAILS:
            backend_class = import_string(DB_EMAIL_BACKEND_REAL_BACKEND)
            self.real_backend = backend_class(*args, **kwargs)
        else:
            self.real_backend = None

    def _should_bypass_email(self, email_message):
        """Check if this email should bypass the database and be sent for real"""
        if not DB_EMAIL_BACKEND_BYPASS_EMAILS:
            return False

        # Check all recipients (to, cc, bcc)
        all_recipients = []
        all_recipients.extend(email_message.to or [])
        all_recipients.extend(email_message.cc or [])
        all_recipients.extend(email_message.bcc or [])

        # Check if any recipient is in the bypass list
        for recipient in all_recipients:
            if recipient.lower() in [email.lower() for email in DB_EMAIL_BACKEND_BYPASS_EMAILS]:
                return True
        return False

    def send_messages(self, email_messages):
        if not email_messages:
            return 0

        # Separate bypass emails from database emails
        bypass_messages = []
        db_messages = []

        for msg in email_messages:
            if self._should_bypass_email(msg):
                bypass_messages.append(msg)
            else:
                db_messages.append(msg)

        sent_count = 0

        # Send bypass emails using the real backend
        if bypass_messages and self.real_backend:
            try:
                sent_count += self.real_backend.send_messages(bypass_messages)
            except Exception:
                if not self.fail_silently:
                    raise

        # Store remaining emails in database
        for msg in db_messages:
            try:
                email = Email.objects.create(
                    subject=msg.subject,
                    body=msg.body,
                    content_subtype=msg.content_subtype,
                    from_email=msg.from_email,
                    to='; '.join(msg.to),
                    cc='; '.join(msg.cc),
                    bcc='; '.join(msg.bcc),
                    headers='\n'.join('{}: {}'.format(k, v)
                                      for k, v in msg.extra_headers.items()),
                )
                alternatives = getattr(msg, 'alternatives', [])
                for content, mimetype in alternatives:
                    EmailAlternative.objects.create(
                        email=email,
                        content=content,
                        mimetype=mimetype or '',
                    )

                for filename, content, mimetype in msg.attachments:
                    attachment = EmailAttachment.objects.create(
                        email=email,
                        filename=filename,
                        mimetype=mimetype or '',
                    )
                    attachment.file.save(filename, ContentFile(content))

                sent_count += 1

            except Exception:
                if not self.fail_silently:
                    raise

        return sent_count
