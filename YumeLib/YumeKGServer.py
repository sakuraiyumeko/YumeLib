"""
🌟 YumeLib.YumeKGServer - FastAPI 服务器模块 (v1.2.0 通用自定义类型版)
支持 REST API + WebSocket 实时广播 + 跨进程 WAL 文件哨兵 + 自动托管 web/ 前端。
"""

import asyncio
from contextlib import asynccontextmanager
import os
from pathlib import Path
from typing import Optional, Set

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from importlib.resources import files
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from YumeLib import YumeKG

# ===========================
# WebSocket 广播中枢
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
    """同进程内数据变更回调：把广播投递到事件循环。"""
    if main_loop and main_loop.is_running() and active_connections:
        asyncio.run_coroutine_threadsafe(_broadcast_reload(), main_loop)


def _get_db_signature(db_path: Path) -> tuple[float, float]:
    """同时监控主库文件与 WAL 日志文件的修改时间。"""
    wal_path = Path(f"{db_path}-wal")
    m_main = os.path.getmtime(db_path) if db_path.exists() else 0.0
    m_wal = os.path.getmtime(wal_path) if wal_path.exists() else 0.0
    return (m_main, m_wal)


async def _db_file_sentinel():
    """跨进程兜底：DB / WAL 文件 mtime 变化 → 广播。"""
    db_path = Path(YumeKG._get_db_path())
    last_sig = _get_db_signature(db_path)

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
# FastAPI 生命周期与实例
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
    title="米露莉安的认知星系接口",
    version="1.2.0",
    description="支持自定义节点类型、动作标签与连线反转的知识图谱服务",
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
# 输入验证模型
# ===========================

class KnowledgeInput(BaseModel):
    source: str = Field(..., description="源节点标签")
    target: Optional[str] = Field(None, description="目标节点标签")
    action: Optional[str] = Field("NONE", description="连线动作/关系标签")
    weight: float = Field(0.0, ge=0, le=10, description="关联度权重")
    source_type: Optional[str] = Field("CONCEPT", description="源节点自定义类型")
    target_type: Optional[str] = Field("CONCEPT", description="目标节点自定义类型")
    color: Optional[str] = Field(None, description="源节点颜色，如 #RRGGBB")
    target_color: Optional[str] = Field(None, description="目标节点颜色")


class ColorInput(BaseModel):
    color: str = Field(..., description="节点颜色，如 #RRGGBB")


class EdgeUpdateInput(BaseModel):
    weight: Optional[float] = Field(None, ge=0, le=10, description="新权重")
    action: Optional[str] = Field(None, description="新动作/关系标签")


# ===========================
# WebSocket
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
# API 路由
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
        return {"status": "success", "message": f"星辰已归位：{result['source']} ✨"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/batch_input")
async def api_batch_input(items: list[KnowledgeInput]):
    count = YumeKG.batch_add_knowledge([item.model_dump() for item in items])
    return {"status": "success", "message": f"成功归位 {count} 颗星辰 ✨"}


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
        raise HTTPException(status_code=404, detail="星辰不存在")
    return {"status": "success", "message": "星辰已抹除"}


@app.patch("/api/node/{node_id}/color")
async def api_set_node_color(node_id: int, data: ColorInput):
    success = YumeKG.set_node_color(node_id, data.color)
    if not success:
        raise HTTPException(status_code=404, detail="星辰不存在")
    return {"status": "success", "message": "星辰颜色已改变 🎨"}


@app.patch("/api/edge/{edge_id}")
async def api_update_edge(edge_id: int, data: EdgeUpdateInput):
    success = YumeKG.update_edge_by_id(edge_id, weight=data.weight, action=data.action)
    if not success:
        raise HTTPException(status_code=404, detail="连线不存在")
    return {"status": "success", "message": "连线属性已更新 ⚖️"}


@app.patch("/api/edge/{edge_id}/reverse")
async def api_reverse_edge(edge_id: int):
    try:
        success = YumeKG.reverse_edge_by_id(edge_id)
        if not success:
            raise HTTPException(status_code=404, detail="连线不存在")
        return {"status": "success", "message": "连线方向已反转 🔁"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.delete("/api/edge/{edge_id}")
async def api_delete_edge(edge_id: int):
    success = YumeKG.delete_edge_by_id(edge_id)
    if not success:
        raise HTTPException(status_code=404, detail="连线不存在")
    return {"status": "success", "message": "连线已断开 ✂️"}


# ===========================
# 静态前端托管 (必须置于所有 API 路由之后)
# ===========================

WEB_DIR = Path(str(files("YumeLib") / "web"))
if WEB_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")


# ===========================
# 启动参数
# ===========================

def run_server(host: str = "127.0.0.1", port: int = 8000):
    """运行服务器（方便命令行调用）。"""
    import uvicorn
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="启动知识图谱服务器")
    parser.add_argument("--host", default="127.0.0.1", help="服务器地址")
    parser.add_argument("--port", type=int, default=8000, help="服务器端口")
    args = parser.parse_args()
    run_server(args.host, args.port)
