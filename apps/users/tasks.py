import logging

from celery import shared_task


logger = logging.getLogger('apps.users')


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    max_retries=3,
)
def send_welcome_email(self, user_id: int) -> None:

    from django.core.mail import send_mail
    from django.template.loader import render_to_string
    from django.utils import translation

    from apps.users.models import User

    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        logger.warning('send_welcome_email: user %s not found', user_id)
        return

    try:
        with translation.override(user.language):
            subject = render_to_string(
                'emails/welcome/subject.txt',
                {'user': user},
            ).strip()
            body = render_to_string(
                'emails/welcome/body.txt',
                {'user': user},
            )
        send_mail(subject, body, 'noreply@blogapi.com', [user.email])
        logger.info('Welcome email sent to: %s', user.email)
    except Exception as exc:
        logger.exception(
            'Failed to send welcome email to: %s',
            user.email,
        )
        raise exc
