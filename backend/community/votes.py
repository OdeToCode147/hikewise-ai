"""Lets visitors confirm or dispute an identification, without accounts."""

import hashlib
import hmac

from django.conf import settings

# From the original Hikewise epics.
CONFIRMS_NEEDED = 3
DISPUTES_NEEDED = 2


def verdict(sighting):
    votes = [vote.agrees for vote in sighting.votes.all()]
    agree, disagree = votes.count(True), votes.count(False)
    if disagree >= DISPUTES_NEEDED and disagree >= agree:
        return "disputed"
    if agree >= CONFIRMS_NEEDED and agree > disagree:
        return "confirmed"
    return "unconfirmed"


def visitor_id(address):
    """The same visitor always gets the same code, but a code cannot be turned back
    into an address without our secret key."""
    return hmac.new(
        settings.SECRET_KEY.encode(), address.encode(), hashlib.sha256
    ).hexdigest()
