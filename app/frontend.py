import mimetypes
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

DIST_DIR = Path(__file__).resolve().parents[1] / "dist" / "spa"

# Windows can map .js to text/plain in its registry, and browsers then refuse
# to run the scripts.
mimetypes.add_type("text/javascript", ".js")


class SinglePageApp(StaticFiles):
    """
    Serve the built React app, answering unknown paths with index.html so that
    React Router pages such as /history survive a refresh.
    """

    async def get_response(self, path, scope):
        try:
            return await super().get_response(path, scope)
        except HTTPException as exc:
            url_path = scope["path"]
            is_page = not url_path.startswith(("/api/", "/assets/")) and url_path != "/api"
            if exc.status_code == 404 and is_page:
                return await super().get_response("index.html", scope)
            raise


def mount_frontend(application: FastAPI) -> None:
    # check_dir=False: the API still starts if the website is not built yet
    application.mount(
        "/",
        SinglePageApp(directory=DIST_DIR, html=True, check_dir=False),
        name="frontend",
    )
