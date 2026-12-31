from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from core.health import health
from events.views import OrderPageView
# Feature name in settings.FEATURES -> its URLs
FEATURE_URLS = {
    "events": "events.urls",
    "payments": "payments.urls",
}


def feature_urls():
    """The API addresses of the features that are switched on."""
    return [
        path("", include(urls))
        for name, urls in FEATURE_URLS.items()
        if settings.FEATURES[name]
    ]


# The simple order page is a web page, not part of the API.
page_urls = (
    [path("go/<str:code>/", OrderPageView.as_view(), name="order-page")]
    if settings.FEATURES["events"]
    else []
)

# An installed Android app keeps calling the version it was made for. When
# something has to change in a way that breaks it, add api/v2/ and keep this.
api_urls = [path("", include("accounts.urls")), *feature_urls()]

urlpatterns = [
    path("health/", health, name="health"),
    *page_urls,
    path("admin/", admin.site.urls),
    path("api/v1/", include(api_urls)),
]
if settings.API_DOCS_ENABLED:
    urlpatterns += [
        path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
        path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
        path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    ]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
handler500 = "core.errors.server_error"
