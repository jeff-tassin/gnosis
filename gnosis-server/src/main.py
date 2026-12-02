from pathlib import Path

import uvicorn
from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from auth.auth_utils import SESSION_COOKIE
from auth.AuthenticationError import AuthenticationError
from db.connection_manager import ConnectionManager

ConnectionManager.initialize()

from routes import login, me, notes, projects, tags

app = FastAPI(title="Gnosis Server")


@app.exception_handler(AuthenticationError)
async def auth_error_handler(_request: Request, _exc: AuthenticationError):
    response = JSONResponse(
        status_code=401,
        content={"detail": "Invalid credentials"},
    )
    response.delete_cookie(key=SESSION_COOKIE)
    return response


api_router = APIRouter(prefix="/api")
api_router.include_router(login.router)
api_router.include_router(me.router)
api_router.include_router(notes.router)
api_router.include_router(projects.router)
api_router.include_router(tags.router)

app.include_router(api_router)

SERVER_ROOT = Path(__file__).resolve().parents[1]

app.mount("/static", StaticFiles(directory=SERVER_ROOT / "static"), name="static")

# Built SPA (gnosis-client). The client project is expected to sit next to this
# one; check_dir=False so the API still starts before the client is built.
CLIENT_DIST = SERVER_ROOT.parent / "gnosis-client" / "dist"

app.mount(
    "/assets",
    StaticFiles(directory=CLIENT_DIST / "assets", check_dir=False),
    name="assets",
)


@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not Found")
    file = (CLIENT_DIST / full_path).resolve()
    if full_path and file.is_relative_to(CLIENT_DIST) and file.is_file():
        return FileResponse(file)
    # Client-side routes (e.g. /notes/123) fall back to the SPA entry point.
    index = CLIENT_DIST / "index.html"
    if not index.is_file():
        raise HTTPException(
            status_code=404,
            detail="Client not built — run `yarn build` in gnosis-client",
        )
    return FileResponse(index)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7078)
