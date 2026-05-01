from decouple import config, Csv


SECRET_KEY: str = config('BLOG_SECRET_KEY')
DEBUG: bool = config('BLOG_DEBUG', default=False, cast=bool)
ALLOWED_HOSTS: list[str] = config(
    'BLOG_ALLOWED_HOSTS',
    default='',
    cast=Csv(),
)

DB_NAME: str = config('BLOG_DB_NAME', default='blog')
DB_USER: str = config('BLOG_DB_USER', default='postgres')
DB_PASSWORD: str = config('BLOG_DB_PASSWORD', default='')
DB_HOST: str = config('BLOG_DB_HOST', default='localhost')
DB_PORT: int = config('BLOG_DB_PORT', default='5432', cast=int)

REDIS_URL: str = config(
    'BLOG_REDIS_URL',
    default='redis://localhost:6379/0',
)
ENV_ID: str = config('BLOG_ENV_ID', default='local')

CELERY_BROKER_URL: str = config(
    'BLOG_CELERY_BROKER_URL',
    default='redis://localhost:6379/1',
)
FLOWER_USER: str = config('BLOG_FLOWER_USER', default='admin')
FLOWER_PASSWORD: str = config('BLOG_FLOWER_PASSWORD', default='changeme')