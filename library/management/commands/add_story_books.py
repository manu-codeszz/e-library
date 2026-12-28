import json

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand

from library.models import Book, Category

STORY_DIR = settings.BASE_DIR / 'story_books'


class Command(BaseCommand):
    help = 'Add the free public-domain storybooks in story_books/. Books already in the library are skipped.'

    def handle(self, *args, **options):
        added = 0
        for item in json.loads((STORY_DIR / 'books.json').read_text(encoding='utf-8')):
            if Book.objects.filter(title=item['title'], author=item['author']).exists():
                continue
            category, _ = Category.objects.get_or_create(name=item['category'])
            book = Book(
                title=item['title'], author=item['author'], description=item['description'],
                age_group=item['age_group'], category=category,
            )
            cover_path = STORY_DIR / f"{item['file']}.jpg"
            if cover_path.exists():  # without one, the site draws a cloth cover
                with open(cover_path, 'rb') as cover:
                    book.cover.save(cover_path.name, File(cover), save=False)
            with open(STORY_DIR / f"{item['file']}.pdf", 'rb') as pdf:
                book.file.save(f"{item['file']}.pdf", File(pdf), save=False)
            book.save()
            added += 1
        self.stdout.write(self.style.SUCCESS(f'Added {added} storybooks.'))
