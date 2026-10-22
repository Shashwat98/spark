"""Production entry point: the API plus the built PWA (`just serve`; D-057)."""

from app.main import create_app
from app.pwa import DEFAULT_DIST

app = create_app(pwa_dist=DEFAULT_DIST)
