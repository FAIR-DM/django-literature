"""The test project's user model."""

from django.contrib.auth.models import AbstractUser
from mvp.models import PreferencesMixin


class User(PreferencesMixin, AbstractUser):
    """A user with the field django-mvp keeps each person's preferences in."""
