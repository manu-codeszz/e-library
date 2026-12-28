import json
import tempfile
from io import StringIO
from pathlib import Path
from unittest import mock

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .management.commands import add_story_books
from .models import Book, Category, SavedBook


class PageTests(TestCase):
    """Every page renders, and its controls still reach the right views."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user('reader', password='pw')
        cls.category = Category.objects.create(name='History')
        cls.book = Book.objects.create(
            title='Plassey', author='A. Rao', file='books/p.pdf', category=cls.category)
        Book.objects.create(title='Algebra', file='books/a.pdf', language='Hindi')

    def test_empty_library_renders(self):
        Book.objects.all().delete()
        for name in ('home', 'library:book_list', 'accounts:login', 'accounts:signup'):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_home_links_to_books_and_categories(self):
        page = self.client.get('/')
        self.assertContains(page, reverse('library:book_detail', args=[self.book.pk]))
        self.assertContains(page, f'?category={self.category.pk}')

    def test_search_and_filters_combine(self):
        page = self.client.get(reverse('library:book_list'), {'q': 'plassey', 'category': self.category.pk})
        self.assertContains(page, 'value="plassey"')
        self.assertContains(page, f'<option value="{self.category.pk}" selected>')
        self.assertContains(page, 'Plassey')
        self.assertNotContains(page, 'Algebra')

    def test_save_and_remove(self):
        self.client.force_login(self.user)
        toggle = reverse('library:save_toggle', args=[self.book.pk])
        self.assertContains(self.client.get(toggle, follow=True), 'is-saved')
        self.assertContains(self.client.get(reverse('library:saved_books')), toggle)
        self.client.get(toggle)
        self.assertFalse(SavedBook.objects.exists())
        self.assertContains(self.client.get(reverse('library:saved_books')), 'No saved books yet')

    def test_download_disabled_is_shown(self):
        Book.objects.filter(pk=self.book.pk).update(is_downloadable=False)
        page = self.client.get(reverse('library:book_detail', args=[self.book.pk]))
        self.assertContains(page, 'Download disabled')
        self.assertNotContains(page, reverse('library:book_download', args=[self.book.pk]))


class StoryBookTests(TestCase):
    def test_adds_once(self):
        with tempfile.TemporaryDirectory() as tmp, self.settings(MEDIA_ROOT=f'{tmp}/media'), \
                mock.patch.object(add_story_books, 'STORY_DIR', Path(tmp)):
            Path(tmp, 'books.json').write_text(json.dumps([{
                'title': 'Fables', 'author': 'Aesop', 'description': 'd',
                'age_group': 'kids', 'category': 'Fairy tales', 'file': 'fables'}]))
            Path(tmp, 'fables.pdf').write_bytes(b'%PDF-1.4')
            Path(tmp, 'fables.jpg').write_bytes(b'jpg')
            call_command('add_story_books', stdout=StringIO())
            call_command('add_story_books', stdout=StringIO())
            book = Book.objects.get()
            read = self.client.get(reverse('library:book_read', args=[book.pk]))
            self.assertEqual(read['Content-Type'], 'application/pdf')
            read.close()
