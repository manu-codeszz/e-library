from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import login
from .forms import SignUpForm

def signup_view(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()  # creates user with username, email, password1
            login(request, user)  # auto-login after signup
            return redirect('library:book_list')
    else:
        form = SignUpForm()
    return render(request, 'accounts/signup.html', {'form': form})
