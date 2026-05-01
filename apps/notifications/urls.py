from django.urls import path

from .views import mark_all_read, notification_count, notification_list


urlpatterns = [
    path('', notification_list, name='notification-list'),
    path('count/', notification_count, name='notification-count'),
    path('read/', mark_all_read, name='notification-read'),
]