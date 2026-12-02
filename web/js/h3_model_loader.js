/**
 * BSAI H3 Model Loader (BSAI_H3_ModelLoader) — 引擎 ↔ 模型排他联动
 *
 * 背景：节点上同时挂着本地 GGUF 与各 HTTP 引擎（Strata / Nemotron / NInfer）
 * 的专属控件，旧版前端不做区分，切到 NInfer 时仍会显示本地 GGUF 的
 * model_file / mmproj，造成"选错引擎还能看到别的引擎模型"的串味问题。
 *
 * 本扩展做两件事：
 *  1) 按 backend 下拉值显隐专属 widget（与 BSAI-Qwen-Prompt-Enhancer /
 *     BSAI_ComfyUI_Nodes/qwen_model_loader.js 同一套 options.hidden 机制）；
 *  2) 本地 llama.cpp 视图下，model_file / mmproj 下拉只保留本地模型，
 *     其他专属引擎目录（Strata/Nemotron/Flint/DeepSeek/NInfer/NPU/Florence）
 *     的模型在下拉里隐藏。服务端选项列表保持全量，旧工作流存档值仍可通过校验。
 */

import { app } from "../../../scripts/app.js";

const LOADER_CLASS = "BSAI_H3_ModelLoader";

// backend 标签必须与 BSAI_MiniMAX_H3_Prompt.py INPUT_TYPES 完全一致
const BACKEND_LOCAL = "llama.cpp (local GGUF)";
const BACKEND_STRATA = "BSAI Strata (Qwen3.8-Flash-Next @8080)";
const BACKEND_NEMOTRON = "BSAI Nemotron (llama.cpp @8085)";
const BACKEND_NINFER = "BSAI NInfer (local reverse @808x)";

// 所有引擎都保留的通用控件
const COMMON_WIDGETS = ["backend", "context_length"];

// backend 值 -> 该引擎下可见的 widget 名
const BACKEND_WIDGET_GROUPS = {
  [BACKEND_LOCAL]: COMMON_WIDGETS.concat([
    "model_family",
    "model_file",
    "mmproj",
    "enable_thinking",
    "gpu_layers",
  ]),
  [BACKEND_STRATA]: COMMON_WIDGETS.slice(),
  [BACKEND_NEMOTRON]: COMMON_WIDGETS.slice(),
  [BACKEND_NINFER]: COMMON_WIDGETS.concat(["ninfer_model"]),
};

// 其他专属引擎 / 插件占用的 models/LLM 一级目录（小写匹配，含子目录前缀）。
// 本地 llama.cpp 下拉不展示这些目录下的模型，避免引擎间串味。
const ENGINE_OWNED_DIRS = new Set([
  "deepseek",
  "flint",
  "nemotron",
  "ninfer",
  "qwen3.8-flash-next",
  "florence-2-base",
  "florence-2-base-promptgen-v2.0",
  "qwen3-4b-npu-ir",
  "qwen3-4b-npu-sym-ir",
  "qwen3-4b-ov",
]);

function topDir(rel) {
  return String(rel || "").replace(/\\/g, "/").split("/")[0].toLowerCase();
}

function isLocalLlmFile(rel) {
  // 占位哨兵（"None" / "(Place models ...)" 等）无目录前缀，保留
  if (!rel || rel.startsWith("(")) return true;
  return !ENGINE_OWNED_DIRS.has(topDir(rel));
}

function setWidgetHidden(widget, hidden) {
  if (!widget) return;
  if (widget.options) {
    widget.options.hidden = hidden;
  }
  // 新版 Vue 前端兼容
  if (widget.element) {
    widget.element.style.display = hidden ? "none" : "";
  }
}

function findWidget(node, name) {
  return (node.widgets || []).find((w) => w.name === name);
}

/**
 * 下拉选项自愈：当前值不在（过滤后的）选项列表里时，重置为首项，
 * 避免 ComfyUI 报 "Value not in list" 红框阻塞整图。
 */
function healComboValue(node, widget) {
  if (!widget || widget.type !== "combo" || !Array.isArray(widget.options.values)) return;
  const vals = widget.options.values;
  if (!vals.length || vals.includes(widget.value)) return;
  widget.value = vals[0];
  if (typeof widget.callback === "function") {
    try { widget.callback(widget.value); } catch (_) {}
  }
  if (Array.isArray(node.widgets_values)) {
    const i = node.widgets.indexOf(widget);
    if (i >= 0) node.widgets_values[i] = widget.value;
  }
}

/**
 * 本地 GGUF 视图下过滤 model_file / mmproj 下拉，隐藏其他引擎目录的模型；
 * 切到 HTTP 引擎时恢复全量列表（服务端校验仍以全量列表为准）。
 */
function filterLocalCombo(node, widget, showLocalOnly) {
  if (!widget || widget.type !== "combo" || !Array.isArray(widget.options.values)) return;
  if (!Array.isArray(widget.options._bsaiAllValues)) {
    widget.options._bsaiAllValues = widget.options.values.slice();
  }
  const all = widget.options._bsaiAllValues;
  let filtered = showLocalOnly ? all.filter(isLocalLlmFile) : all;
  if (!filtered.length) filtered = all; // 兜底：别把下拉掏空
  widget.options.values = filtered;
  healComboValue(node, widget);
}

function syncNode(node) {
  if (!node || !node.widgets) return;
  const backendWidget = findWidget(node, "backend");
  if (!backendWidget) return;

  const backendValue = backendWidget.value;
  const visible = BACKEND_WIDGET_GROUPS[backendValue];
  // 未知 / 旧版标签兜底：全部可见，避免误隐藏导致节点不可用
  const visibleNames = visible || node.widgets.map((w) => w.name);
  const showLocalOnly = backendValue === BACKEND_LOCAL;

  for (const w of node.widgets) {
    if (!w || w.name === "backend") continue;
    setWidgetHidden(w, !visibleNames.includes(w.name));
    if (w.name === "model_file" || w.name === "mmproj") {
      filterLocalCombo(node, w, showLocalOnly);
    }
  }

  if (node.graph) node.graph.setDirtyCanvas(true, true);
}

app.registerExtension({
  name: "BSAI.H3.ModelLoader.BackendExclusive",

  nodeCreated(node) {
    if ((node.comfyClass || node.constructor?.comfyClass) !== LOADER_CLASS) return;

    // backend 切换时同步显隐 + 过滤下拉
    const backendWidget = findWidget(node, "backend");
    if (backendWidget) {
      const origCallback = backendWidget.callback;
      backendWidget.callback = function (value, ...args) {
        const r = origCallback ? origCallback.call(this, value, ...args) : undefined;
        syncNode(node);
        return r;
      };
    }

    // 工作流加载时：widget 值在 nodeCreated 之后才回填，包 onConfigure 按存档 backend 恢复
    const origConfigure = node.onConfigure;
    node.onConfigure = function (...args) {
      const r = origConfigure ? origConfigure.apply(this, args) : undefined;
      setTimeout(() => syncNode(node), 100);
      return r;
    };

    setTimeout(() => syncNode(node), 100);
  },
});
