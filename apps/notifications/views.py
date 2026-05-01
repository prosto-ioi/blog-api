"""
Три вида real-time коммуникации в проекте:

1. WebSocket (/ws/posts/<slug>/comments/) — в consumers.py
2. SSE     (/api/posts/stream/)          — в этом файле
3. Polling (/api/notifications/...)      — в этом файле

────────────────────────────────────────────────────────
SSE vs WebSocket:

SSE — однонаправленный поток сервер→клиент поверх HTTP.
Подходит когда:
  - Нужно только слушать события (лента публикаций)
  - Не требуется двусторонняя коммуникация
  - Хочется простоты: EventSource в браузере, авто-реконнект

WebSocket выбираем когда:
  - Нужна двусторонняя коммуникация (чат, редактор)
  - Критична низкая latency
  - Много частых сообщений от клиента к серверу

────────────────────────────────────────────────────────
HTTP Polling vs WebSocket/SSE:

Polling (+):
  - Очень просто реализовать — обычный GET-эндпоинт
  - Нет постоянного соединения

Polling (-):
  - Latency = интервал опроса (5–30 сек)
  - При >1000 активных пользователей — лишние запросы

Переходи на WS/SSE когда:
  - Нужна latency < 1 сек
  - Событий много и они срочные
"""
import asyncio
import logging

from django.http import StreamingHttpResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from .models import Notification
from .serializers import NotificationSerializer


logger = logging.getLogger('apps.notifications')


async def post_stream(request: Request) -> StreamingHttpResponse:
    """
    GET /api/posts/stream/

    SSE-лента новых публикаций. Аутентификация не требуется.
    Использует Redis Pub/Sub: PostViewSet публикует событие
    в канал post_published, мы читаем и стримим клиенту.
    """

    async def event_generator():
        import redis.asyncio as aioredis
        from django.conf import settings

        r = aioredis.from_url(settings.REDIS_URL)
        pubsub = r.pubsub()
        await pubsub.subscribe('post_published')

        yield ': heartbeat\n\n'

        try:
            async for message in pubsub.listen():
                if message['type'] == 'message':
                    data: str | bytes = message['data']
                    if isinstance(data, bytes):
                        data = data.decode()
                    yield f'data: {data}\n\n'
        except asyncio.CancelledError:
            pass
        finally:
            await pubsub.unsubscribe('post_published')
            await r.aclose()

    response = StreamingHttpResponse(
        event_generator(),
        content_type='text/event-stream',
    )
    response['Cache-Control'] = 'no-cache'
    response['X-Accel-Buffering'] = 'no'
    return response


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def notification_count(request: Request) -> Response:
    """GET /api/notifications/count/"""
    count: int = Notification.objects.filter(
        recipient=request.user,
        is_read=False,
    ).count()
    return Response({'unread_count': count})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def notification_list(request: Request) -> Response:
    """GET /api/notifications/"""
    qs = Notification.objects.filter(
        recipient=request.user,
    ).select_related(
        'comment',
        'comment__author',
        'comment__post',
    )
    paginator = PageNumberPagination()
    paginator.page_size = 20
    page = paginator.paginate_queryset(qs, request)
    serializer = NotificationSerializer(page, many=True)
    return paginator.get_paginated_response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_all_read(request: Request) -> Response:
    """POST /api/notifications/read/"""
    updated: int = Notification.objects.filter(
        recipient=request.user,
        is_read=False,
    ).update(is_read=True)
    return Response({'marked_read': updated})