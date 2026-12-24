from django.utils.cache import add_never_cache_headers


class PrivateResponseMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.path.startswith("/api/v1/") and request.path != "/api/v1/health/":
            add_never_cache_headers(response)
        return response


class ContextMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/api/v1/") and "active_context" in request.session:
            request.user.session_context = request.session["active_context"]
        return self.get_response(request)
