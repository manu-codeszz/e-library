from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q, Case, When, IntegerField, Value
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, HttpResponseForbidden, HttpResponse
from django.db import IntegrityError
from django.conf import settings
import os
import mimetypes

from .models import Book, SavedBook, Category


# ---------------------------------------------------------------------------
# Smart search helper — relevance-ranked, multi-field, partial matching
# ---------------------------------------------------------------------------
def smart_book_search(queryset, query):
    """
    Returns the queryset filtered and annotated with a relevance score.

    Priority tiers (higher = more relevant):
      4 — title starts with the query
      3 — title contains the query
      2 — author contains the query
      1 — category name / language / description contains the query

    Duplicate PKs are eliminated via .distinct().
    """
    q = query.strip()
    if not q:
        return queryset

    # Split into individual tokens so "harry potter" matches both words
    tokens = q.split()

    # Build the combined filter: every token must appear somewhere in the book
    combined_filter = Q()
    for token in tokens:
        token_filter = (
            Q(title__icontains=token)
            | Q(author__icontains=token)
            | Q(description__icontains=token)
            | Q(language__icontains=token)
            | Q(category__name__icontains=token)
        )
        combined_filter &= token_filter

    # Relevance annotation (uses the original full query, not split tokens)
    relevance = Case(
        # Tier 4: title starts with query (best match)
        When(title__istartswith=q, then=Value(4)),
        # Tier 3: title contains query anywhere
        When(title__icontains=q, then=Value(3)),
        # Tier 2: author contains query
        When(author__icontains=q, then=Value(2)),
        # Tier 1: category / language / description contains query
        When(category__name__icontains=q, then=Value(1)),
        When(language__icontains=q, then=Value(1)),
        When(description__icontains=q, then=Value(1)),
        default=Value(0),
        output_field=IntegerField(),
    )

    return (
        queryset
        .filter(combined_filter)
        .annotate(relevance=relevance)
        .order_by('-relevance', '-popularity', '-created_at')
        .distinct()
    )


# ---------------------------------------------------------------------------
# Views
# ---------------------------------------------------------------------------

def book_list(request):
    q           = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', None)
    language    = request.GET.get('language', None)

    books = Book.objects.select_related('category').all()

    # Optional category filter (sidebar / dropdown)
    if category_id:
        books = books.filter(category_id=category_id)

    # Optional language filter
    if language:
        books = books.filter(language__iexact=language)

    # Smart multi-field search
    if q:
        books = smart_book_search(books, q)
    else:
        # Default ordering when no search query
        books = books.order_by('-popularity', '-created_at')

    # Saved books for the current user (to show saved state on cards)
    user_saved_books = []
    if request.user.is_authenticated:
        user_saved_books = list(
            SavedBook.objects.filter(user=request.user).values_list('book_id', flat=True)
        )

    # All categories for filter dropdown
    categories = Category.objects.all()

    # Distinct languages for filter dropdown
    languages = (
        Book.objects.exclude(language='')
        .values_list('language', flat=True)
        .distinct()
        .order_by('language')
    )

    context = {
        'books':           books,
        'q':               q,
        'categories':      categories,
        'languages':       languages,
        'user_saved_books': user_saved_books,
        'selected_cat':    category_id,
        'selected_lang':   language,
    }
    return render(request, 'library/book_list.html', context)


def book_detail(request, pk):
    book  = get_object_or_404(Book, pk=pk)
    saved = False
    if request.user.is_authenticated:
        saved = SavedBook.objects.filter(user=request.user, book=book).exists()
    return render(request, 'library/book_detail.html', {'book': book, 'saved': saved})


def book_read(request, pk):
    book      = get_object_or_404(Book, pk=pk)
    file_path = book.file.path
    if not os.path.exists(file_path):
        return HttpResponse("File not found.", status=404)
    mime_type, _ = mimetypes.guess_type(file_path)
    response = FileResponse(open(file_path, 'rb'), content_type=mime_type)
    response['Content-Disposition'] = f'inline; filename="{os.path.basename(file_path)}"'
    return response


def book_download(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if not book.is_downloadable:
        return HttpResponseForbidden("This book is not available for download.")
    file_path = os.path.join(settings.MEDIA_ROOT, book.file.name)
    if os.path.exists(file_path):
        book.download_count += 1
        book.save(update_fields=['download_count'])
        return FileResponse(
            open(file_path, 'rb'),
            as_attachment=True,
            filename=os.path.basename(file_path),
        )
    return HttpResponseForbidden("File not found.")


@login_required
def save_toggle(request, pk):
    book = get_object_or_404(Book, pk=pk)
    try:
        sb, created = SavedBook.objects.get_or_create(user=request.user, book=book)
        if not created:
            sb.delete()
    except IntegrityError:
        pass
    return redirect('library:book_detail', pk=pk)


@login_required
def saved_books(request):
    saved = SavedBook.objects.filter(user=request.user).select_related('book').order_by('-saved_at')
    return render(request, 'library/saved_books.html', {'saved': saved})


def home_view(request):
    categories    = Category.objects.all()[:6]
    featured_books = Book.objects.order_by('-popularity')[:6]
    recent_books  = Book.objects.order_by('-created_at')[:6]

    user_saved_books = []
    if request.user.is_authenticated:
        user_saved_books = list(
            SavedBook.objects.filter(user=request.user).values_list('book_id', flat=True)
        )

    context = {
        'categories':      categories,
        'featured_books':  featured_books,
        'recent_books':    recent_books,
        'user_saved_books': user_saved_books,
    }
    return render(request, 'library/home.html', context)
