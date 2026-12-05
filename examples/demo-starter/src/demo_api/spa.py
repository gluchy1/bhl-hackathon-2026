from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import Scope


class SpaFiles(StaticFiles):
    """Serve index.html for page navigations to unknown paths so client-side routes survive
    reloads. API calls and missing assets (stale chunks after a rebuild) keep their 404."""

    async def get_response(self, path: str, scope: Scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as err:
            if err.status_code != 404 or not _is_navigation(path, scope):
                raise
            return await super().get_response("index.html", scope)


def _is_navigation(path: str, scope: Scope) -> bool:
    # StaticFiles passes an os.path-normalized path, so on Windows it arrives as "api\\nope".
    if path.replace("\\", "/").split("/", 1)[0] in {"api", "assets"}:
        return False
    accept = dict(scope["headers"]).get(b"accept", b"")
    return b"text/html" in accept
