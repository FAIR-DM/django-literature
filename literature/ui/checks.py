"""System checks for the settings a lookup reads."""

from django.core import checks
from django.core.exceptions import ImproperlyConfigured

from literature.ui.lookup import config

#: The reader of each setting and the identifier of the error it raises.
SETTINGS = (
    ("literature_ui.E001", config.contact),
    ("literature_ui.E002", config.limit),
    ("literature_ui.E003", config.period),
)


def check_lookup_settings(app_configs=None, **kwargs):
    """Report a lookup setting that is wrong, and a contact that is missing.

    Each reader in ``literature.ui.lookup.config`` owns its rule, so a wrong
    value is reported with the message that reader raises.

    Args:
        app_configs: The app configs Django is checking, or ``None`` for all.
        **kwargs: The rest of the check framework's arguments.

    Returns:
        An ``Error`` for each wrong setting, and a ``Warning`` when the
        contact is empty and nothing else is wrong with it.
    """
    messages = []
    contact = None
    for check_id, read in SETTINGS:
        try:
            value = read()
        except ImproperlyConfigured as exc:
            messages.append(checks.Error(str(exc), id=check_id))
            continue
        if read is config.contact:
            contact = value
    if contact == "":
        messages.append(
            checks.Warning(
                "LITERATURE['LOOKUP_CONTACT'] is not set. Lookups give outside "
                "services no address to reach you at; set it to an email address "
                "or a web address.",
                id="literature_ui.W001",
            )
        )
    return messages
