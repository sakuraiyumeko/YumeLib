import locale
import os

_MESSAGES = {
    "en": {
        "node_empty": "Node label cannot be empty!",
        "source_empty": "Source node cannot be empty!",
        "node_not_found": "Node not found: {label}",
        "reverse_exists": "Reverse link already exists and cannot be reversed directly!",
        "star_aligned": "Star aligned: {source} ✨",
        "stars_aligned_batch": "Aligned {count} stars into the galaxy ✨",
        "star_404": "Star node not found",
        "star_erased": "Star erased",
        "star_color_updated": "Star color updated 🎨",
        "link_404": "Link not found",
        "link_updated": "Link attributes updated ⚖️",
        "link_reversed": "Link direction reversed 🔁",
        "link_severed": "Link severed ✂️",
    },
    "zh": {
        "node_empty": "节点标签不能为空！",
        "source_empty": "Source 节点不能为空！",
        "node_not_found": "节点不存在：{label}",
        "reverse_exists": "反向连线已存在，无法直接反转！",
        "star_aligned": "星辰已归位：{source} ✨",
        "stars_aligned_batch": "成功归位 {count} 颗星辰 ✨",
        "star_404": "星辰不存在",
        "star_erased": "星辰已抹除",
        "star_color_updated": "星辰颜色已改变 🎨",
        "link_404": "连线不存在",
        "link_updated": "连线属性已更新 ⚖️",
        "link_reversed": "连线方向已反转 🔁",
        "link_severed": "连线已断开 ✂️",
    },
}

def _detect_default_lang() -> str:
    # 支持通过环境变量 YUMELIB_LANG 强制覆盖
    env_lang = os.getenv("YUMELIB_LANG", "").lower()
    if env_lang.startswith("zh"):
        return "zh"
    if env_lang.startswith("en"):
        return "en"
    try:
        sys_lang, _ = locale.getdefaultlocale()
        if sys_lang and sys_lang.lower().startswith("zh"):
            return "zh"
    except Exception:
        pass
    return "en"

_current_lang: str = _detect_default_lang()

def set_lang(lang: str) -> str:
    """手动切换语言（支持 'zh' 或 'en'）。"""
    global _current_lang
    lang_clean = lang.strip().lower()
    if lang_clean.startswith("zh"):
        _current_lang = "zh"
    elif lang_clean.startswith("en"):
        _current_lang = "en"
    else:
        raise ValueError(f"Unsupported language: {lang}. Choose 'en' or 'zh'.")
    return _current_lang

def get_lang() -> str:
    return _current_lang

def t(key: str, **kwargs) -> str:
    """翻译取值函数，支持动态变量插值。"""
    lang_dict = _MESSAGES.get(_current_lang, _MESSAGES["en"])
    template = lang_dict.get(key) or _MESSAGES["en"].get(key, key)
    return template.format(**kwargs) if kwargs else template
