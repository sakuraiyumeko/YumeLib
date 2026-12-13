"""
  YumeLib - Yumeko's Personal Utility Library & Knowledge Galaxy Engine
"""

from . import YumeBase, YumeI18n, YumeIO, YumeKG, YumeMisc
from .YumeI18n import get_lang, set_lang
from .YumeKG import (
    KnowledgeGalaxy,
    add_knowledge,
    batch_add_knowledge,
    delete_edge,
    delete_edge_by_id,
    delete_node,
    delete_node_by_label,
    get_all_edges,
    get_default_galaxy,
    get_edge,
    get_graph_data,
    get_node_id_by_label,
    get_node_neighbors,
    init_db,
    reverse_edge_by_id,
    set_db_path,
    set_node_color,
    update_edge_by_id,
)

__version__ = "1.3.0"
__author__ = "Gemini & Yumeko Sakurai"

def __getattr__(name: str):
    """Lazy-load server components to avoid FastAPI import overhead during pure DB operations."""
    if name == "YumeKGServer":
        from . import YumeKGServer
        return YumeKGServer
    if name == "run_server":
        from .YumeKGServer import run_server
        return run_server
    raise AttributeError(f"module 'YumeLib' has no attribute {name!r}")

__all__ = [
    # Submodules
    "YumeBase",
    "YumeI18n",
    "YumeIO",
    "YumeKG",
    "YumeKGServer",
    "YumeMisc",
    # i18n controls
    "set_lang",
    "get_lang",
    # Multi-instance & default galaxy APIs
    "KnowledgeGalaxy",
    "get_default_galaxy",
    "init_db",
    "set_db_path",
    "add_knowledge",
    "batch_add_knowledge",
    "get_graph_data",
    "get_node_id_by_label",
    "get_node_neighbors",
    "set_node_color",
    "delete_node",
    "delete_node_by_label",
    "get_edge",
    "get_all_edges",
    "update_edge_by_id",
    "reverse_edge_by_id",
    "delete_edge",
    "delete_edge_by_id",
    # Server entrypoint
    "run_server",
]
