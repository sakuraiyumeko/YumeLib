const API_URL = window.location.origin;
const STORAGE_KEY = "YUMEKO_GRAPH_PHYSICS_PRESET_V2";
const DEFAULT_NODE_COLOR = "#f6e05e";

const DEFAULT_PHYSICS = {
    charge: -300,
    center: 0.10,
    distance: 120,
    decay: 0.25
};

// ========== 前端双语字典 (i18n) ==========
const UI_I18N = {
    zh: {
        brandTitle: "Yumeko 的知识星系 ✨",
        dbLabel: "当前星系：",
        importBtn: "📂 导入 .db",
        inputTitle: "星轨输入 ✦",
        inputDesc: "起点 -> 终点，动作与权重作为连线属性。",
        lblSrc: "起点 (Label)",
        lblSrcType: "起点类型 (可自由输入)",
        lblTgt: "终点 (可留空仅建孤立星辰)",
        lblTgtType: "终点类型 (可自由输入)",
        lblAction: "动作 / 关系标签 (Action)",
        lblWeight: "权重 (0 ~ 1)",
        btnSubmit: "刻入星系数据库 ✨",
        physicsTitle: "重力罗盘 ⚙️",
        lblCharge: "节点排斥力",
        lblCenter: "中心引力",
        lblDistance: "弹簧尺度",
        lblDecay: "阻尼感",
        btnResetPhysics: "↺ 恢复经典物理参数",
        layerTitle: "图层滤镜 🎛️",
        layerDesc: "勾选显示哪些自定义类型的星辰。",
        btnFilterAll: "✓ 全选",
        btnFilterNone: "✗ 全不选",
        attrTitle: "节点详情 🔍",
        menuNodeInfo: "查看详情 🔍",
        menuNodeColor: "改变星辰颜色 🎨",
        menuNodeDelete: "抹除此星辰 ✕",
        menuEdgeEdit: "编辑连线属性 ⚖️",
        menuEdgeReverse: "反转连线方向 🔁",
        menuEdgeDelete: "断开此连线 ✂️",
        edgeEditTitle: "编辑连线 ⚖️",
        lblEdgeAct: "动作 / 关系标签 (Action)",
        lblEdgeW: "连线权重",
        btnCancel: "取消",
        btnSave: "保存",
        dbImporting: "正在载入星系数据库...",
        dbImportErr: "导入星系失败",
        emptyTypes: "暂无星辰类型",
        linkLabelDefault: "关联",
        errSrcEmpty: "起点不能为空！",
        errSelfLoop: "⚠️ 不能指向自己！",
        errWriteFail: "写入失败",
        errCommFail: "通信失败……",
        errConnServer: "无法连通后端服务器哦！",
        msgLinkUpdated: "连线已更新 ⚖️",
        errUpdateFail: "更新失败",
        msgLinkReversed: "连线方向已反转 🔁",
        errReverseFail: "反转失败",
        msgLinkDeleted: "连线已断开 ✂️",
        errDeleteFail: "断开失败",
        msgStarDeleted: "星辰已抹除",
        errEraseFail: "抹除失败",
        msgColorChanged: "颜色已改变 🎨",
        msgPhysicsReset: "已恢复经典物理法则 ✨"
    },
    en: {
        brandTitle: "Yumeko's Galaxy ✨",
        dbLabel: "Active DB: ",
        importBtn: "📂 Import .db",
        inputTitle: "Star Input ✦",
        inputDesc: "Source -> Target, with action & weight on links.",
        lblSrc: "Source (Label)",
        lblSrcType: "Source Type (Custom)",
        lblTgt: "Target (Optional for isolated star)",
        lblTgtType: "Target Type (Custom)",
        lblAction: "Action / Relation Label",
        lblWeight: "Weight (0 ~ 1)",
        btnSubmit: "Inscribe to Galaxy ✨",
        physicsTitle: "Gravity Compass ⚙️",
        lblCharge: "Repulsion Force",
        lblCenter: "Center Gravity",
        lblDistance: "Link Distance",
        lblDecay: "Velocity Decay",
        btnResetPhysics: "↺ Reset Default Physics",
        layerTitle: "Layer Filters 🎛️",
        layerDesc: "Toggle visibility by custom star type.",
        btnFilterAll: "✓ Select All",
        btnFilterNone: "✗ Clear All",
        attrTitle: "Star Details 🔍",
        menuNodeInfo: "Inspect Details 🔍",
        menuNodeColor: "Change Color 🎨",
        menuNodeDelete: "Erase Star ✕",
        menuEdgeEdit: "Edit Link ⚖️",
        menuEdgeReverse: "Reverse Direction 🔁",
        menuEdgeDelete: "Sever Link ✂️",
        edgeEditTitle: "Edit Link ⚖️",
        lblEdgeAct: "Action / Relation Label",
        lblEdgeW: "Link Weight",
        btnCancel: "Cancel",
        btnSave: "Save",
        dbImporting: "Loading galaxy database...",
        dbImportErr: "Failed to import database",
        emptyTypes: "No star types yet",
        linkLabelDefault: "link",
        errSrcEmpty: "Source node cannot be empty!",
        errSelfLoop: "⚠️ Cannot link a star to itself!",
        errWriteFail: "Failed to inscribe",
        errCommFail: "Communication lost...",
        errConnServer: "Cannot connect to backend server!",
        msgLinkUpdated: "Link updated ⚖️",
        errUpdateFail: "Update failed",
        msgLinkReversed: "Link direction reversed 🔁",
        errReverseFail: "Reverse failed",
        msgLinkDeleted: "Link severed ✂️",
        errDeleteFail: "Sever failed",
        msgStarDeleted: "Star erased",
        errEraseFail: "Erase failed",
        msgColorChanged: "Color updated 🎨",
        msgPhysicsReset: "Default physics restored ✨"
    }
};

let currentUILang = localStorage.getItem("YUMEKG_UI_LANG") || (navigator.language.toLowerCase().startsWith("zh") ? "zh" : "en");

function tr(key) {
    return (UI_I18N[currentUILang] || UI_I18N.en)[key] || key;
}

// ========== 自定义节点类型：自动调色盘与几何形状池 ==========
const SHAPE_POOL = ["circle", "square", "star", "triangle", "hexagon", "diamond", "ring", "cross"];
const COLOR_POOL = ["#f6e05e", "#f87171", "#4ade80", "#60a5fa", "#fbbf24", "#c084fc", "#38bdf8", "#fb923c", "#f472b6", "#2dd4bf"];

const customTypeRegistry = {};

function hashString(str) {
    let h = 0;
    for (let i = 0; i < str.length; i++) {
        h = (h * 31 + str.charCodeAt(i)) >>> 0;
    }
    return h;
}

function getNodeTypeMeta(rawType) {
    const type = (rawType || "CONCEPT").trim() || "CONCEPT";
    if (!customTypeRegistry[type]) {
        const idx = hashString(type);
        customTypeRegistry[type] = {
            color: COLOR_POOL[idx % COLOR_POOL.length],
            shape: SHAPE_POOL[idx % SHAPE_POOL.length],
            label: type
        };
    }
    return customTypeRegistry[type];
}

// ========== 全局状态 ==========
let Graph = null;
let hoverNode = null;
let selectedNodeForMenu = null;
let selectedEdgeForMenu = null;
let rawGraphData = { nodes: [], links: [] };

const nodeTypeVisible = {};

// ========== 连线视觉计算 ==========
function edgeColor(link) {
    const w = link.weight || 0;
    return `rgba(148, 163, 184, ${Math.max(0.2, w)})`;
}

function edgeWidth(link) {
    return Math.max(0.6, (link.weight || 0) * 3);
}

function showStatus(text, isErr = false) {
    const el = document.getElementById('status-msg');
    el.style.color = isErr ? '#f87171' : '#4ade80';
    el.innerText = text;
    setTimeout(() => { el.innerText = ''; }, 3000);
}

function calculateLinkDistance(link, baseDistance) {
    const w = Math.max(0, Math.min(1, link.weight || 0));
    const factor = 1.0 - w * 0.75;
    return baseDistance * factor;
}

// ========== 权重滑块联动 ==========
function onWeightSlideChange(val) {
    const num = Math.min(1, Math.max(0, parseFloat(val) || 0));
    document.getElementById('weight-input').value = num.toFixed(2);
    document.getElementById('weight-display').innerText = num.toFixed(2);
}

function onWeightNumberChange(val) {
    let num = parseFloat(val);
    if (isNaN(num)) num = 0;
    if (num > 1) num = 1;
    if (num < 0) num = 0;
    document.getElementById('weight-slider').value = num;
    document.getElementById('weight-display').innerText = num.toFixed(2);
}

// ========== 物理参数持久化 ==========
function loadSavedPhysics() {
    try {
        const saved = localStorage.getItem(STORAGE_KEY);
        if (saved) {
            const cfg = JSON.parse(saved);
            return {
                charge: cfg.charge ?? DEFAULT_PHYSICS.charge,
                center: cfg.center ?? DEFAULT_PHYSICS.center,
                distance: cfg.distance ?? DEFAULT_PHYSICS.distance,
                decay: cfg.decay ?? DEFAULT_PHYSICS.decay
            };
        }
    } catch (e) {}
    return { ...DEFAULT_PHYSICS };
}

function syncUIWithConfig(cfg) {
    document.getElementById('slider-charge').value = cfg.charge;
    document.getElementById('slider-center').value = cfg.center;
    document.getElementById('slider-distance').value = cfg.distance;
    document.getElementById('slider-decay').value = cfg.decay;

    document.getElementById('val-charge').innerText = cfg.charge;
    document.getElementById('val-center').innerText = Number(cfg.center).toFixed(2);
    document.getElementById('val-distance').innerText = cfg.distance;
    document.getElementById('val-decay').innerText = Number(cfg.decay).toFixed(2);
}

function savePhysicsToStorage(cfg) {
    try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(cfg));
    } catch (e) {}
}

// ========== 形状绘制 ==========
const NODE_RADIUS = 5;
const NODE_RADIUS_HOVER = 7;

function drawNodeShape(ctx, x, y, r, shape) {
    ctx.beginPath();
    if (shape === 'circle' || shape === 'ring') {
        ctx.arc(x, y, r, 0, 2 * Math.PI);
    } else if (shape === 'square') {
        ctx.rect(x - r, y - r, r * 2, r * 2);
    } else if (shape === 'triangle') {
        ctx.moveTo(x, y - r * 1.1);
        ctx.lineTo(x + r * 1.1, y + r * 0.8);
        ctx.lineTo(x - r * 1.1, y + r * 0.8);
        ctx.closePath();
    } else if (shape === 'diamond') {
        ctx.moveTo(x, y - r * 1.2);
        ctx.lineTo(x + r * 1.2, y);
        ctx.lineTo(x, y + r * 1.2);
        ctx.lineTo(x - r * 1.2, y);
        ctx.closePath();
    } else if (shape === 'hexagon') {
        for (let i = 0; i < 6; i++) {
            const a = Math.PI / 3 * i - Math.PI / 2;
            const px = x + Math.cos(a) * r * 1.15;
            const py = y + Math.sin(a) * r * 1.15;
            if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.closePath();
    } else if (shape === 'star') {
        const points = 5;
        for (let i = 0; i < points * 2; i++) {
            const rr = i % 2 === 0 ? r * 1.3 : r * 0.6;
            const a = Math.PI / points * i - Math.PI / 2;
            const px = x + Math.cos(a) * rr;
            const py = y + Math.sin(a) * rr;
            if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.closePath();
    } else if (shape === 'cross') {
        const t = r * 0.4;
        ctx.moveTo(x - r, y - t);
        ctx.lineTo(x - t, y - t);
        ctx.lineTo(x - t, y - r);
        ctx.lineTo(x + t, y - r);
        ctx.lineTo(x + t, y - t);
        ctx.lineTo(x + r, y - t);
        ctx.lineTo(x + r, y + t);
        ctx.lineTo(x + t, y + t);
        ctx.lineTo(x + t, y + r);
        ctx.lineTo(x - t, y + r);
        ctx.lineTo(x - t, y + t);
        ctx.lineTo(x - r, y + t);
        ctx.closePath();
    }
}

// ========== 箭头绘制 ==========
function drawArrowAtTarget(link, ctx, targetNode, targetRadius) {
    const src = typeof link.source === 'object' ? link.source : null;
    if (!src || targetNode.x == null || src.x == null) return;

    const dx = targetNode.x - src.x;
    const dy = targetNode.y - src.y;
    const dist = Math.hypot(dx, dy);
    if (dist < 1e-3) return;

    const curvature = link.curvature || 0;
    const cx = (src.x + targetNode.x) / 2 - dy * curvature;
    const cy = (src.y + targetNode.y) / 2 + dx * curvature;

    const t = 0.99;
    const tx = 2 * (1 - t) * (cx - src.x) + 2 * t * (targetNode.x - cx);
    const ty = 2 * (1 - t) * (cy - src.y) + 2 * t * (targetNode.y - cy);
    const tDist = Math.hypot(tx, ty);
    if (tDist < 1e-6) return;

    const ux = tx / tDist;
    const uy = ty / tDist;

    const w = edgeWidth(link);
    const len = Math.max(5.0, w * 2);
    const halfW = Math.max(2.5, w);

    const tipX = targetNode.x - ux * (targetRadius - 1);
    const tipY = targetNode.y - uy * (targetRadius - 1);
    const baseX = tipX - ux * len;
    const baseY = tipY - uy * len;

    const nx = -uy;
    const ny = ux;

    ctx.beginPath();
    ctx.moveTo(tipX, tipY);
    ctx.lineTo(baseX + nx * halfW, baseY + ny * halfW);
    ctx.lineTo(baseX - nx * halfW, baseY - ny * halfW);
    ctx.closePath();
    ctx.fillStyle = edgeColor(link);
    ctx.fill();
}

// ========== 曲率分配 ==========
function assignCurvatures(data) {
    const groups = {};
    data.links.forEach(l => {
        const srcId = typeof l.source === 'object' ? l.source.id : l.source;
        const tgtId = typeof l.target === 'object' ? l.target.id : l.target;
        const key = `${srcId}->${tgtId}`;
        if (!groups[key]) groups[key] = [];
        groups[key].push(l);
    });

    Object.values(groups).forEach(group => {
        if (group.length === 1) {
            group[0].curvature = 0;
        } else {
            group.forEach((l, i) => {
                const step = 0.35;
                const offset = Math.ceil(i / 2) * step * (i % 2 === 0 ? 1 : -1);
                l.curvature = offset;
            });
        }
    });
}

// ========== 动态图层过滤 ==========
function getNormalizedNodeType(node) {
    return (node.type || "CONCEPT").trim() || "CONCEPT";
}

function nodePassesFilter(node) {
    const t = getNormalizedNodeType(node);
    return nodeTypeVisible[t] !== false;
}

function getFilteredGraphData() {
    const nodes = rawGraphData.nodes.filter(nodePassesFilter);
    const visibleIds = new Set(nodes.map(n => String(n.id)));
    const links = rawGraphData.links.filter(l => {
        const srcId = typeof l.source === 'object' ? String(l.source.id) : String(l.source);
        const tgtId = typeof l.target === 'object' ? String(l.target.id) : String(l.target);
        return visibleIds.has(srcId) && visibleIds.has(tgtId);
    });
    return { nodes, links };
}

function applyFilters() {
    const filtered = getFilteredGraphData();
    assignCurvatures(filtered);
    Graph.graphData(filtered);
}

// ========== 动态构建滤镜 UI 与输入框联想 ==========
function buildFilterUI() {
    const counts = {};
    rawGraphData.nodes.forEach(n => {
        const t = getNormalizedNodeType(n);
        getNodeTypeMeta(t);
        if (!(t in nodeTypeVisible)) nodeTypeVisible[t] = true;
        counts[t] = (counts[t] || 0) + 1;
    });

    const nf = document.getElementById('node-filters');
    const datalist = document.getElementById('node-type-datalist');
    nf.innerHTML = '';
    datalist.innerHTML = '';

    const allTypes = Object.keys(counts);
    if (allTypes.length === 0) {
        nf.innerHTML = `<div style="font-size:0.72rem;color:#64748b;padding:4px;">${tr("emptyTypes")}</div>`;
        return;
    }

    allTypes.forEach(type => {
        const meta = getNodeTypeMeta(type);
        const count = counts[type] || 0;

        const opt = document.createElement('option');
        opt.value = type;
        datalist.appendChild(opt);

        const row = document.createElement('label');
        row.className = 'filter-row';
        row.innerHTML = `
            <input type="checkbox" ${nodeTypeVisible[type] ? 'checked' : ''}>
            <span class="dot" style="background:${meta.color}"></span>
            <span>${meta.label}</span>
            <span class="count">${count}</span>
        `;
        row.querySelector('input').onchange = (e) => {
            nodeTypeVisible[type] = e.target.checked;
            applyFilters();
        };
        nf.appendChild(row);
    });
}

function toggleAllFilters(show) {
    Object.keys(nodeTypeVisible).forEach(k => nodeTypeVisible[k] = show);
    document.querySelectorAll('#node-filters input').forEach(el => el.checked = show);
    applyFilters();
}

// ========== 图初始化 ==========
function initGraph() {
    const container = document.getElementById('graph-container');
    Graph = ForceGraph()(container)
        .backgroundColor('#080c14')
        .linkColor(edgeColor)
        .linkWidth(edgeWidth)
        .linkCurvature(link => link.curvature || 0)
        .linkLabel(link => `${link.action || tr("linkLabelDefault")} (${(link.weight || 0).toFixed(2)})`)
        .linkCanvasObjectMode(() => 'after')
        .linkCanvasObject((link, ctx) => {
            const tgt = typeof link.target === 'object' ? link.target : null;
            if (!tgt) return;
            const targetRadius = (tgt === hoverNode) ? NODE_RADIUS_HOVER : NODE_RADIUS;
            drawArrowAtTarget(link, ctx, tgt, targetRadius);
        })
        .nodeCanvasObject((node, ctx, globalScale) => {
            const meta = getNodeTypeMeta(getNormalizedNodeType(node));
            const isHovered = (node === hoverNode);
            const radius = isHovered ? NODE_RADIUS_HOVER : NODE_RADIUS;
            const baseColor = node.color || meta.color;

            if (isHovered) {
                ctx.shadowColor = baseColor;
                ctx.shadowBlur = 20;
            }

            drawNodeShape(ctx, node.x, node.y, radius, meta.shape);
            ctx.fillStyle = isHovered ? '#ffffff' : baseColor;
            ctx.fill();
            ctx.shadowBlur = 0;

            if (meta.shape === 'ring') {
                ctx.beginPath();
                ctx.arc(node.x, node.y, radius * 0.45, 0, 2 * Math.PI);
                ctx.fillStyle = '#080c14';
                ctx.fill();
            }

            ctx.strokeStyle = 'rgba(255,255,255,0.15)';
            ctx.lineWidth = 0.5 / globalScale;
            ctx.stroke();

            const fontSize = 11 / globalScale;
            if (globalScale > 0.6 || isHovered) {
                ctx.font = `${fontSize}px sans-serif`;
                ctx.textAlign = 'center';
                ctx.textBaseline = 'middle';
                ctx.fillStyle = isHovered ? '#ffffff' : 'rgba(226, 232, 240, 0.8)';
                const label = node.label.length > 22
                    ? node.label.slice(0, 20) + '…'
                    : node.label;
                ctx.fillText(label, node.x, node.y + radius + fontSize * 1.1);
            }
        })
        .onNodeHover(node => {
            container.style.cursor = node ? 'pointer' : null;
            hoverNode = node;
        })
        .onNodeRightClick((node, event) => {
            event.preventDefault();
            selectedNodeForMenu = node;
            selectedEdgeForMenu = null;
            showContextMenu(event, 'node');
        })
        .onLinkRightClick((link, event) => {
            event.preventDefault();
            selectedEdgeForMenu = link;
            selectedNodeForMenu = null;
            showContextMenu(event, 'edge');
        })
        .d3AlphaDecay(0.015);

    Graph.d3Force('center', null);
    Graph.d3Force('x', d3.forceX(0));
    Graph.d3Force('y', d3.forceY(0));

    const initialPhysics = loadSavedPhysics();
    syncUIWithConfig(initialPhysics);
    applyPhysicsSettings(
        initialPhysics.charge, initialPhysics.center,
        initialPhysics.distance, initialPhysics.decay
    );

    window.addEventListener('click', (e) => {
        if (!e.target.closest('#context-menu') && !e.target.closest('#edge-editor')) {
            document.getElementById('context-menu').style.display = 'none';
            document.getElementById('edge-editor').style.display = 'none';
        }
    });
}

// ========== 上下文菜单 ==========
function showContextMenu(event, type) {
    const menu = document.getElementById('context-menu');
    document.querySelectorAll('#context-menu .menu-item').forEach(el => el.style.display = 'none');

    if (type === 'node') {
        document.getElementById('menu-node-delete').style.display = 'flex';
        document.getElementById('menu-node-color').style.display = 'flex';
        document.getElementById('menu-node-info').style.display = 'flex';
    } else {
        document.getElementById('menu-edge-edit').style.display = 'flex';
        document.getElementById('menu-edge-reverse').style.display = 'flex';
        document.getElementById('menu-edge-delete').style.display = 'flex';
    }
    menu.style.display = 'block';
    menu.style.left = `${event.clientX}px`;
    menu.style.top = `${event.clientY}px`;
}

// ========== 节点详情 ==========
function showNodeAttrs() {
    if (!selectedNodeForMenu) return;
    document.getElementById('context-menu').style.display = 'none';

    const node = selectedNodeForMenu;
    const normType = getNormalizedNodeType(node);
    const meta = getNodeTypeMeta(normType);

    document.getElementById('attr-meta').innerHTML = `
        <span class="badge" style="background:${meta.color}20; color:${meta.color}; border-color:${meta.color}50;">
            ${meta.label}
        </span>
        <span class="badge">${node.label}</span>
    `;

    const content = {
        type: normType,
        label: node.label,
        color: node.color || meta.color,
        attrs: node.attrs || {},
        _id: node.id
    };
    document.getElementById('attr-content').textContent = JSON.stringify(content, null, 2);
    document.getElementById('attr-panel').style.display = 'flex';
}

function closeAttrPanel() {
    document.getElementById('attr-panel').style.display = 'none';
}

// ========== 边编辑器 ==========
function openEdgeEditor() {
    if (!selectedEdgeForMenu) return;
    document.getElementById('context-menu').style.display = 'none';

    const editor = document.getElementById('edge-editor');
    const range = document.getElementById('edge-weight-range');
    const label = document.getElementById('edge-weight-val');
    const actionInput = document.getElementById('edge-action-input');

    const w = Number(selectedEdgeForMenu.weight || 0);
    range.value = w;
    label.innerText = w.toFixed(2);
    actionInput.value = selectedEdgeForMenu.action || "NONE";

    const menu = document.getElementById('context-menu');
    editor.style.left = menu.style.left;
    editor.style.top = menu.style.top;
    editor.style.display = 'flex';
}

function onEdgeWeightSlider(val) {
    document.getElementById('edge-weight-val').innerText = Number(val).toFixed(2);
}

function closeEdgeEditor() {
    document.getElementById('edge-editor').style.display = 'none';
    selectedEdgeForMenu = null;
}

async function saveEdge() {
    if (!selectedEdgeForMenu) return;
    const newWeight = parseFloat(document.getElementById('edge-weight-range').value);
    const newAction = document.getElementById('edge-action-input').value.trim() || "NONE";
    const edgeId = selectedEdgeForMenu.id;

    try {
        const res = await fetch(`${API_URL}/api/edge/${edgeId}`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ weight: newWeight, action: newAction })
        });
        const data = await res.json();
        if (!res.ok) {
            showStatus(data.detail || tr("errUpdateFail"), true);
            return;
        }
        showStatus(tr("msgLinkUpdated"));
        await reloadGraphData(false);
    } catch (e) {
        showStatus(tr("errCommFail"), true);
    } finally {
        closeEdgeEditor();
    }
}

async function reverseSelectedEdge() {
    if (!selectedEdgeForMenu) return;
    const edgeId = selectedEdgeForMenu.id;
    document.getElementById('context-menu').style.display = 'none';

    try {
        const res = await fetch(`${API_URL}/api/edge/${edgeId}/reverse`, { method: 'PATCH' });
        const data = await res.json();
        if (!res.ok) {
            showStatus(data.detail || tr("errReverseFail"), true);
            return;
        }
        showStatus(tr("msgLinkReversed"));
        await reloadGraphData(false);
    } catch (e) {
        showStatus(tr("errCommFail"), true);
    } finally {
        selectedEdgeForMenu = null;
    }
}

async function confirmDeleteEdge() {
    if (!selectedEdgeForMenu) return;
    const edgeId = selectedEdgeForMenu.id;
    document.getElementById('context-menu').style.display = 'none';

    try {
        const res = await fetch(`${API_URL}/api/edge/${edgeId}`, { method: 'DELETE' });
        const data = await res.json();
        if (!res.ok) {
            showStatus(data.detail || tr("errDeleteFail"), true);
            return;
        }
        showStatus(tr("msgLinkDeleted"));
        rawGraphData.links = rawGraphData.links.filter(l => String(l.id) !== String(edgeId));
        applyFilters();
    } catch (e) {
        showStatus(tr("errCommFail"), true);
    } finally {
        selectedEdgeForMenu = null;
    }
}

async function confirmDeleteNode() {
    if (!selectedNodeForMenu) return;
    const targetId = String(selectedNodeForMenu.id);
    document.getElementById('context-menu').style.display = 'none';

    try {
        const res = await fetch(`${API_URL}/api/node/${targetId}`, { method: 'DELETE' });
        if (!res.ok) {
            showStatus(tr("errEraseFail"), true);
            return;
        }
        showStatus(tr("msgStarDeleted"));
        rawGraphData.nodes = rawGraphData.nodes.filter(n => String(n.id) !== targetId);
        rawGraphData.links = rawGraphData.links.filter(l => {
            const srcId = typeof l.source === 'object' ? String(l.source.id) : String(l.source);
            const tgtId = typeof l.target === 'object' ? String(l.target.id) : String(l.target);
            return srcId !== targetId && tgtId !== targetId;
        });
        buildFilterUI();
        applyFilters();
    } catch (err) {
        showStatus(tr("errCommFail"), true);
    } finally {
        selectedNodeForMenu = null;
    }
}

function openColorPicker() {
    if (!selectedNodeForMenu) return;
    const picker = document.getElementById('node-color-picker');
    picker.value = selectedNodeForMenu.color || DEFAULT_NODE_COLOR;
    document.getElementById('context-menu').style.display = 'none';

    picker.onchange = async () => {
        const targetId = String(selectedNodeForMenu.id);
        try {
            await fetch(`${API_URL}/api/node/${targetId}/color`, {
                method: 'PATCH',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ color: picker.value })
            });
            showStatus(tr("msgColorChanged"));
            selectedNodeForMenu.color = picker.value;
        } catch (e) {}
    };
    picker.click();
}

// ========== 物理 ==========
function updatePhysics() {
    const charge = parseFloat(document.getElementById('slider-charge').value);
    const centerStrength = parseFloat(document.getElementById('slider-center').value);
    const linkDist = parseFloat(document.getElementById('slider-distance').value);
    const decay = parseFloat(document.getElementById('slider-decay').value);

    document.getElementById('val-charge').innerText = charge;
    document.getElementById('val-center').innerText = centerStrength.toFixed(2);
    document.getElementById('val-distance').innerText = linkDist;
    document.getElementById('val-decay').innerText = decay.toFixed(2);

    savePhysicsToStorage({ charge, center: centerStrength, distance: linkDist, decay });
    applyPhysicsSettings(charge, centerStrength, linkDist, decay);
    Graph.d3ReheatSimulation();
}

function resetDefaultPhysics() {
    syncUIWithConfig(DEFAULT_PHYSICS);
    savePhysicsToStorage(DEFAULT_PHYSICS);
    applyPhysicsSettings(
        DEFAULT_PHYSICS.charge, DEFAULT_PHYSICS.center,
        DEFAULT_PHYSICS.distance, DEFAULT_PHYSICS.decay
    );
    Graph.d3ReheatSimulation();
    showStatus(tr("msgPhysicsReset"));
}

function applyPhysicsSettings(charge = -300, centerStrength = 0.10, linkDist = 120, decay = 0.25) {
    Graph.d3Force('charge').strength(charge);
    Graph.d3Force('x').strength(centerStrength);
    Graph.d3Force('y').strength(centerStrength);
    Graph.d3Force('link').distance(link => calculateLinkDistance(link, linkDist));
    Graph.d3VelocityDecay(decay);
}

// ========== 数据加载 ==========
async function reloadGraphData(isFullReset = false) {
    try {
        const res = await fetch(`${API_URL}/api/graph`);
        const freshData = await res.json();

        if (!isFullReset) {
            const nodeCoordMap = new Map();
            rawGraphData.nodes.forEach(n => {
                if (n.x != null) nodeCoordMap.set(String(n.id), { x: n.x, y: n.y, vx: n.vx, vy: n.vy });
            });
            freshData.nodes.forEach(n => {
                const old = nodeCoordMap.get(String(n.id));
                if (old) Object.assign(n, old);
            });
        }

        rawGraphData = freshData;
        buildFilterUI();
        const filtered = getFilteredGraphData();
        assignCurvatures(filtered);
        Graph.graphData(filtered);
    } catch (err) {
        showStatus(tr("errConnServer"), true);
    }
}

// ========== 提交新数据 ==========
async function submitData() {
    const src = document.getElementById('src-node').value.trim();
    const tgt = document.getElementById('tgt-node').value.trim();
    const action = document.getElementById('action-input').value.trim() || "NONE";
    const srcType = document.getElementById('src-type').value.trim() || "CONCEPT";
    const tgtType = document.getElementById('tgt-type').value.trim() || "CONCEPT";
    const weightVal = parseFloat(document.getElementById('weight-input').value);
    const weight = isNaN(weightVal) ? 0.0 : Math.min(1, Math.max(0, weightVal));

    if (!src) {
        showStatus(tr("errSrcEmpty"), true);
        return;
    }
    if (tgt && src === tgt) {
        showStatus(tr("errSelfLoop"), true);
        return;
    }

    const srcMeta = getNodeTypeMeta(srcType);
    const tgtMeta = getNodeTypeMeta(tgtType);

    try {
        const res = await fetch(`${API_URL}/api/input`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                source: src,
                target: tgt || null,
                action: action,
                weight: weight,
                source_type: srcType,
                target_type: tgt ? tgtType : null,
                color: srcMeta.color,
                target_color: tgt ? tgtMeta.color : null
            })
        });
        const data = await res.json();
        if (!res.ok) {
            showStatus(data.detail || tr("errWriteFail"), true);
            return;
        }
        showStatus(data.message);
        document.getElementById('src-node').value = '';
        document.getElementById('tgt-node').value = '';
        document.getElementById('action-input').value = '';
        document.getElementById('weight-input').value = '0.50';
        document.getElementById('weight-slider').value = 0.5;
        document.getElementById('weight-display').innerText = '0.50';
        await reloadGraphData(false);
    } catch (e) {
        showStatus(tr("errCommFail"), true);
    }
}

// ========== 双语应用与切换 ==========
function applyUILang() {
    const map = {
        "ui-brand-title": tr("brandTitle"),
        "ui-db-label": tr("dbLabel"),
        "btn-import-db": tr("importBtn"),
        "ui-input-title": tr("inputTitle"),
        "ui-input-desc": tr("inputDesc"),
        "ui-lbl-src": tr("lblSrc"),
        "ui-lbl-src-type": tr("lblSrcType"),
        "ui-lbl-tgt": tr("lblTgt"),
        "ui-lbl-tgt-type": tr("lblTgtType"),
        "ui-lbl-action": tr("lblAction"),
        "ui-lbl-weight": tr("lblWeight"),
        "btn-submit-star": tr("btnSubmit"),
        "ui-physics-title": tr("physicsTitle"),
        "ui-lbl-charge": tr("lblCharge"),
        "ui-lbl-center": tr("lblCenter"),
        "ui-lbl-distance": tr("lblDistance"),
        "ui-lbl-decay": tr("lblDecay"),
        "btn-reset-physics": tr("btnResetPhysics"),
        "ui-layer-title": tr("layerTitle"),
        "ui-layer-desc": tr("layerDesc"),
        "btn-filter-all": tr("btnFilterAll"),
        "btn-filter-none": tr("btnFilterNone"),
        "ui-attr-title": tr("attrTitle"),
        "menu-node-info": tr("menuNodeInfo"),
        "menu-node-color": tr("menuNodeColor"),
        "menu-node-delete": tr("menuNodeDelete"),
        "menu-edge-edit": tr("menuEdgeEdit"),
        "menu-edge-reverse": tr("menuEdgeReverse"),
        "menu-edge-delete": tr("menuEdgeDelete"),
        "ui-edge-edit-title": tr("edgeEditTitle"),
        "ui-lbl-edge-act": tr("lblEdgeAct"),
        "ui-lbl-edge-w": tr("lblEdgeW"),
        "btn-edge-cancel": tr("btnCancel"),
        "btn-edge-save": tr("btnSave")
    };

    Object.entries(map).forEach(([id, text]) => {
        const el = document.getElementById(id);
        if (el) el.innerText = text;
    });

    buildFilterUI();
}

function toggleUILang() {
    currentUILang = currentUILang === "zh" ? "en" : "zh";
    localStorage.setItem("YUMEKG_UI_LANG", currentUILang);
    applyUILang();
}

// ========== 数据库导入与状态同步 ==========
async function refreshDbInfo() {
    try {
        const res = await fetch(`${API_URL}/api/db/info`);
        if (!res.ok) return;
        const info = await res.json();
        const nameEl = document.getElementById("current-db-name");
        if (nameEl) {
            nameEl.innerText = info.name;
            nameEl.title = info.path;
        }
    } catch (e) {}
}

function triggerDbImport() {
    document.getElementById("db-file-input").click();
}

async function handleDbFileUpload(event) {
    const file = event.target.files[0];
    if (!file) return;

    showStatus(tr("dbImporting"));

    const formData = new FormData();
    formData.append("file", file);

    try {
        const res = await fetch(`${API_URL}/api/db/upload`, {
            method: "POST",
            body: formData
        });
        const data = await res.json();
        if (!res.ok) {
            showStatus(data.detail || tr("dbImportErr"), true);
            return;
        }
        showStatus(data.message);
        await refreshDbInfo();
        await reloadGraphData(true);
    } catch (e) {
        showStatus(tr("dbImportErr"), true);
    } finally {
        event.target.value = "";
    }
}

// ========== WebSocket ==========
let reloadDebounceTimer = null;

function connectWebSocket() {
    const wsUrl = API_URL.replace(/^http/, 'ws') + '/ws';
    const ws = new WebSocket(wsUrl);

    ws.onmessage = (event) => {
        if (event.data === 'reload') {
            if (reloadDebounceTimer) clearTimeout(reloadDebounceTimer);
            reloadDebounceTimer = setTimeout(() => {
                refreshDbInfo();
                reloadGraphData(false);
            }, 80);
        }
    };
    ws.onclose = () => setTimeout(connectWebSocket, 3000);
}

// ========== 启动 ==========
window.onload = () => {
    applyUILang();
    initGraph();
    refreshDbInfo();
    reloadGraphData(true);
    connectWebSocket();
};
