from django.db import models
from django.contrib.auth.models import User

# Age group choices
AGE_GROUPS = (
    ('kids', 'Kids'),
    ('teens', 'Teens'),
    ('adults', 'Adults'),
)

# Category model for books
class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name

# Book model
class Book(models.Model):
    title       = models.CharField(max_length=255, db_index=True)          # indexed for fast search
    author      = models.CharField(max_length=255, blank=True, db_index=True)
    description = models.TextField(blank=True)
    cover       = models.ImageField(upload_to='covers/', blank=True, null=True)
    file        = models.FileField(upload_to='books/')                     # PDF/ePub
    language    = models.CharField(max_length=50, default='English', db_index=True)
    age_group   = models.CharField(max_length=10, choices=AGE_GROUPS, default='kids')
    category    = models.ForeignKey(
        Category, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='books'
    )
    created_at      = models.DateTimeField(auto_now_add=True)
    download_count  = models.PositiveIntegerField(default=0)
    popularity      = models.PositiveIntegerField(default=0)  # For featured books
    is_downloadable = models.BooleanField(default=True)

    def __str__(self):
        return self.title


# SavedBook model
class SavedBook(models.Model):
    user    = models.ForeignKey(User, on_delete=models.CASCADE, related_name='saved_books')
    book    = models.ForeignKey(Book, on_delete=models.CASCADE)
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'book')

    def __str__(self):
        return f"{self.user.username} saved {self.book.title}"
