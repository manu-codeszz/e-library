"""Local development only: production settings with debug on."""
from .settings import *  # noqa: F401,F403

DEBUG = True
ALLOWED_HOSTS = []  # with DEBUG on, Django allows localhost only
