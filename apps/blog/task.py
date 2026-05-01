import json
import logging

from celery import shared_task


logger = logging.getLogger('apps.blog')


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    max_retries=3,
)
def invalidate_posts_cache(self) -> None:
  
    #Инвалидирует кеш списка постов для всех языков.

    from django.core.cache import cache

    for lang in ['en', 'ru', 'kk']:
        cache.delete(f'published_posts_list_{lang}')
    logger.info('Posts cache invalidated')


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    max_retries=3,
)
def publish_scheduled_posts(self) -> None:

    import redis as redis_lib
    from django.conf import settings
    from django.utils import timezone

    from apps.blog.models import Post

    now = timezone.now()
    posts = Post.objects.filter(
        status=Post.Status.SCHEDULED,
        publish_at__lte=now,
    ).select_related('author')

    r = redis_lib.from_url(settings.REDIS_URL)

    for post in posts:
        post.status = Post.Status.PUBLISHED
        post.save(update_fields=['status'])

        payload = json.dumps({
            'post_id': post.id,
            'title': post.title,
            'slug': post.slug,
            'author': {
                'id': post.author.id,
                'email': post.author.email,
            },
            'published_at': now.isoformat(),
        })
        r.publish('post_published', payload)
        logger.info('Auto-published post: %s', post.slug)

    invalidate_posts_cache.delay()


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    max_retries=3,
)
def generate_daily_stats(self) -> None:

    from datetime import timedelta

    from django.utils import timezone

    from apps.blog.models import Comment, Post
    from apps.users.models import User

    since = timezone.now() - timedelta(hours=24)
    new_posts = Post.objects.filter(created_at__gte=since).count()
    new_comments = Comment.objects.filter(created_at__gte=since).count()
    new_users = User.objects.filter(date_joined__gte=since).count()

    logger.info(
        'Daily stats — posts: %d, comments: %d, users: %d',
        new_posts,
        new_comments,
        new_users,
    )