"""The demo's user model.

django-mvp stores each person's preferences on the user model, so the demo gives it the field
(docs/ui/installation.md).
"""

from django.contrib.auth.models import AbstractUser
from mvp.models import PreferencesMixin


class User(PreferencesMixin, AbstractUser):
    """A demo account: Django's own user, plus the field django-mvp keeps preferences in."""
