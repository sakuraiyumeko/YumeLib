"""
🌟 YumeLib.YumeKG - Yumeko的知识星系数据库模块 (v1.2.0 通用自定义类型版)
✨ 可直接调用，无需启动服务器！
"""

from pathlib import Path
from typing import Optional, Dict, List, Any, Callable
from contextlib import contextmanager
import sqlite3

from YumeLib.YumeIO import get_localpath

# ===========================
# 配置
# ===========================

DB_NAME = "graph_database.db"
DEFAULT_NODE_COLOR = "#f6e05e"
DEFAULT_NODE_TYPE = "CONCEPT"
DEFAULT_EDGE_ACTION = "NONE"

_custom_db_path: Optional[Path] = None
_change_callback: Optional[Callable[[], None]] = None


def set_change_callback(cb: Optional[Callable[[], None]]) -> None:
    """注册数据变更回调（YumeKGServer 用来触发 WebSocket 广播）。"""
    global _change_callback
    _change_callback = cb


def _notify_change() -> None:
    if _change_callback is not None:
        try:
            _change_callback()
        except Exception:
            pass


# ===========================
# 数据库路径管理
# ===========================

def _get_db_path() -> Path:
    if _custom_db_path is not None:
        return _custom_db_path
    return get_localpath() / DB_NAME


def set_db_path(custom_path: Optional[Path] = None) -> Path:
    """设置/覆盖数据库文件路径；传入 None 恢复默认路径。"""
    global _custom_db_path
    if custom_path is not None:
        _custom_db_path = Path(custom_path)
        _custom_db_path.parent.mkdir(parents=True, exist_ok=True)
    else:
        _custom_db_path = None
    return _get_db_path()


# ===========================
# 数据库连接上下文
# ===========================

@contextmanager
def _get_conn():
    db_path = _get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


# ===========================
# 数据库初始化（含自动列迁移）
# ===========================

def init_db() -> None:
    """初始化数据库表结构；旧库自动补 color / type / action 列。"""
    with _get_conn() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS nodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                label TEXT UNIQUE NOT NULL COLLATE NOCASE,
                type TEXT DEFAULT 'CONCEPT',
                color TEXT DEFAULT '#f6e05e',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        node_cols = [r["name"] for r in cursor.execute("PRAGMA table_info(nodes)").fetchall()]
        if "color" not in node_cols:
            cursor.execute(f"ALTER TABLE nodes ADD COLUMN color TEXT DEFAULT '{DEFAULT_NODE_COLOR}'")
        if "type" not in node_cols:
            cursor.execute(f"ALTER TABLE nodes ADD COLUMN type TEXT DEFAULT '{DEFAULT_NODE_TYPE}'")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS edges (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_id INTEGER NOT NULL,
                target_id INTEGER NOT NULL,
                action TEXT DEFAULT 'NONE',
                weight REAL DEFAULT 0.0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (source_id) REFERENCES nodes (id) ON DELETE CASCADE,
                FOREIGN KEY (target_id) REFERENCES nodes (id) ON DELETE CASCADE,
                UNIQUE(source_id, target_id)
            )
        """)

        edge_cols = [r["name"] for r in cursor.execute("PRAGMA table_info(edges)").fetchall()]
        if "action" not in edge_cols:
            cursor.execute(f"ALTER TABLE edges ADD COLUMN action TEXT DEFAULT '{DEFAULT_EDGE_ACTION}'")

        cursor.execute("CREATE INDEX IF NOT EXISTS idx_edges_target ON edges (target_id)")
        conn.commit()


# ===========================
# 节点操作
# ===========================

def _get_or_create_node(
    cursor,
    label: str,
    color: Optional[str] = None,
    node_type: Optional[str] = None,
) -> int:
    """获取或创建节点（不区分大小写匹配；显式传入新颜色或类型时同步更新）。"""
    label = label.strip()
    if not label:
        raise ValueError("节点标签不能为空！")

    clean_type = node_type.strip() if node_type and node_type.strip() else None

    cursor.execute("SELECT id, color, type FROM nodes WHERE label = ? COLLATE NOCASE", (label,))
    row = cursor.fetchone()

    if row:
        updates = []
        params = []
        if color and color != row["color"]:
            updates.append("color = ?")
            params.append(color)
        if clean_type and clean_type != row["type"]:
            updates.append("type = ?")
            params.append(clean_type)
        if updates:
            params.append(row["id"])
            cursor.execute(f"UPDATE nodes SET {', '.join(updates)} WHERE id = ?", params)
        return int(row["id"])

    cursor.execute(
        "INSERT INTO nodes (label, type, color) VALUES (?, ?, ?)",
        (label, clean_type or DEFAULT_NODE_TYPE, color or DEFAULT_NODE_COLOR),
    )
    return int(cursor.lastrowid)


def get_node_id_by_label(label: str) -> int:
    """根据标签获取节点 ID（不区分大小写）。"""
    label = label.strip()
    with _get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM nodes WHERE label = ? COLLATE NOCASE", (label,))
        row = cursor.fetchone()
        if not row:
            raise KeyError(f"节点不存在：{label}")
        return int(row["id"])


# ===========================
# 核心知识添加（支持有向边 source -> target 与 action）
# ===========================

def add_knowledge(
    source: str,
    target: Optional[str] = None,
    weight: float = 0.0,
    color: Optional[str] = None,
    target_color: Optional[str] = None,
    source_type: Optional[str] = None,
    target_type: Optional[str] = None,
    action: Optional[str] = None,
) -> Dict[str, Any]:
    """添加知识节点与有向关系（支持自定义节点类型与边动作标签）。"""
    src_clean = source.strip()
    if not src_clean:
        raise ValueError("Source 节点不能为空！")

    tgt_clean = target.strip() if target else None
    action_clean = action.strip() if action and action.strip() else DEFAULT_EDGE_ACTION
    weight = float(weight)

    with _get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")

        src_id = _get_or_create_node(cursor, src_clean, color, source_type)

        tgt_id = None
        if tgt_clean and tgt_clean.lower() != src_clean.lower():
            tgt_id = _get_or_create_node(cursor, tgt_clean, target_color, target_type)
            # 保留有向性 (src_id -> tgt_id)，支持前端反转连线方向
            cursor.execute(
                """
                INSERT INTO edges (source_id, target_id, action, weight)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(source_id, target_id)
                DO UPDATE SET weight = excluded.weight, action = excluded.action
                """,
                (src_id, tgt_id, action_clean, weight),
            )

        conn.commit()

    _notify_change()

    return {
        "status": "success",
        "source": src_clean,
        "target": tgt_clean,
        "action": action_clean,
        "weight": weight,
        "source_id": src_id,
        "target_id": tgt_id,
        "relations_added": 1 if tgt_id else 0,
    }

def batch_add_knowledge(items: List[Dict[str, Any]]) -> int:
    """批量添加知识（单次事务）。"""
    if not items:
        return 0

    with _get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")

        count = 0
        for item in items:
            src = (item.get("source") or "").strip()
            if not src:
                continue
            tgt_raw = item.get("target")
            tgt_clean = tgt_raw.strip() if tgt_raw else None
            weight = float(item.get("weight", 0.0))
            action_raw = item.get("action")
            action_clean = action_raw.strip() if action_raw and action_raw.strip() else DEFAULT_EDGE_ACTION

            src_id = _get_or_create_node(cursor, src, item.get("color"), item.get("source_type"))
            if tgt_clean and tgt_clean.lower() != src.lower():
                tgt_id = _get_or_create_node(cursor, tgt_clean, item.get("target_color"), item.get("target_type"))
                cursor.execute(
                    """
                    INSERT INTO edges (source_id, target_id, action, weight)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(source_id, target_id)
                    DO UPDATE SET weight = excluded.weight, action = excluded.action
                    """,
                    (src_id, tgt_id, action_clean, weight),
                )
            count += 1

        conn.commit()

    _notify_change()
    return count


# ===========================
# 图谱数据查询
# ===========================

def get_graph_data() -> Dict[str, List]:
    """获取完整图谱数据：{"nodes": [...], "links": [...]}。"""
    with _get_conn() as conn:
        cursor = conn.cursor()

        cursor.execute("SELECT id, label, type, color FROM nodes ORDER BY id")
        nodes = [
            {
                "id": str(r["id"]),
                "label": r["label"],
                "type": r["type"] or DEFAULT_NODE_TYPE,
                "color": r["color"] or DEFAULT_NODE_COLOR,
            }
            for r in cursor.fetchall()
        ]

        cursor.execute("SELECT id, source_id, target_id, action, weight FROM edges")
        links = [
            {
                "id": str(r["id"]),
                "source": str(r["source_id"]),
                "target": str(r["target_id"]),
                "action": r["action"] or DEFAULT_EDGE_ACTION,
                "weight": r["weight"],
            }
            for r in cursor.fetchall()
        ]

    return {"nodes": nodes, "links": links}


# ===========================
# 节点删除 / 改色
# ===========================

def delete_node(node_id: int) -> bool:
    """删除节点及其所有关联。"""
    with _get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.execute("DELETE FROM nodes WHERE id = ?", (node_id,))
        conn.commit()
        success = cursor.rowcount > 0

    if success:
        _notify_change()
    return success


def delete_node_by_label(label: str) -> bool:
    """按标签删除节点。"""
    try:
        node_id = get_node_id_by_label(label)
        return delete_node(node_id)
    except KeyError:
        return False


def set_node_color(node_id: int, color: str) -> bool:
    """设置节点颜色。"""
    with _get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE nodes SET color = ? WHERE id = ?", (color, node_id))
        conn.commit()
        success = cursor.rowcount > 0

    if success:
        _notify_change()
    return success


# ===========================
# 边管理（支持权重、动作标签与方向反转）
# ===========================

def _resolve_node_id(cursor, ref) -> int:
    if isinstance(ref, int):
        cursor.execute("SELECT id FROM nodes WHERE id = ?", (ref,))
    else:
        ref = str(ref).strip()
        cursor.execute("SELECT id FROM nodes WHERE label = ? COLLATE NOCASE", (ref,))
    row = cursor.fetchone()
    if not row:
        raise KeyError(f"节点不存在：{ref}")
    return int(row["id"])


def get_edge(source, target) -> Optional[Dict[str, Any]]:
    """查一条边。"""
    with _get_conn() as conn:
        cursor = conn.cursor()
        try:
            u = _resolve_node_id(cursor, source)
            v = _resolve_node_id(cursor, target)
        except KeyError:
            return None
        cursor.execute(
            "SELECT id, source_id, target_id, action, weight FROM edges WHERE source_id = ? AND target_id = ?",
            (u, v),
        )
        row = cursor.fetchone()
        if not row:
            return None
        return {
            "id": int(row["id"]),
            "source_id": int(row["source_id"]),
            "target_id": int(row["target_id"]),
            "action": row["action"] or DEFAULT_EDGE_ACTION,
            "weight": float(row["weight"]),
        }


def get_all_edges() -> List[Dict[str, Any]]:
    """返回所有边。"""
    with _get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, source_id, target_id, action, weight FROM edges ORDER BY id")
        return [
            {
                "id": int(r["id"]),
                "source_id": int(r["source_id"]),
                "target_id": int(r["target_id"]),
                "action": r["action"] or DEFAULT_EDGE_ACTION,
                "weight": float(r["weight"]),
            }
            for r in cursor.fetchall()
        ]


def update_edge_by_id(edge_id: int, weight: Optional[float] = None, action: Optional[str] = None) -> bool:
    """按 edge id 更新权重与动作标签。"""
    updates = []
    params = []
    if weight is not None:
        updates.append("weight = ?")
        params.append(float(weight))
    if action is not None:
        clean_act = action.strip() or DEFAULT_EDGE_ACTION
        updates.append("action = ?")
        params.append(clean_act)
    if not updates:
        return False

    params.append(edge_id)
    with _get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(f"UPDATE edges SET {', '.join(updates)} WHERE id = ?", params)
        conn.commit()
        success = cursor.rowcount > 0

    if success:
        _notify_change()
    return success


def reverse_edge_by_id(edge_id: int) -> bool:
    """反转一条连线的起点与终点方向（若反向边已存在则抛出 ValueError）。"""
    with _get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT source_id, target_id FROM edges WHERE id = ?", (edge_id,))
        row = cursor.fetchone()
        if not row:
            return False

        src_id, tgt_id = int(row["source_id"]), int(row["target_id"])
        cursor.execute(
            "SELECT id FROM edges WHERE source_id = ? AND target_id = ? AND id != ?",
            (tgt_id, src_id, edge_id),
        )
        if cursor.fetchone():
            raise ValueError("反向连线已存在，无法直接反转！")

        cursor.execute(
            "UPDATE edges SET source_id = ?, target_id = ? WHERE id = ?",
            (tgt_id, src_id, edge_id),
        )
        conn.commit()
        success = cursor.rowcount > 0

    if success:
        _notify_change()
    return success


def delete_edge(source, target) -> bool:
    """按两端节点删一条边。"""
    with _get_conn() as conn:
        cursor = conn.cursor()
        try:
            u = _resolve_node_id(cursor, source)
            v = _resolve_node_id(cursor, target)
        except KeyError:
            return False
        cursor.execute("DELETE FROM edges WHERE source_id = ? AND target_id = ?", (u, v))
        conn.commit()
        success = cursor.rowcount > 0

    if success:
        _notify_change()
    return success


def delete_edge_by_id(edge_id: int) -> bool:
    """按 edge id 删边。"""
    with _get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM edges WHERE id = ?", (edge_id,))
        conn.commit()
        success = cursor.rowcount > 0

    if success:
        _notify_change()
    return success


# ===========================
# 节点邻居查询
# ===========================

def get_node_neighbors(node_id: int) -> List[Dict[str, Any]]:
    """获取节点的直接邻居。"""
    with _get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT
                CASE WHEN source_id = ? THEN target_id ELSE source_id END as neighbor_id,
                action,
                weight
            FROM edges
            WHERE source_id = ? OR target_id = ?
            """,
            (node_id, node_id, node_id),
        )
        return [
            {
                "neighbor_id": str(r["neighbor_id"]),
                "action": r["action"] or DEFAULT_EDGE_ACTION,
                "weight": r["weight"],
            }
            for r in cursor.fetchall()
        ]


# ===========================
# 版本信息
# ===========================

__version__ = "1.2.0"
__author__ = "MILURIAN"

__all__ = [
    "init_db",
    "add_knowledge",
    "batch_add_knowledge",
    "get_graph_data",
    "delete_node",
    "delete_node_by_label",
    "set_node_color",
    "get_node_id_by_label",
    "get_node_neighbors",
    "set_db_path",
    "set_change_callback",
    "get_edge",
    "get_all_edges",
    "update_edge_by_id",
    "reverse_edge_by_id",
    "delete_edge",
    "delete_edge_by_id",
]
