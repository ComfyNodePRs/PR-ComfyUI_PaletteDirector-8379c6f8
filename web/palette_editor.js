import { app } from "../../scripts/app.js";

const TARGET_NODE = "PaletteComposer";
const EXT_NAME = "comfyui.palette_director.composer";
const HEX_RE = /^#?[0-9a-fA-F]{6}$/;
const MIN_NODE_WIDTH = 360;
const MIN_WIDGET_WIDTH = 320;
const NODE_HORIZONTAL_PADDING = 40;
const NODE_VERTICAL_CHROME = 132;
const ROLE_IDS = ["bg", "main", "human", "material", "accent"];
const ROLE_LABELS = {
    bg: "BG",
    main: "MAIN",
    human: "HUMAN",
    material: "MAT",
    accent: "ACC",
};
const ROLE_HINTS = {
    bg: "background",
    main: "dominant",
    human: "skin/light",
    material: "surface",
    accent: "highlight",
};
const DEFAULT_ITEMS = [
    { hex: "#111111", weight: 0.34, role: "bg" },
    { hex: "#2B2B2B", weight: 0.24, role: "main" },
    { hex: "#EDEDED", weight: 0.18, role: "human" },
    { hex: "#FF3158", weight: 0.14, role: "material" },
    { hex: "#13D8C8", weight: 0.10, role: "accent" },
];

function ensureStyles() {
    if (document.getElementById("palette-director-composer-style")) return;
    const style = document.createElement("style");
    style.id = "palette-director-composer-style";
    style.textContent = `
.pdir-root{box-sizing:border-box;display:flex;flex-direction:column;width:100%;height:100%;min-width:0;padding:10px;border-radius:8px;background:#12151b;border:1px solid rgba(255,255,255,.08);box-shadow:inset 0 1px 0 rgba(255,255,255,.035);color:#e9eef6;font-family:ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;user-select:none}
.pdir-head{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:8px}
.pdir-title{font-size:11px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:#f8fafc}
.pdir-sub{font-size:9px;color:#8993a3;margin-top:1px}
.pdir-count{height:20px;padding:0 7px;border-radius:999px;background:#242933;border:1px solid rgba(255,255,255,.08);color:#cfd7e3;font-size:9px;font-weight:750;display:flex;align-items:center}
.pdir-strip{height:30px;border-radius:7px;overflow:hidden;display:flex;background:#090b0f;border:1px solid rgba(255,255,255,.13);margin-bottom:8px}
.pdir-strip-seg{height:100%;min-width:3px}
.pdir-roles{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:5px;margin-bottom:8px}
.pdir-role{border-radius:7px;overflow:hidden;background:#1a1f28;border:1px solid rgba(255,255,255,.075)}
.pdir-role-color{height:18px;border-bottom:1px solid rgba(0,0,0,.28)}
.pdir-role-meta{padding:4px 5px 5px}
.pdir-role-name{font-size:8px;font-weight:850;color:#f8fafc;letter-spacing:.04em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pdir-role-hint{font-size:7px;color:#838d9b;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pdir-list{display:flex;flex-direction:column;gap:4px;flex:1 1 auto;min-height:0}
.pdir-row{display:grid;grid-template-columns:22px 31px minmax(78px,1.35fr) minmax(72px,.85fr) 45px 62px 20px;align-items:center;gap:5px;min-height:27px;padding:4px;border-radius:7px;background:#181c24;border:1px solid rgba(255,255,255,.065)}
.pdir-row:focus-within{border-color:rgba(158,207,255,.52);box-shadow:0 0 0 1px rgba(158,207,255,.16)}
.pdir-num{width:19px;height:19px;border-radius:50%;background:#252b36;color:#cdd6e3;display:flex;align-items:center;justify-content:center;font-size:9px;font-weight:800}
.pdir-pick{width:29px;height:21px;padding:0;border:0;border-radius:5px;background:transparent;cursor:pointer}
.pdir-hex{height:21px;min-width:0;padding:0 6px;border:1px solid rgba(255,255,255,.1);border-radius:5px;background:#0d1016;color:#eff4fb;font-size:9px;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;text-transform:uppercase;outline:none}
.pdir-hex.pdir-invalid{border-color:#ff5c7a;box-shadow:0 0 0 1px rgba(255,92,122,.24);color:#ffd3dc}
.pdir-slider{width:100%;min-width:0;accent-color:#dce8f8}
.pdir-pct{height:20px;border-radius:999px;background:#222833;color:#d7dee8;font-size:9px;font-weight:780;display:flex;align-items:center;justify-content:center;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
.pdir-role-select{height:21px;width:62px;border:1px solid rgba(255,255,255,.1);border-radius:5px;background:#0d1016;color:#eff4fb;font-size:9px;outline:none}
.pdir-remove{width:20px;height:20px;border:0;border-radius:5px;background:#262c37;color:#98a4b5;cursor:pointer;font-size:13px;line-height:1}
.pdir-remove:hover{background:#3a2028;color:#ffb4bf}
.pdir-remove:disabled{opacity:.35;cursor:default}
.pdir-actions{display:flex;gap:5px;margin-top:8px}
.pdir-actions button{height:24px;padding:0 8px;border-radius:6px;border:1px solid rgba(255,255,255,.09);background:#232934;color:#d9e1ec;font-size:9px;font-weight:760;cursor:pointer}
.pdir-actions button:hover{background:#303846;color:#fff}
.pdir-foot{margin-top:7px;font-size:8px;color:#768293;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pdir-root.pdir-compact{padding:8px}
.pdir-root.pdir-compact .pdir-roles{grid-template-columns:repeat(3,minmax(0,1fr))}
.pdir-root.pdir-compact .pdir-row{grid-template-columns:20px 28px minmax(84px,1fr) 42px 20px;grid-template-areas:"num pick hex pct remove" "num slider slider role role";min-height:53px}
.pdir-root.pdir-compact .pdir-num{grid-area:num}
.pdir-root.pdir-compact .pdir-pick{grid-area:pick;width:27px}
.pdir-root.pdir-compact .pdir-hex{grid-area:hex}
.pdir-root.pdir-compact .pdir-slider{grid-area:slider}
.pdir-root.pdir-compact .pdir-pct{grid-area:pct}
.pdir-root.pdir-compact .pdir-role-select{grid-area:role;width:100%}
.pdir-root.pdir-compact .pdir-remove{grid-area:remove}
.pdir-root.pdir-compact .pdir-actions{flex-wrap:wrap}
`;
    document.head.appendChild(style);
}

function normalizeHex(value) {
    const text = String(value || "").trim();
    if (!HEX_RE.test(text)) return null;
    return (text.startsWith("#") ? text : `#${text}`).toUpperCase();
}

function cloneDefaults() {
    return DEFAULT_ITEMS.map((item) => ({ ...item }));
}

function normalizeItems(items) {
    const cleaned = [];
    for (const item of items || []) {
        const fallback = DEFAULT_ITEMS[Math.min(cleaned.length, DEFAULT_ITEMS.length - 1)];
        const hex = normalizeHex(item?.hex) || fallback.hex;
        const rawWeight = item?.weight;
        const numericWeight = typeof rawWeight === "number" || typeof rawWeight === "string" ? Number(rawWeight) : NaN;
        const weight = Number.isFinite(numericWeight) ? Math.max(0, numericWeight) : fallback.weight;
        const role = ROLE_IDS.includes(String(item?.role || "").toLowerCase()) ? String(item.role).toLowerCase() : "";
        cleaned.push({ hex, weight, role });
    }
    const source = cleaned.length ? cleaned : cloneDefaults();
    while (source.length < 4) {
        source.push({ ...DEFAULT_ITEMS[Math.min(source.length, DEFAULT_ITEMS.length - 1)] });
    }
    const used = new Set();
    for (const item of source) {
        if (!item.role || used.has(item.role)) {
            item.role = "";
        } else {
            used.add(item.role);
        }
    }
    return source;
}

function parseState(value) {
    try {
        const payload = JSON.parse(String(value || ""));
        return normalizeItems(payload.colors);
    } catch {
        return cloneDefaults();
    }
}

function serializeState(items) {
    const total = items.reduce((sum, item) => sum + Math.max(0, item.weight || 0), 0) || 1;
    const colors = items.map((item) => ({
        hex: item.hex,
        weight: Number((Math.max(0, item.weight || 0) / total).toFixed(4)),
        role: item.role || "",
    }));
    return JSON.stringify({ colors });
}

function findWidget(node, name) {
    return node.widgets?.find((widget) => widget.name === name);
}

function setWidgetValue(node, widget, value, options = {}) {
    if (!widget) return;
    const { dirty = true, callCallback = true } = options;
    const changed = widget.value !== value;
    widget.value = value;
    if (callCallback && typeof widget.callback === "function") widget.callback(value);
    if (dirty && changed) {
        node.graph?.setDirtyCanvas?.(true, true);
        app.graph?.setDirtyCanvas?.(true, true);
    }
}

function hideWidget(widget) {
    if (!widget || widget._paletteDirectorHidden) return;
    widget._paletteDirectorHidden = true;
    widget.hidden = true;
    widget.computeSize = () => [0, -4];
}

function roleColors(items) {
    return ROLE_IDS.map((role, index) => {
        const match = items.find((item) => item.role === role);
        return match?.hex || items[index]?.hex || items[items.length - 1]?.hex || "#000000";
    });
}

function hexToRgb(hex) {
    const h = normalizeHex(hex).slice(1);
    return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
}

function luminance(hex) {
    const [r, g, b] = hexToRgb(hex);
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function clamp(value, min, max) {
    return Math.max(min, Math.min(max, value));
}

function integerPercentages(items) {
    const weights = items.map((item) => Math.max(0, item.weight || 0));
    const total = weights.reduce((sum, weight) => sum + weight, 0);
    if (total <= 0) return weights.map(() => 0);
    const raw = weights.map((weight) => (weight / total) * 100);
    const percents = raw.map((value) => Math.floor(value));
    const remainder = 100 - percents.reduce((sum, value) => sum + value, 0);
    const order = raw
        .map((value, index) => ({ fraction: value - percents[index], index }))
        .sort((a, b) => b.fraction - a.fraction || a.index - b.index);
    for (let i = 0; i < remainder; i++) percents[order[i].index] += 1;
    return percents;
}

function variantHex(hex) {
    const [r, g, b] = hexToRgb(hex);
    const shift = (channel, amount) => clamp(channel + amount, 0, 255);
    return `#${[shift(r, 23), shift(g, -17), shift(b, 31)]
        .map((channel) => channel.toString(16).padStart(2, "0"))
        .join("")
        .toUpperCase()}`;
}

function createComposerWidget(node) {
    ensureStyles();
    const stateWidget = findWidget(node, "palette_state");
    if (!stateWidget || typeof node.addDOMWidget !== "function") return null;
    hideWidget(stateWidget);

    let items = parseState(stateWidget.value);
    let syncing = false;
    const root = document.createElement("div");
    root.className = "pdir-root";
    root.addEventListener("pointerdown", (event) => event.stopPropagation());
    root.addEventListener("dblclick", (event) => event.stopPropagation());
    root.addEventListener("keydown", (event) => event.stopPropagation());

    const originalCallback = stateWidget.callback;
    stateWidget.callback = function (value) {
        originalCallback?.apply(this, arguments);
        if (syncing) return;
        items = parseState(value);
        render({ sync: false, dirty: false });
    };
    let resizeFrame = 0;

    function sync(dirty = true) {
        syncing = true;
        try {
            setWidgetValue(node, stateWidget, serializeState(items), { dirty });
        } finally {
            syncing = false;
        }
    }

    function setRole(index, role) {
        if (role) {
            for (let i = 0; i < items.length; i++) {
                if (i !== index && items[i].role === role) items[i].role = "";
            }
        }
        items[index].role = role;
    }

    function estimatedWidgetHeight() {
        const roleRows = root.classList.contains("pdir-compact") ? Math.ceil(ROLE_IDS.length / 3) : 1;
        const roleHeight = root.classList.contains("pdir-compact") ? roleRows * 51 + (roleRows - 1) * 5 : 51;
        const rowHeight = root.classList.contains("pdir-compact") ? 63 : 37;
        const actionsHeight = 32;
        return 20 + 37 + roleHeight + (items.length * rowHeight) + ((items.length - 1) * 4) + actionsHeight + 17;
    }

    function applyNodeWidth(width) {
        const nodeWidth = Math.max(Number(width) || Number(node.size?.[0]) || MIN_NODE_WIDTH, MIN_NODE_WIDTH);
        const widgetWidth = Math.max(MIN_WIDGET_WIDTH, nodeWidth - NODE_HORIZONTAL_PADDING);
        root.classList.toggle("pdir-compact", widgetWidth < 430);
        return widgetWidth;
    }

    function updateSize() {
        const width = Math.max(Number(node.size?.[0]) || MIN_NODE_WIDTH, MIN_NODE_WIDTH);
        applyNodeWidth(width);
        const computed = node.computeSize?.();
        const minHeight = Math.max(computed?.[1] || 0, estimatedWidgetHeight() + NODE_VERTICAL_CHROME);
        const currentWidth = Number(node.size?.[0]) || 0;
        const currentHeight = Number(node.size?.[1]) || 0;
        const height = Math.max(currentHeight, minHeight);
        if (Math.abs(currentWidth - width) > 1 || Math.abs(currentHeight - height) > 1) {
            node.setSize?.([width, height]);
        }
    }

    function scheduleUpdateSize() {
        if (resizeFrame) return;
        resizeFrame = 1;
        requestAnimationFrame(() => {
            resizeFrame = 0;
            updateSize();
        });
    }

    function setWeightPercent(index, percent) {
        const target = clamp(Number(percent) || 0, 0, 100) / 100;
        const otherIndexes = items.map((_, itemIndex) => itemIndex).filter((itemIndex) => itemIndex !== index);
        const otherTotal = otherIndexes.reduce((sum, itemIndex) => sum + Math.max(0, items[itemIndex].weight || 0), 0);
        const remaining = Math.max(0, 1 - target);
        items[index].weight = target;
        if (!otherIndexes.length) return;
        if (otherTotal <= 0) {
            const even = remaining / otherIndexes.length;
            otherIndexes.forEach((itemIndex) => { items[itemIndex].weight = even; });
            return;
        }
        otherIndexes.forEach((itemIndex) => {
            items[itemIndex].weight = (Math.max(0, items[itemIndex].weight || 0) / otherTotal) * remaining;
        });
    }

    function updateDynamicViews(activeSliderIndex = -1) {
        const total = items.reduce((sum, item) => sum + Math.max(0, item.weight || 0), 0) || 1;
        const percents = integerPercentages(items);
        const roles = roleColors(items);
        root.querySelectorAll(".pdir-strip-seg").forEach((segment, index) => {
            const item = items[index];
            if (!item) return;
            segment.style.background = item.hex;
            segment.style.flex = String(Math.max(0.01, item.weight || 0) / total);
        });
        root.querySelectorAll(".pdir-role-color").forEach((roleColor, index) => {
            roleColor.style.background = roles[index];
        });
        root.querySelectorAll(".pdir-row").forEach((row, index) => {
            if (!items[index]) return;
            const percent = percents[index];
            const slider = row.querySelector(".pdir-slider");
            const pct = row.querySelector(".pdir-pct");
            if (slider && index !== activeSliderIndex) slider.value = String(clamp(percent, 0, 100));
            if (pct) pct.textContent = `${percent}%`;
        });
    }

    function render(options = {}) {
        const { sync: shouldSync = true, dirty = true } = options;
        if (shouldSync) sync(dirty);
        const total = items.reduce((sum, item) => sum + Math.max(0, item.weight || 0), 0) || 1;
        const percents = integerPercentages(items);
        const roles = roleColors(items);
        root.innerHTML = `
            <div class="pdir-head">
                <div>
                    <div class="pdir-title">Palette Composer</div>
                    <div class="pdir-sub">Colors, roles and weights for Palette Director</div>
                </div>
                <div class="pdir-count">${items.length} colors</div>
            </div>
            <div class="pdir-strip"></div>
            <div class="pdir-roles"></div>
            <div class="pdir-list"></div>
            <div class="pdir-actions">
                <button type="button" data-act="add">Add</button>
                <button type="button" data-act="sort">Sort</button>
                <button type="button" data-act="balance">Balance</button>
            </div>
            <div class="pdir-foot">Outputs: palette_hex, role_hex, weights, palette_report</div>
        `;

        const strip = root.querySelector(".pdir-strip");
        items.forEach((item) => {
            const segment = document.createElement("div");
            segment.className = "pdir-strip-seg";
            segment.style.background = item.hex;
            segment.style.flex = String(Math.max(0.01, item.weight || 0) / total);
            strip.appendChild(segment);
        });

        const roleGrid = root.querySelector(".pdir-roles");
        ROLE_IDS.forEach((role, index) => {
            const card = document.createElement("div");
            card.className = "pdir-role";
            card.innerHTML = `
                <div class="pdir-role-color" style="background:${roles[index]}"></div>
                <div class="pdir-role-meta">
                    <div class="pdir-role-name">${ROLE_LABELS[role]}</div>
                    <div class="pdir-role-hint">${ROLE_HINTS[role]}</div>
                </div>
            `;
            roleGrid.appendChild(card);
        });

        const list = root.querySelector(".pdir-list");
        items.forEach((item, index) => {
            const percent = percents[index];
            const row = document.createElement("div");
            row.className = "pdir-row";
            row.innerHTML = `
                <div class="pdir-num">${index + 1}</div>
                <input class="pdir-pick" type="color" value="${item.hex}">
                <input class="pdir-hex" type="text" value="${item.hex}" spellcheck="false">
                <input class="pdir-slider" type="range" min="0" max="100" step="1" value="${clamp(percent, 0, 100)}">
                <div class="pdir-pct">${percent}%</div>
                <select class="pdir-role-select">
                    <option value="">none</option>
                    ${ROLE_IDS.map((role) => `<option value="${role}"${item.role === role ? " selected" : ""}>${ROLE_LABELS[role]}</option>`).join("")}
                </select>
                <button class="pdir-remove" type="button"${items.length <= 4 ? " disabled" : ""}>x</button>
            `;
            list.appendChild(row);

            const colorInput = row.querySelector(".pdir-pick");
            const hexInput = row.querySelector(".pdir-hex");
            const slider = row.querySelector(".pdir-slider");
            const roleSelect = row.querySelector(".pdir-role-select");
            const remove = row.querySelector(".pdir-remove");

            const markHexValidity = () => {
                if (normalizeHex(hexInput.value)) {
                    hexInput.classList.remove("pdir-invalid");
                } else {
                    hexInput.classList.add("pdir-invalid");
                }
            };

            const setHex = (value, revertInvalid = false) => {
                const normalized = normalizeHex(value);
                if (!normalized) {
                    hexInput.classList.add("pdir-invalid");
                    if (revertInvalid) {
                        hexInput.value = item.hex;
                        hexInput.classList.remove("pdir-invalid");
                    }
                    return;
                }
                items[index].hex = normalized;
                render();
            };

            colorInput.addEventListener("input", () => {
                const normalized = normalizeHex(colorInput.value);
                if (!normalized) return;
                items[index].hex = normalized;
                hexInput.value = normalized;
                hexInput.classList.remove("pdir-invalid");
                sync(true);
                updateDynamicViews();
            });
            colorInput.addEventListener("change", () => setHex(colorInput.value));
            hexInput.addEventListener("input", markHexValidity);
            hexInput.addEventListener("change", () => setHex(hexInput.value, true));
            hexInput.addEventListener("blur", () => setHex(hexInput.value, true));
            hexInput.addEventListener("keydown", (event) => {
                if (event.key === "Enter") setHex(hexInput.value, true);
            });
            slider.addEventListener("input", () => {
                const next = Number(slider.value);
                if (!Number.isFinite(next)) return;
                setWeightPercent(index, next);
                sync(true);
                updateDynamicViews(index);
            });
            slider.addEventListener("change", () => render());
            roleSelect.addEventListener("change", () => {
                setRole(index, roleSelect.value);
                render();
            });
            remove.addEventListener("click", () => {
                if (items.length <= 4) return;
                items.splice(index, 1);
                render();
            });
        });

        root.querySelectorAll("[data-act]").forEach((button) => {
            button.addEventListener("click", () => {
                const act = button.dataset.act;
                if (act === "add") {
                    items.push({ hex: variantHex(items[items.length - 1]?.hex || "#808080"), weight: 0.1, role: "" });
                } else if (act === "sort") {
                    items.sort((a, b) => luminance(a.hex) - luminance(b.hex));
                } else if (act === "balance") {
                    const even = 1 / items.length;
                    items.forEach((item) => { item.weight = even; });
                }
                render();
            });
        });

        scheduleUpdateSize();
    }

    const widget = node.addDOMWidget("palette_composer_ui", "PaletteComposer", root, {
        serialize: false,
        hideOnZoom: true,
        getMinHeight: () => estimatedWidgetHeight(),
    });
    node._paletteDirectorComposerApplyWidth = () => scheduleUpdateSize();
    node._paletteDirectorComposerReload = () => {
        items = parseState(stateWidget.value);
        render({ sync: false, dirty: false });
    };
    render({ sync: false, dirty: false });
    return widget;
}

function installComposer(nodeType) {
    const originalCreated = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
        originalCreated?.apply(this, arguments);
        if (this._paletteDirectorComposerInstalled) return;
        this._paletteDirectorComposerInstalled = true;
        createComposerWidget(this);
    };

    const originalConfigure = nodeType.prototype.onConfigure;
    nodeType.prototype.onConfigure = function () {
        originalConfigure?.apply(this, arguments);
        if (!this._paletteDirectorComposerInstalled) {
            this._paletteDirectorComposerInstalled = true;
            createComposerWidget(this);
            return;
        }
        this._paletteDirectorComposerReload?.();
    };

    const originalResize = nodeType.prototype.onResize;
    nodeType.prototype.onResize = function () {
        originalResize?.apply(this, arguments);
        this._paletteDirectorComposerApplyWidth?.();
    };
}

app.registerExtension({
    name: EXT_NAME,
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData?.name === TARGET_NODE) {
            installComposer(nodeType);
        }
    },
});
