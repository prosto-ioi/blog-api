import logging
from celery import shared_task

logger = logging.getLogger('apps.notifications')


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def process_new_comment(self, comment_id: int):

    from asgiref.sync import async_to_sync
    from channels.layers import get_channel_layer
    from apps.blog.models import Comment

    try:
        comment = Comment.objects.select_related('post__author', 'author').get(id=comment_id)
    except Comment.DoesNotExist:
        return
    
    post = comment.post


    if comment.author != post.author:
        from apps.notifications.models import Notification
        Notification.objects.get_or_create(recipient=post.author, comment=comment)

    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
       f'post_{post.slug}_comments', 
       {
           'type': 'new_comment', 
           'data': {
                'comment_id': comment.id,
                'author': {'id': comment.author.id, 'email': comment.author.email},
                'body': comment.body,
                'created_at': comment.created_at.isoformat(),
           },
       }
    )


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def clear_expired_notifications(self):
    from django.utils import timezone
    from datetime import timedelta
    from apps.notifications.models import Notification

    threshold = timezone.now() - timedelta(days=30)
    deleted, _ = Notification.objects.filter(created_at__lt=threshold).delete()
    logger.info('Deleted %d expired notifications', deleted)

