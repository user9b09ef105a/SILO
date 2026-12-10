from urllib.parse import urlparse
from django.http import JsonResponse

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}

class LocalOnlyMutationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        host = urlparse("http://" + request.get_host()).hostname or ""
        if host not in {"127.0.0.1", "localhost", "::1"}:
            return JsonResponse({"error": "SILO Desk is local-only."}, status=403)
        if request.method not in SAFE_METHODS:
            origin = request.headers.get("Origin")
            if origin:
                parsed = urlparse(origin)
                if (parsed.hostname or "").lower() not in {"127.0.0.1", "localhost", "::1"}:
                    return JsonResponse({"error": "SILO Desk only accepts local-origin mutations."}, status=403)
        response = self.get_response(request)
        response["X-Frame-Options"] = "DENY"
        response["Cache-Control"] = "no-store"
        return response
