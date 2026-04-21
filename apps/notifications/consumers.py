import json
import logging
from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from rest_framework_simplejwt.tokens import AccessToken 
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

logger = logging.getLogger('apps.notifications')


class CommentConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        user =  await self.authenticate()
        if user is None:
            await self.close(code=4001)
            return
        
        slug = self.scope['url_route']['kwargs']['slug']
        if not await self._post_exists(slug):
            await self.close(code=4004)
            return
        
        self.group_name = f'post_{slug}_comments'
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
          if hasattr(self, 'group_name'):
              await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        pass

    async def new_comment(self, event):
        await self.send(text_data=json.dumps(event['data']))

    async def _authenticate(self):
        query_string = self.scope.get('query_string', b'').decode()
        params = parse_qs(query_string)
        token_key = params.get('token', [None])[0]
        if not token_key:
            return None
        return await self.__get_user_from_token(token_key)
    
    @database_sync_to_async
    def _get_user_from_token(self, token_key):
        from apps.users.models import User
        try:
            token = AccessToken(token_key)
            return User.objects.get(id=token['user_id'])
        except (InvalidToken, TokenError, User.DoesNotExist):
            return None
        
    @database_sync_to_async
    def _post_exists(self, slug):
        from apps.blog.models import Post
        return Post.objects.filter(slug=slug).exists()
    