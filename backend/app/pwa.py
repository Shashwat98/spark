"""Serving the built PWA from the API (ARCHITECTURE §1, D-057).

In production the laptop runs one process: FastAPI serves `/api`, `/health` and the
built app from `frontend/dist`, and `tailscale serve` puts it on the tailnet over HTTPS.
`just serve` builds the app and starts it (`app.serve:app`).
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, RedirectResponse

# backend/app/pwa.py -> repo root
DEFAULT_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

# Vite's hashed bundles never change under the same name; everything else (index.html,
# the service worker, the manifest, icons) must be checked every time so updates arrive.
IMMUTABLE = "public, max-age=31536000, immutable"
REVALIDATE = "no-cache"


def mount_pwa(app: FastAPI, dist: Path) -> None:
    """Serve `dist` for every path the API doesn't own. Call after the API routers."""
    root = dist.resolve()
    index = root / "index.html"
    if not index.is_file():
        raise RuntimeError(f"No built app at {root}. Run `just build-web` first.")

    @app.post("/share-target", include_in_schema=False)
    async def share_before_worker() -> RedirectResponse:
        """Android shares here; the service worker normally answers (P1-16). Before it's
        installed, land on the app rather than an error."""
        return RedirectResponse("/", status_code=303)

    @app.get("/{path:path}", include_in_schema=False)
    async def pwa(path: str) -> FileResponse:
        if path == "api" or path.startswith("api/"):
            raise HTTPException(status_code=404)
        file = (root / path).resolve()
        if path and file.is_file() and file.is_relative_to(root):
            cache = IMMUTABLE if path.startswith("assets/") else REVALIDATE
            return FileResponse(file, headers={"Cache-Control": cache})
        if "." in path.rsplit("/", 1)[-1]:
            raise HTTPException(status_code=404)  # a missing file, not an app route
        return FileResponse(index, headers={"Cache-Control": REVALIDATE})
