"""The public site: production settings, with its address and secret key kept out of the code."""
import os

from .settings import *  # noqa: F401,F403

SECRET_KEY = os.environ['ELIBRARY_SECRET_KEY']
ALLOWED_HOSTS = [os.environ['ELIBRARY_HOST']]
