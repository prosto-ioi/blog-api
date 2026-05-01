import logging

from celery import shared_task


logger = logging.getLogger('apps.notifications')


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    max_retries=3,
)
def process_new_comment(self, comment_id: int) -> None:
    """
    Обрабатывает side effects после создания комментария:
        1. Создаёт Notification для автора поста.
        2. Отправляет WebSocket-событие через Channels.

    Retries важны: Redis или БД могут временно быть
    недоступны — без retry пользователь никогда
    не получит уведомление и WS-событие.
    """
    from asgiref.sync import async_to_sync
    from channels.layers import get_channel_layer

    from apps.blog.models import Comment

    try:
        comment = (
            Comment.objects
            .select_related('post__author', 'author')
            .get(id=comment_id)
        )
    except Comment.DoesNotExist:
        logger.warning(
            'process_new_comment: comment %s not found',
            comment_id,
        )
        return

    post = comment.post

    if comment.author != post.author:
        from apps.notifications.models import Notification

        Notification.objects.get_or_create(
            recipient=post.author,
            comment=comment,
        )
        logger.info(
            'Notification created for user %s',
            post.author.email,
        )

    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f'post_{post.slug}_comments',
        {
            'type': 'new_comment',
            'data': {
                'comment_id': comment.id,
                'author': {
                    'id': comment.author.id,
                    'email': comment.author.email,
                },
                'body': comment.body,
                'created_at': comment.created_at.isoformat(),
            },
        },
    )
    logger.info('WS event sent for post %s', post.slug)


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    max_retries=3,
)
def clear_expired_notifications(self) -> None:
    """
    Удаляет уведомления старше 30 дней.

    Retries важны: при timeout БД задача должна
    повториться, иначе старые записи накапливаются.
    """
    from datetime import timedelta

    from django.utils import timezone

    from apps.notifications.models import Notification

    threshold = timezone.now() - timedelta(days=30)
    deleted, _ = Notification.objects.filter(
        created_at__lt=threshold,
    ).delete()
    logger.info('Deleted %d expired notifications', deleted)