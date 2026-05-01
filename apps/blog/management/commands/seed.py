from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Seed database with test data'

    def handle(self, *args, **kwargs) -> None:
        from apps.blog.models import Category, Comment, Post, Tag
        from apps.users.models import User

        admin_user, created = User.objects.get_or_create(
            email='admin@blog.com',
            defaults={
                'first_name': 'Admin',
                'last_name': 'User',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()

        users: list[User] = []
        for i in range(1, 4):
            email = f'user{i}@blog.com'
            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    'first_name': 'User',
                    'last_name': str(i),
                },
            )
            if created:
                user.set_password('pass1234')
                user.save()
            users.append(user)

        cat_data: list[tuple[str, str, str, str]] = [
            ('Technology', 'technology', 'Технологии', 'Технология'),
            ('Science', 'science', 'Наука', 'Ғылым'),
            ('Travel', 'travel', 'Путешествия', 'Саяхат'),
        ]
        cats: list[Category] = []
        for name, slug, name_ru, name_kk in cat_data:
            cat, _ = Category.objects.get_or_create(
                slug=slug,
                defaults={
                    'name': name,
                    'name_ru': name_ru,
                    'name_kk': name_kk,
                },
            )
            cats.append(cat)

        tag_data: list[tuple[str, str]] = [
            ('python', 'python'),
            ('django', 'django'),
            ('api', 'api'),
            ('redis', 'redis'),
        ]
        tags: list[Tag] = []
        for name, slug in tag_data:
            tag, _ = Tag.objects.get_or_create(
                slug=slug,
                defaults={'name': name},
            )
            tags.append(tag)

        for i in range(1, 6):
            slug = f'test-post-{i}'
            if not Post.objects.filter(slug=slug).exists():
                post = Post.objects.create(
                    author=admin_user,
                    title=f'Test Post {i}',
                    slug=slug,
                    body=f'Body of test post {i}. ' * 10,
                    category=cats[i % len(cats)],
                    status='published' if i % 2 == 0 else 'draft',
                )
                post.tags.set(tags[:2])
                Comment.objects.create(
                    post=post,
                    author=users[0],
                    body=f'Comment on post {i}',
                )
                Comment.objects.create(
                    post=post,
                    author=users[1],
                    body=f'Another comment on post {i}',
                )

        self.stdout.write(
            self.style.SUCCESS('Database seeded successfully.')
        )