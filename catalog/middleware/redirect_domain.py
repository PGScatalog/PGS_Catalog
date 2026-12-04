from urllib.parse import urlparse

from django.http import HttpResponseRedirect, HttpResponsePermanentRedirect
from pgs_web import constants


class RedirectToDefaultDomainMiddleware:
    """
    Redirect requests made on any host other than the default domain
    (e.g. the appspot.com address) to the same path on the default domain.

    The default domain is read from ``constants.USEFUL_URLS["PGS_WEBSITE_URL"]``,
    which is expected to be a full URL including the scheme
    (e.g. ``https://www.pgscatalog.org``). If that constant is missing or empty,
    the middleware does nothing and passes every request through.

    The path and query string are preserved, so
    ``https://wrong-host.appspot.com/browse/studies/?page=3`` is redirected to
    ``https://www.pgscatalog.org/browse/studies/?page=3``.

    Notes:
        - Only install this middleware in production (e.g. via an environment
          flag), otherwise localhost would be redirected to the live site.
        - Paths starting with ``/_ah/`` (App Engine warmup and health checks)
          are never redirected, since those requests must be answered directly.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        # Strip any trailing slash so we can append the request path later, which contains a leading slash already.
        self.default_url = (constants.USEFUL_URLS.get("PGS_WEBSITE_URL") or "").rstrip("/")
        self.default_host = urlparse(self.default_url).hostname

    def __call__(self, request):
        # Host of the incoming request, without the port (e.g. "localhost:8000" -> "localhost")
        host = request.get_host().split(":")[0]

        if (
            self.default_host
            and host != self.default_host
            and not request.path.startswith("/_ah/")  # App Engine health checks, warmup
        ):
            # 302 for testing, switch to HttpResponsePermanentRedirect for final
            return HttpResponseRedirect(f"{self.default_url}{request.get_full_path()}")

        return self.get_response(request)
