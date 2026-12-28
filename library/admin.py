from django.contrib import admin
from .models import Book, Category, SavedBook

admin.site.register(Category)

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('title','author','age_group','language','is_downloadable','download_count')

@admin.register(SavedBook)
class SavedBookAdmin(admin.ModelAdmin):
    list_display = ('user','book','saved_at')
