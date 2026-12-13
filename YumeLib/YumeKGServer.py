"""
🌟 YumeLib.YumeKGServer - FastAPI Server Module (v1.3.0)
Decoupled galaxy viewer server: supports runtime .db hot-swapping, REST API, and WebSocket live sync.
"""

import asyncio
from contextlib import asynccontextmanager
from importlib.resources import files
import os
from pathlib import Path
import shutil
from typing import Optional, Set

from fastapi import FastAPI, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from YumeLib import YumeKG
from YumeLib.YumeI18n import t

# ===========================
# WebSocket Broadcast Hub
# ===========================

active_connections: Set[WebSocket] = set()
main_loop: Optional[asyncio.AbstractEventLoop] = None


async def _broadcast_reload():
    dead = set()
    for ws in list(active_connections):
        try:
            await ws.send_text("reload")
        except Exception:
            dead.add(ws)
    active_connections.difference_update(dead)


def _schedule_broadcast():
    if main_loop and main_loop.is_running() and active_connections:
        asyncio.run_coroutine_threadsafe(_broadcast_reload(), main_loop)


def _get_db_signature(db_path: Path) -> tuple[str, float, float]:
    wal_path = Path(f"{db_path}-wal")
    m_main = os.path.getmtime(db_path) if db_path.exists() else 0.0
    m_wal = os.path.getmtime(wal_path) if wal_path.exists() else 0.0
    return (str(db_path), m_main, m_wal)


async def _db_file_sentinel():
    last_sig = _get_db_signature(Path(YumeKG._get_db_path()))

    while True:
        try:
            await asyncio.sleep(0.4)
            current_db = Path(YumeKG._get_db_path())
            sig = _get_db_signature(current_db)
            if sig != last_sig:
                last_sig = sig
                if active_connections:
                    await _broadcast_reload()
        except asyncio.CancelledError:
            break
        except Exception:
            pass


# ===========================
# FastAPI Lifespan & App
# ===========================

@asynccontextmanager
async def lifespan(app: FastAPI):
    global main_loop
    main_loop = asyncio.get_running_loop()

    YumeKG.init_db()
    YumeKG.set_change_callback(_schedule_broadcast)
    sentinel_task = asyncio.create_task(_db_file_sentinel())

    try:
        yield
    finally:
        YumeKG.set_change_callback(None)
        sentinel_task.cancel()
        active_connections.clear()


app = FastAPI(
    title="Yumeko's Knowledge Galaxy API",
    version="1.3.0",
    description="Decoupled, real-time knowledge graph engine powering Yumeko's interactive Knowledge Galaxy—featuring runtime .db hot-swapping, custom node types, directed edge actions, and WebSocket live sync.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ===========================
# Request Schemas
# ===========================

class KnowledgeInput(BaseModel):
    source: str = Field(..., description="Source node label")
    target: Optional[str] = Field(None, description="Target node label")
    action: Optional[str] = Field("NONE", description="Directed edge action or relation label")
    weight: float = Field(0.0, ge=0, le=10, description="Association weight (0-10)")
    source_type: Optional[str] = Field("CONCEPT", description="Custom type of the source node")
    target_type: Optional[str] = Field("CONCEPT", description="Custom type of the target node")
    color: Optional[str] = Field(None, description="Source node hex color, e.g., #RRGGBB")
    target_color: Optional[str] = Field(None, description="Target node hex color, e.g., #RRGGBB")


class ColorInput(BaseModel):
    color: str = Field(..., description="Node hex color, e.g., #RRGGBB")


class EdgeUpdateInput(BaseModel):
    weight: Optional[float] = Field(None, ge=0, le=10, description="Updated association weight (0-10)")
    action: Optional[str] = Field(None, description="Updated edge action or relation label")


class DbSwitchInput(BaseModel):
    db_path: str = Field(..., description="Local file path to an existing SQLite .db file")


# ===========================
# WebSocket Endpoint
# ===========================

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    active_connections.add(websocket)
    try:
        while True:
            await websocket.receive_text()
    except (WebSocketDisconnect, ConnectionResetError):
        active_connections.discard(websocket)
    except Exception:
        active_connections.discard(websocket)


# ===========================
# Database Hot-Swap API (Front-end Import)
# ===========================

@app.get("/api/db/info")
async def api_db_info():
    current = Path(YumeKG._get_db_path())
    return {
        "name": current.name,
        "path": str(current.resolve()),
        "exists": current.exists(),
    }


@app.post("/api/db/upload")
async def api_db_upload(file: UploadFile = File(...)):
    """Import a .db file uploaded from the browser and switch active galaxy immediately."""
    if not file.filename or not file.filename.lower().endswith((".db", ".sqlite", ".sqlite3")):
        raise HTTPException(status_code=400, detail="Please select a valid SQLite database (.db / .sqlite)")

    import_dir = Path.cwd() / ".yumekg_imported"
    import_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(file.filename).name
    target_path = import_dir / safe_name

    with open(target_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    YumeKG.set_db_path(target_path)
    YumeKG.init_db()
    _schedule_broadcast()
    return {
        "status": "success",
        "name": safe_name,
        "path": str(target_path.resolve()),
        "message": f"Galaxy loaded: {safe_name} 🌌",
    }


@app.post("/api/db/switch")
async def api_db_switch(data: DbSwitchInput):
    """Switch active galaxy directly to a local .db path."""
    target = Path(data.db_path).expanduser()
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail=f"Database file not found: {target}")

    YumeKG.set_db_path(target)
    YumeKG.init_db()
    _schedule_broadcast()
    return {
        "status": "success",
        "name": target.name,
        "path": str(target.resolve()),
        "message": f"Switched to galaxy: {target.name} 🌌",
    }


# ===========================
# Graph REST API Routes
# ===========================

@app.post("/api/input")
async def api_input(data: KnowledgeInput):
    try:
        result = YumeKG.add_knowledge(
            data.source,
            data.target,
            data.weight,
            color=data.color,
            target_color=data.target_color,
            source_type=data.source_type,
            target_type=data.target_type,
            action=data.action,
        )
        return {"status": "success", "message": t("star_aligned", source=result["source"])}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/batch_input")
async def api_batch_input(items: list[KnowledgeInput]):
    count = YumeKG.batch_add_knowledge([item.model_dump() for item in items])
    return {"status": "success", "message": t("stars_aligned_batch", count=count)}


@app.get("/api/graph")
async def api_graph():
    return YumeKG.get_graph_data()


@app.get("/api/edges")
async def api_edges():
    return {"edges": YumeKG.get_all_edges()}


@app.delete("/api/node/{node_id}")
async def api_delete_node(node_id: int):
    success = YumeKG.delete_node(node_id)
    if not success:
        raise HTTPException(status_code=404, detail=t("star_404"))
    return {"status": "success", "message": t("star_erased")}


@app.patch("/api/node/{node_id}/color")
async def api_set_node_color(node_id: int, data: ColorInput):
    success = YumeKG.set_node_color(node_id, data.color)
    if not success:
        raise HTTPException(status_code=404, detail=t("star_404"))
    return {"status": "success", "message": t("star_color_updated")}


@app.patch("/api/edge/{edge_id}")
async def api_update_edge(edge_id: int, data: EdgeUpdateInput):
    success = YumeKG.update_edge_by_id(edge_id, weight=data.weight, action=data.action)
    if not success:
        raise HTTPException(status_code=404, detail=t("link_404"))
    return {"status": "success", "message": t("link_updated")}


@app.patch("/api/edge/{edge_id}/reverse")
async def api_reverse_edge(edge_id: int):
    try:
        success = YumeKG.reverse_edge_by_id(edge_id)
        if not success:
            raise HTTPException(status_code=404, detail=t("link_404"))
        return {"status": "success", "message": t("link_reversed")}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.delete("/api/edge/{edge_id}")
async def api_delete_edge(edge_id: int):
    success = YumeKG.delete_edge_by_id(edge_id)
    if not success:
        raise HTTPException(status_code=404, detail=t("link_404"))
    return {"status": "success", "message": t("link_severed")}


# ===========================
# Static Frontend Mount (Must be placed after all API routes)
# ===========================

WEB_DIR = Path(str(files("YumeLib") / "web"))
if WEB_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")


# ===========================
# Entrypoint
# ===========================

def run_server(host: str = "127.0.0.1", port: int = 8000):
    """Run the Knowledge Galaxy server."""
    import uvicorn
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Start the Knowledge Galaxy server")
    parser.add_argument("--host", default="127.0.0.1", help="Host address to bind")
    parser.add_argument("--port", type=int, default=8000, help="Port number to listen on")
    args = parser.parse_args()
    run_server(args.host, args.port)