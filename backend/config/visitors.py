from rest_framework.throttling import AnonRateThrottle


def visitor_address(request):
    """The visitor's address is the first one in this header. The rest are the
    host's own machines, which change on every request. Someone could fake the
    header to get past a personal limit, so every limit also has a daily total."""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return forwarded.split(",")[0].strip() or request.META["REMOTE_ADDR"]


class VisitorLimit(AnonRateThrottle):
    """Counts what one visitor does, in memory only, so nothing is stored."""

    def __init__(self, scope, rate):
        self.scope = scope
        self.rate = rate
        super().__init__()

    def get_ident(self, request):
        return visitor_address(request)

    def allows(self, request):
        return self.allow_request(request, view=None)
