"""
  YumeLib.YumeKG - Yumeko's Knowledge Galaxy Database Module (v1.3.0)
  Supports both multi-instance KnowledgeGalaxy(db_path) and zero-config module-level functions!
"""

from pathlib import Path
from typing import Optional, Dict, List, Any, Callable, Union
from contextlib import contextmanager
import sqlite3

from YumeLib.YumeI18n import t

# ===========================
# Defaults
# ===========================

DB_NAME = "graph_database.db"
DEFAULT_NODE_COLOR = "#f6e05e"
DEFAULT_NODE_TYPE = "CONCEPT"
DEFAULT_EDGE_ACTION = "NONE"


# ===========================
# Multi-Instance Galaxy Engine
# ===========================

class KnowledgeGalaxy:
    """An isolated SQLite-backed knowledge graph instance."""

    def __init__(self, db_path: Optional[Union[str, Path]] = None, auto_init: bool = True):
        self._custom_db_path: Optional[Path] = None
        self._change_callback: Optional[Callable[[], None]] = None
        if db_path is not None:
            self.set_db_path(db_path)
        if auto_init:
            self.init_db()

    def set_change_callback(self, cb: Optional[Callable[[], None]]) -> None:
        self._change_callback = cb

    def _notify_change(self) -> None:
        if self._change_callback is not None:
            try:
                self._change_callback()
            except Exception:
                pass

    def get_db_path(self) -> Path:
        if self._custom_db_path is not None:
            return self._custom_db_path
        return Path.cwd() / DB_NAME

    def set_db_path(self, custom_path: Optional[Union[str, Path]] = None) -> Path:
        if custom_path is not None:
            self._custom_db_path = Path(custom_path)
            self._custom_db_path.parent.mkdir(parents=True, exist_ok=True)
        else:
            self._custom_db_path = None
        return self.get_db_path()

    @contextmanager
    def _get_conn(self):
        db_path = self.get_db_path()
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def init_db(self) -> None:
        with self._get_conn() as conn:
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

    def _get_or_create_node(
        self,
        cursor,
        label: str,
        color: Optional[str] = None,
        node_type: Optional[str] = None,
    ) -> int:
        label = label.strip()
        if not label:
            raise ValueError(t("node_empty"))

        clean_type = node_type.strip() if node_type and node_type.strip() else None
        cursor.execute("SELECT id, color, type FROM nodes WHERE label = ? COLLATE NOCASE", (label,))
        row = cursor.fetchone()

        if row:
            updates, params = [], []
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

    def get_node_id_by_label(self, label: str) -> int:
        label = label.strip()
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM nodes WHERE label = ? COLLATE NOCASE", (label,))
            row = cursor.fetchone()
            if not row:
                raise KeyError(t("node_not_found", label=label))
            return int(row["id"])

    def add_knowledge(
        self,
        source: str,
        target: Optional[str] = None,
        weight: float = 0.0,
        color: Optional[str] = None,
        target_color: Optional[str] = None,
        source_type: Optional[str] = None,
        target_type: Optional[str] = None,
        action: Optional[str] = None,
    ) -> Dict[str, Any]:
        src_clean = source.strip()
        if not src_clean:
            raise ValueError(t("source_empty"))

        tgt_clean = target.strip() if target else None
        action_clean = action.strip() if action and action.strip() else DEFAULT_EDGE_ACTION
        weight = float(weight)

        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA foreign_keys = ON")

            src_id = self._get_or_create_node(cursor, src_clean, color, source_type)
            tgt_id = None
            if tgt_clean and tgt_clean.lower() != src_clean.lower():
                tgt_id = self._get_or_create_node(cursor, tgt_clean, target_color, target_type)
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

        self._notify_change()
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

    def batch_add_knowledge(self, items: List[Dict[str, Any]]) -> int:
        if not items:
            return 0

        with self._get_conn() as conn:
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

                src_id = self._get_or_create_node(cursor, src, item.get("color"), item.get("source_type"))
                if tgt_clean and tgt_clean.lower() != src.lower():
                    tgt_id = self._get_or_create_node(cursor, tgt_clean, item.get("target_color"), item.get("target_type"))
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

        self._notify_change()
        return count

    def get_graph_data(self) -> Dict[str, List]:
        with self._get_conn() as conn:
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
        
    def delete_node(self, node_id: int) -> bool:
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("PRAGMA foreign_keys = ON")
            cursor.execute("DELETE FROM nodes WHERE id = ?", (node_id,))
            conn.commit()
            success = cursor.rowcount > 0
        if success:
            self._notify_change()
        return success

    def delete_node_by_label(self, label: str) -> bool:
        try:
            return self.delete_node(self.get_node_id_by_label(label))
        except KeyError:
            return False

    def set_node_color(self, node_id: int, color: str) -> bool:
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE nodes SET color = ? WHERE id = ?", (color, node_id))
            conn.commit()
            success = cursor.rowcount > 0
        if success:
            self._notify_change()
        return success

    def _resolve_node_id(self, cursor, ref) -> int:
        if isinstance(ref, int):
            cursor.execute("SELECT id FROM nodes WHERE id = ?", (ref,))
        else:
            ref = str(ref).strip()
            cursor.execute("SELECT id FROM nodes WHERE label = ? COLLATE NOCASE", (ref,))
        row = cursor.fetchone()
        if not row:
            raise KeyError(t("node_not_found", label=ref))
        return int(row["id"])

    def get_edge(self, source, target) -> Optional[Dict[str, Any]]:
        with self._get_conn() as conn:
            cursor = conn.cursor()
            try:
                u = self._resolve_node_id(cursor, source)
                v = self._resolve_node_id(cursor, target)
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

    def get_all_edges(self) -> List[Dict[str, Any]]:
        with self._get_conn() as conn:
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

    def update_edge_by_id(self, edge_id: int, weight: Optional[float] = None, action: Optional[str] = None) -> bool:
        updates, params = [], []
        if weight is not None:
            updates.append("weight = ?")
            params.append(float(weight))
        if action is not None:
            updates.append("action = ?")
            params.append(action.strip() or DEFAULT_EDGE_ACTION)
        if not updates:
            return False

        params.append(edge_id)
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(f"UPDATE edges SET {', '.join(updates)} WHERE id = ?", params)
            conn.commit()
            success = cursor.rowcount > 0
        if success:
            self._notify_change()
        return success

    def reverse_edge_by_id(self, edge_id: int) -> bool:
        with self._get_conn() as conn:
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
                raise ValueError(t("reverse_exists"))

            cursor.execute(
                "UPDATE edges SET source_id = ?, target_id = ? WHERE id = ?",
                (tgt_id, src_id, edge_id),
            )
            conn.commit()
            success = cursor.rowcount > 0
        if success:
            self._notify_change()
        return success

    def delete_edge(self, source, target) -> bool:
        with self._get_conn() as conn:
            cursor = conn.cursor()
            try:
                u = self._resolve_node_id(cursor, source)
                v = self._resolve_node_id(cursor, target)
            except KeyError:
                return False
            cursor.execute("DELETE FROM edges WHERE source_id = ? AND target_id = ?", (u, v))
            conn.commit()
            success = cursor.rowcount > 0
        if success:
            self._notify_change()
        return success

    def delete_edge_by_id(self, edge_id: int) -> bool:
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM edges WHERE id = ?", (edge_id,))
            conn.commit()
            success = cursor.rowcount > 0
        if success:
            self._notify_change()
        return success

    def get_node_neighbors(self, node_id: int) -> List[Dict[str, Any]]:
        with self._get_conn() as conn:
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
# Default Global Instance & Backward-Compatible Wrappers
# ===========================

_default_galaxy = KnowledgeGalaxy(auto_init=False)

def get_default_galaxy() -> KnowledgeGalaxy:
    return _default_galaxy

def _get_db_path() -> Path:
    return _default_galaxy.get_db_path()

set_db_path = _default_galaxy.set_db_path
set_change_callback = _default_galaxy.set_change_callback
init_db = _default_galaxy.init_db
add_knowledge = _default_galaxy.add_knowledge
batch_add_knowledge = _default_galaxy.batch_add_knowledge
get_graph_data = _default_galaxy.get_graph_data
delete_node = _default_galaxy.delete_node
delete_node_by_label = _default_galaxy.delete_node_by_label
set_node_color = _default_galaxy.set_node_color
get_node_id_by_label = _default_galaxy.get_node_id_by_label
get_node_neighbors = _default_galaxy.get_node_neighbors
get_edge = _default_galaxy.get_edge
get_all_edges = _default_galaxy.get_all_edges
update_edge_by_id = _default_galaxy.update_edge_by_id
reverse_edge_by_id = _default_galaxy.reverse_edge_by_id
delete_edge = _default_galaxy.delete_edge
delete_edge_by_id = _default_galaxy.delete_edge_by_id

__version__ = "1.3.0"
__author__ = "Gemini & Yumeko Sakurai"

__all__ = [
    "KnowledgeGalaxy",
    "get_default_galaxy",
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