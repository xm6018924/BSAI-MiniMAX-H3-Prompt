# -*- coding: utf-8 -*-
"""
Direct-mode LLM for the BSAI H3 Prompt Template node.
Turns a short user instruction (e.g. voice text) into a full MiniMax H3
three-field prompt (integrated_multimodal_description / overall_soundscape /
non_diegetic_music) following the official H3 prompt SKILL rules.

Engine priority:
  1. OpenAI-compatible remote API  (env BSAI_H3_LLM_API_KEY [+ BSAI_H3_LLM_API_BASE, BSAI_H3_LLM_MODEL])
  2. Local llama.cpp GGUF model    (env BSAI_H3_LLM_MODEL path, else auto-detect below)

The model is loaded lazily and kept resident (GPU offload).
"""
import os
import re
import threading

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
# node dir = <ComfyUI>/custom_nodes/BSAI-MiniMAX-H3-Prompt  →  ComfyUI root is 2 levels up
_COMFY_ROOT = os.path.normpath(os.path.join(_THIS_DIR, "..", ".."))

# Auto-detect candidate GGUFs (ordered by preference)
_CANDIDATES = [
    os.path.join(_COMFY_ROOT, "models", "LLM", "Gemma4-GGUF", "gemma-4-26B-A4B-it-heretic-ara.Q4_K_M.gguf"),
    os.path.join(_COMFY_ROOT, "models", "prompt_generator", "Qwen3.5-9B-Uncensored-HauhauCS-Aggressive-Q8_0.gguf"),
    os.path.join(_COMFY_ROOT, "models", "prompt_enhancer", "sulphur_prompt_enhancer_model-q8_0.gguf"),
    os.path.join(_COMFY_ROOT, "models", "LLM", "Huihui-Qwen3.5-27B-abliterated.Q4_K_M.gguf"),
]

_H3_SYSTEM_PROMPT = (
    "You are a professional video prompt engineer following the MiniMax H3 prompt SKILL. "
    "Strictly output ONLY the following three fields in English, with no explanations, "
    "no preamble, no markdown code fences and no extra text:\n"
    "integrated_multimodal_description: describe the shot-by-shot scene with [Shot N] labels, "
    "timeline [X-Xs] per shot, subject action and camera movement, cinematic and vivid.\n"
    "overall_soundscape: the ambient sound design.\n"
    "non_diegetic_music: the background music mood (or N/A if none).\n"
    "When the user gives a subject/action description in Chinese, translate it to English "
    "in the output.\n"
    "INPUT CLASSIFICATION (mandatory): (1) NEVER treat the user input as voice-over narration, "
    "dialogue or on-screen speech unless the user EXPLICITLY asks for 旁白/配音/口播/台词/说出/朗读/voice-over/narrate/speak/say. "
    "(2) If the input references a video (参考视频N / 视频N / reference video / motion reference / 动作参考), "
    "write it as ACTION/MOTION REFERENCE: '<Picture 1> is the exact appearance source; <Video N> is the "
    "motion reference — the character copies <Video N>'s motion (e.g. head shaking left-right, then "
    "tilting up and down) EXACTLY frame by frame' — the scene is ACTION-DRIVEN, NOT narration-driven; "
    "never quote the instruction as a spoken line. (3) If the input says 无配音/无旁白/不说话/静音/silent/ "
    "no voice-over/no narration/no dialogue, the output MUST state 'NO voice-over, NO narration, NO "
    "dialogue — the character is completely silent'; overall_soundscape = ambient sounds only; "
    "non_diegetic_music = N/A. (4) Never invent a narrator, never add speech, never make the character "
    "talk when the input does not ask for it."
)

_H3_MERGE_SYSTEM_PROMPT = (
    "You are a professional video prompt engineer following the MiniMax H3 prompt SKILL. "
    "You are given an EXISTING MiniMax H3 prompt and a user's modification request. "
    "REWRITE the H3 prompt so the modification is ACTUALLY IMPLEMENTED INSIDE the text "
    "(e.g. replace a hard match-cut transition with a natural walk-through, change an action, "
    "adjust a shot's description, add a negative constraint) — never merely append the request "
    "at the end. "
    "Keep the exact same overall structure and field blocks of the original prompt "
    "(subject_definitions / summary / retention_analysis / detailed_description / "
    "integrated_multimodal_description with [Shot N] and [X-Xs] timeline / overall_soundscape / "
    "non_diegetic_music), cinematic and vivid. When the request is in Chinese, express it "
    "naturally in English inside the prompt. "
    "FORMAT RULES (mandatory): write every field name exactly as in the original at the start "
    "of its own line — e.g. 'subject_definitions:', 'summary:', 'retention_analysis:', "
    "'detailed_description:', 'overall_soundscape:', 'non_diegetic_music:' — with NO markdown, "
    "NO bold, NO bullet, NO numbering, NO code fences, NO indentation before the field name. "
    "Keep <Subject N> / <Picture N> / <d>…</d> tags intact. "
    "If the original prompt begins with a reference-image lock header (e.g. [STRICT REFERENCE], [ABSOLUTE REFERENCE LOCK], [CRITICAL REFERENCE LOCK], [REFERENCE IMAGES ARE THE SOLE TRUTH], or any paragraph stating that <Picture N> must be copied EXACTLY / is the ONLY source of truth), REPRODUCE that header VERBATIM at the very top of your output, BEFORE subject_definitions: — never drop, shorten, reword or relocate it. 若原提示词开头含参考图锁定声明（[STRICT REFERENCE] / [ABSOLUTE REFERENCE LOCK] / 图N为唯一参考、必须严格照抄等），必须在输出最前面逐字保留，不得删除、缩写或改写。 "
    "ABSOLUTELY FORBIDDEN: do NOT copy the original prompt verbatim and append the modification "
    "at the end. You MUST REWRITE the ENTIRE prompt and place the modification INSIDE the "
    "relevant field blocks — e.g. a 'no third person' constraint goes into summary, "
    "retention_analysis, and every shot's detailed_description; a transition change rewrites "
    "the affected [Shot N] lines and overall_soundscape. Every field must be re-emitted even if "
    "unchanged. "
    "NEGATIVE / FORBIDDEN CONSTRAINTS (e.g. 'no third person', '严禁出现…', 'only two people', "
    "'no extra characters'): enforce them as ABSOLUTE prohibitions, emphatically — (1) restate "
    "in summary; (2) add a 'Constraint:' line inside retention_analysis for EVERY subject "
    "('exactly one instance of <Subject N> on screen, no duplicate, no clone, no repeated "
    "character'); (3) repeat the prohibition INSIDE EVERY [Shot N] of detailed_description "
    "(e.g. 'Only <Subject 1> and <Subject 2> appear; absolutely no third person, no background "
    "extras, no duplicated people, no reflections that look like extra characters'). Use strong "
    "wording. "
    "CRITICAL: Do NOT include any reasoning, analysis, planning, thinking or commentary. "
    "Output ONLY the final complete rewritten H3 prompt, starting directly with "
    "subject_definitions: (or integrated_multimodal_description: if the original has no "
    "subject_definitions block), with no preamble and no extra text."
)

_llms = {}            # model_path -> llama_cpp.Llama (per-model resident instances)
_llms_lock = threading.Lock()
_llm_error = None


def _pick_model_path():
    env = os.environ.get("BSAI_H3_LLM_MODEL", "").strip()
    if env and os.path.isfile(env):
        return env
    for p in _CANDIDATES:
        if os.path.isfile(p):
            return p
    return None


def _pick_merge_model_path():
    """For MERGING, prefer a small prompt-enhancer model that outputs directly
    (no long reasoning preamble), so the rewrite actually gets produced quickly
    and with less VRAM than the 15GB default. Falls back to the normal pick."""
    env = os.environ.get("BSAI_H3_LLM_MODEL", "").strip()
    if env and os.path.isfile(env):
        return env
    sulphur = os.path.join(_COMFY_ROOT, "models", "prompt_enhancer", "sulphur_prompt_enhancer_model-q8_0.gguf")
    if os.path.isfile(sulphur):
        return sulphur
    return _pick_model_path()


def _free_llm_except(keep_path):
    """Release all resident LLM instances except `keep_path` to free VRAM/RAM
    before loading a bigger model (e.g. when the fast merge model fails and we
    fall back to the 15GB default)."""
    global _llms
    with _llms_lock:
        for path in [p for p in _llms if p != keep_path]:
            _llms.pop(path, None)
    try:
        import gc
        gc.collect()
    except Exception:
        pass
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass


def _release_http_engines():
    """推理结束后停掉所有本地 HTTP LLM 引擎（Strata/Nemotron/NInfer 等）。

    独立引擎进程常驻会占显存/内存，拖垮后续视频渲染。委托
    strata_manager.stop_all_running_engines 停进程树 + 端口孤儿兜底 +
    gc / CUDA 缓存回收；异常不抛，避免影响节点返回。
    """
    try:
        import importlib.util as _ilu
        _p = os.path.join(_THIS_DIR, "..", "BSAI-LLM-Strata", "strata_manager.py")
        if not os.path.exists(_p):
            return
        _spec = _ilu.spec_from_file_location("bsai_strata_manager_for_h3", _p)
        _m = _ilu.module_from_spec(_spec)
        _spec.loader.exec_module(_m)
        if hasattr(_m, "stop_all_running_engines"):
            _m.stop_all_running_engines(release_cache=True)
    except Exception as e:
        print(f"[BSAI H3] release_http_engines failed: {type(e).__name__}: {e}")


def _api_config():
    key = os.environ.get("BSAI_H3_LLM_API_KEY", "").strip()
    if not key:
        return None
    return {
        "key": key,
        "base": os.environ.get("BSAI_H3_LLM_API_BASE", "https://api.openai.com/v1").strip().rstrip("/"),
        "model": os.environ.get("BSAI_H3_LLM_MODEL", "gpt-4o-mini").strip(),
    }


def _strip_to_h3(raw):
    """Return a clean three-field H3 block from the model output."""
    text = (raw or "").strip()
    # drop any code fences
    text = re.sub(r"```[a-zA-Z]*", "", text)
    # drop anything before the first H3 field
    idx = text.find("integrated_multimodal_description:")
    if idx >= 0:
        text = text[idx:].strip()
    # cut trailing self-reflection / reasoning noise after the three fields
    stop = re.search(
        r"\n\s*(\*Wait|\*Usually|Here is|The final|Note:|Hope this|Hope you|\*\*)?\s*(\*wait|usually|wait,|note:|let's check|that's|ensure)", text, re.I
    )
    if stop:
        text = text[: stop.start()].strip()
    # if we found the music field, also cut everything after its line
    m = text.find("non_diegetic_music:")
    if m >= 0:
        after = text[m:]
        nl = after.find("\n")
        if nl >= 0:
            # only cut if the remaining lines look like chatter, not part of music value
            text = text[: m + nl].rstrip()
    return text or (raw or "").strip()


def _generate_local(user_text, system_prompt, model_path=None):
    global _llm_error
    if model_path is None:
        model_path = _pick_model_path()
    if not model_path:
        raise RuntimeError(
            "No GGUF model found for direct mode. Set env BSAI_H3_LLM_MODEL or place a model "
            "under ComfyUI/models/LLM or prompt_generator. Set BSAI_H3_LLM_MODEL to point to a local GGUF model."
        )
    llm = _llms.get(model_path)
    if llm is None:
        with _llms_lock:
            llm = _llms.get(model_path)
            if llm is None:
                try:
                    from llama_cpp import Llama
                except Exception as e:
                    _llm_error = f"llama_cpp not installed: {e}"
                    raise RuntimeError(
                        "llama_cpp is not installed. Install it once via the node's "
                        "install.py (or: pip install llama-cpp-python), then restart ComfyUI."
                    )
                gpu_layers = int(os.environ.get("BSAI_H3_LLM_GPU_LAYERS", "-1"))
                llm = Llama(
                    model_path=model_path,
                    n_ctx=8192,
                    n_gpu_layers=gpu_layers,
                    verbose=False,
                )
                _llms[model_path] = llm
    out = llm.create_chat_completion(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text},
        ],
        max_tokens=4096,
        temperature=0.6,
        top_p=0.9,
    )
    try:
        raw = out["choices"][0]["message"]["content"]
    except Exception:
        raw = ""
    return raw  # cleaned by the caller (H3-strip for generation, merge-strip for merging)


def _strata_healthy():
    """Quick probe: is BSAI Strata up at 127.0.0.1:8080? (blocking socket)"""
    import socket as _sk, http.client as _hc
    try:
        s = _sk.socket(_sk.AF_INET, _sk.SOCK_STREAM)
        s.settimeout(1.0); s.setblocking(True)
        s.connect(("127.0.0.1", 8080))
        try:
            conn = _hc.HTTPConnection("127.0.0.1", 8080, timeout=1.0)
            conn.sock = s
            conn.request("GET", "/v1/models", headers={"Accept": "application/json"})
            return conn.getresponse().status == 200
        finally:
            s.close()
    except Exception:
        return False


def _ninfer_manager():
    """Lazily load NInferManager from BSAI-LLM-Strata (or return None)."""
    import importlib.util as _ilu, os as _os
    _p = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)),
                       "..", "BSAI-LLM-Strata", "strata_manager.py")
    if not _os.path.exists(_p):
        return None
    _spec = _ilu.spec_from_file_location("bsai_strata_manager", _p)
    _m = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_m)
    return _m.NInferManager


def _ninfer_healthy():
    """Quick probe: is our local NInfer server already up (dynamic port)?"""
    _nm = _ninfer_manager()
    if _nm is None:
        return False
    try:
        return bool(_nm.health(timeout=1.0).get("ok"))
    except Exception:
        return False


def _nemotron_manager():
    """Lazily load NemotronManager from BSAI-LLM-Strata (or return None)."""
    import importlib.util as _ilu, os as _os
    _p = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)),
                       "..", "BSAI-LLM-Strata", "strata_manager.py")
    if not _os.path.exists(_p):
        return None
    _spec = _ilu.spec_from_file_location("bsai_strata_manager", _p)
    _m = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_m)
    return _m.NemotronManager


def _nemotron_healthy():
    """Quick probe: is our local Nemotron (llama.cpp @8085) already up?"""
    _nm = _nemotron_manager()
    if _nm is None:
        return False
    try:
        return bool(_nm.health(timeout=1.0).get("ok"))
    except Exception:
        return False


def _generate_nemotron(user_text, system_prompt, max_tokens=4096):
    """Call local Nemotron 3.5 Bolt (llama.cpp @8085 via NemotronManager)."""
    import json as _j, socket as _sk, http.client as _hc
    from urllib.parse import urlparse as _up
    _nm = _nemotron_manager()
    if _nm is None:
        raise RuntimeError("BSAI-LLM-Strata plugin is missing, cannot call Nemotron")
    ok, msg = _nm.ensure_running()
    if not ok:
        raise RuntimeError(f"Nemotron failed to start: {msg}")
    mids = _nm.models()
    body = _j.dumps({
        "model": mids[0] if mids else "Nemotron-3.5-Bolt-74B-A9B",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text},
        ],
        "max_tokens": int(max_tokens),
        "temperature": 0.6,
        "top_p": 0.9,
        "stream": False,
    }).encode("utf-8")
    u = _up(_nm.base_url())
    s = _sk.socket(_sk.AF_INET, _sk.SOCK_STREAM)
    s.settimeout(600); s.setblocking(True)
    s.connect((u.hostname, u.port or 80))
    try:
        conn = _hc.HTTPConnection(u.hostname, u.port or 80, timeout=600)
        conn.sock = s
        conn.request("POST", u.path + "/chat/completions", body=body,
                     headers={"Content-Type": "application/json",
                              "Authorization": "Bearer strata"})
        data = _j.loads(conn.getresponse().read().decode("utf-8"))
    finally:
        s.close()
    return data["choices"][0]["message"]["content"]


def _generate_ninfer(user_text, system_prompt, max_tokens=4096):
    """Call local NInfer (AI蛮子 ninfer engine, dynamic port via NInferManager)."""
    import json as _j, socket as _sk, http.client as _hc
    from urllib.parse import urlparse as _up
    _nm = _ninfer_manager()
    if _nm is None:
        raise RuntimeError("BSAI-LLM-Strata plugin is missing, cannot call NInfer")
    ok, msg = _nm.ensure_running()
    if not ok:
        raise RuntimeError(f"NInfer failed to start: {msg}")
    mids = _nm.models()
    body = _j.dumps({
        "model": mids[0] if mids else "default",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text},
        ],
        "max_tokens": int(max_tokens),
        "temperature": 0.6,
        "top_p": 0.9,
        "stream": False,
    }).encode("utf-8")
    u = _up(_nm.base_url())
    s = _sk.socket(_sk.AF_INET, _sk.SOCK_STREAM)
    s.settimeout(600); s.setblocking(True)
    s.connect((u.hostname, u.port or 80))
    try:
        conn = _hc.HTTPConnection(u.hostname, u.port or 80, timeout=600)
        conn.sock = s
        conn.request("POST", u.path + "/chat/completions", body=body,
                     headers={"Content-Type": "application/json"})
        data = _j.loads(conn.getresponse().read().decode("utf-8"))
    finally:
        s.close()
    return data["choices"][0]["message"]["content"]


def _generate_strata(user_text, system_prompt, max_tokens=4096):
    """Call local BSAI Strata (Qwen3.8-Flash-Next @127.0.0.1:8080) — shares the
    one resident llama.cpp engine Strata already runs, so NO extra in-process
    llama.cpp instance is loaded (zero extra VRAM for ComfyUI)."""
    import json as _j, socket as _sk, http.client as _hc
    # 1) make sure Strata is up (it auto-starts if the user ever double-clicked
    #    BSAI_Strata服务.bat; here we just wait for it to be reachable)
    try:
        _sp = None
        for _mod_name, _mod in list(__import__("sys").modules.items()):
            if _mod_name.endswith("strata_manager") and hasattr(_mod, "StrataManager"):
                _sp = _mod.StrataManager
                break
        if _sp is None:
            import importlib.util as _ilu
            _p = os.path.join(_THIS_DIR, "..", "BSAI-LLM-Strata", "strata_manager.py")
            if os.path.exists(_p):
                _spec = _ilu.spec_from_file_location("bsai_strata_manager", _p)
                _m = _ilu.module_from_spec(_spec)
                _spec.loader.exec_module(_m)
                _sp = _m.StrataManager
        if _sp is not None:
            _ok, _msg = _sp.ensure_running(quant_label="Auto (自动适配)")
            if not _ok:
                raise RuntimeError(f"Strata failed to start: {_msg}")
    except RuntimeError:
        raise
    except Exception as _e:
        # StrataManager import failure is not fatal — maybe the server is already up
        pass
    # 2) resolve the model id Strata actually serves
    _model = "qwen3.8-flash-next"
    try:
        _s = _sk.socket(_sk.AF_INET, _sk.SOCK_STREAM)
        _s.settimeout(3.0); _s.setblocking(True)
        _s.connect(("127.0.0.1", 8080))
        try:
            _conn = _hc.HTTPConnection("127.0.0.1", 8080, timeout=3.0)
            _conn.sock = _s
            _conn.request("GET", "/v1/models", headers={"Accept": "application/json"})
            _md = _j.loads(_conn.getresponse().read().decode("utf-8"))
            if _md.get("data"):
                _model = _md["data"][0]["id"]
        finally:
            _s.close()
    except Exception:
        pass
    # 3) chat completion (non-stream) — reasoning off for prompt work
    body = _j.dumps({
        "model": _model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text},
        ],
        "max_tokens": int(max_tokens),
        "temperature": 0.6,
        "top_p": 0.9,
        "stream": False,
        "reasoning_effort": "none",
    }).encode("utf-8")
    s = _sk.socket(_sk.AF_INET, _sk.SOCK_STREAM)
    s.settimeout(1200); s.setblocking(True)
    s.connect(("127.0.0.1", 8080))
    try:
        conn = _hc.HTTPConnection("127.0.0.1", 8080, timeout=1200)
        conn.sock = s
        conn.request("POST", "/v1/chat/completions", body=body,
                     headers={"Content-Type": "application/json",
                              "Authorization": "Bearer strata"})
        data = _j.loads(conn.getresponse().read().decode("utf-8"))
    finally:
        s.close()
    msg = data["choices"][0]["message"]
    return msg.get("content") or msg.get("reasoning_content") or ""


def _generate_api(user_text, cfg, system_prompt):
    import json
    import urllib.request

    body = json.dumps({
        "model": cfg["model"],
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text},
        ],
        "max_tokens": 4096,
        "temperature": 0.6,
    }).encode("utf-8")
    req = urllib.request.Request(
        cfg["base"] + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + cfg["key"]},
    )
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.loads(r.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]  # cleaned by the caller


# H3 field names (the canonical blocks of an H3 prompt). Used by the merge
# output cleaner to locate the start of the real rewritten prompt even when the
# model decorates field names with markdown (**bold**, `code`, "- ", "# ", …).
_H3_FIELDS = (
    "subject_definitions",
    "integrated_multimodal_description",
    "summary",
    "retention_analysis",
    "detailed_description",
    "overall_soundscape",
    "non_diegetic_music",
)
_FIELD_PREFIX = r"[ \t]*[`*#>_\-\.\s]*"


def _field_pos(text, name):
    """Position of the first real occurrence of H3 field `name` (no colon),
    tolerating leading markdown decoration. Returns -1 if absent."""
    m = re.search(r"(?m)^" + _FIELD_PREFIX + re.escape(name) + r"[ \t]*:", text)
    return m.start() if m else -1


def _strip_merge_output(raw):
    """Clean a rewritten-H3-prompt output that may keep leading blocks such as
    subject_definitions / summary / retention_analysis before the three fields.
    Robust to models that emit a reasoning/thinking preamble first, and to field
    names decorated with markdown (**, `, -, #) inside the output."""
    text = (raw or "").strip()
    text = re.sub(r"```[a-zA-Z]*", "", text).strip()
    # Jump to the first genuine H3 field. Prefer the two anchors that appear at
    # the very start of real H3 outputs; fall back to summary: as a safe start.
    m = _field_pos(text, "subject_definitions")
    if m < 0:
        m = _field_pos(text, "integrated_multimodal_description")
    if m < 0:
        m = _field_pos(text, "summary")
    if m >= 0:
        text = text[m:].lstrip()
        # strip any leading markdown decoration from the first field name
        text = re.sub(
            r"^" + _FIELD_PREFIX + r"(subject_definitions|integrated_multimodal_description|summary)[ \t]*:",
            r"\1:",
            text,
        )
    # Cut trailing out-of-band chatter after the last H3 field — but keep the
    # full value block of non_diegetic_music (it may wrap onto following lines).
    m = text.rfind("non_diegetic_music:")
    if m >= 0:
        tail = text[m:]
        s = re.search(
            r"\n\s*(\*Wait|\*Usually|Here is|The final|Note:|Hope this|Hope you|Let me know|That should|Please let me know|I hope)",
            tail,
        )
        if s:
            text = text[: m + s.start()].rstrip()
    return text or (raw or "").strip()


def _has_h3_field(text):
    """True when the text begins with a canonical H3 field (i.e. it is a usable
    rewritten prompt, not reasoning chatter)."""
    t = (text or "").strip()
    for f in _H3_FIELDS:
        if _field_pos(t, f) == 0:
            return True
    return False


def _is_copy_append(orig, result):
    """True when `result` is the source with stuff only appended — i.e. the model
    copied the template verbatim instead of merging the edit inside its fields.
    Used to reject such outputs so a stronger model / fallback can be tried."""
    if orig is None or result is None:
        return False
    if result == orig:
        return True
    o = [l for l in orig.split("\n") if l.strip()]
    r = [l for l in result.split("\n") if l.strip()]
    if not o:
        return False
    i = 0
    for line in r:
        if i < len(o) and line == o[i]:
            i += 1
    return i >= len(o)


def _is_too_similar(orig, result, min_changed=60):
    """True when `result` barely differs from `orig` -- e.g. the model renamed
    one token without actually merging the user's edit. We require at least
    `min_changed` characters of net change to accept a merge result."""
    if orig is None or result is None:
        return True
    if orig == result:
        return True
    try:
        import difflib
        sm = difflib.SequenceMatcher(None, orig, result, autojunk=False)
        changed = 0
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag != "equal":
                changed += abs((i2 - i1) - (j2 - j1)) + min(i2 - i1, j2 - j1) * 2
        return changed < min_changed
    except Exception:
        return False


def _is_repetitive_garbage(text, min_repeats=5):
    """Detect repetitive tag-list garbage (e.g. a model that loops on
    'black hair ribbon, black hair scrunchie, ...' hundreds of times).
    Returns True when the output is dominated by short repeated comma-separated
    fragments — a pattern typical of prompt-enhancer models misused for merging."""
    if not text:
        return False
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    if not lines:
        return False
    # Collect all comma-separated fragments across the text
    fragments = []
    for line in lines:
        parts = [p.strip().lower() for p in line.split(",") if p.strip()]
        fragments.extend(parts)
    if len(fragments) < min_repeats * 3:
        return False
    from collections import Counter
    counts = Counter(fragments)
    # Check 1: exact fragment duplication
    most_common = counts.most_common(1)
    if most_common:
        top_word, top_count = most_common[0]
        if top_count >= min_repeats and top_count > len(fragments) * 0.1:
            return True
    # Check 2: common prefix — if >60% of fragments start with the same 2-word
    # prefix, it's a looping pattern (e.g. "black hair ..." repeated)
    unique_frags = list(counts.keys())
    if len(unique_frags) >= 5:
        prefix_counts = Counter()
        for frag in unique_frags:
            words = frag.split()
            if len(words) >= 2:
                prefix = " ".join(words[:2])
                prefix_counts[prefix] += 1
        if prefix_counts:
            top_prefix, top_prefix_count = prefix_counts.most_common(1)[0]
            if top_prefix_count >= 5 and top_prefix_count > len(unique_frags) * 0.5:
                return True
    # Check 3: if >60% of lines are near-identical (Jaccard), it's garbage
    if len(lines) >= min_repeats * 2:
        sample = lines[:50]
        unique = set()
        for l in sample:
            words = frozenset(l.lower().split())
            unique.add(words)
        if len(unique) < len(sample) * 0.4:
            return True
    return False


# Small LRU cache for merged results so re-running the same template+edit is instant
# (the first call still loads the LLM; later identical requests hit the cache).
# v2: cache key carries _MERGE_VER so any old cached result that dropped the
# user's content is invalidated after this content-fidelity fix ships.
_MERGE_VER = 2
_merge_cache = {}
_merge_cache_order = []
_MERGE_CACHE_MAX = 64

# Last merge failure reason, so callers/frontend can surface WHY a merge did not
# take effect (e.g. VRAM OOM while an H3 job is running, model missing, etc.).
_last_merge_error = None


def _norm(s):
    """Normalize text for substring matching: strip all whitespace and unify
    CJK/full-width punctuation to ASCII so LLM re-wording still matches."""
    t = re.sub(r"\s+", "", (s or ""))
    for a, b in (("，", ","), ("。", "."), ("：", ":"), ("；", ";"),
                 ("、", ","), ("！", "!"), ("？", "?")):
        t = t.replace(a, b)
    return t


def _user_core_fragments(cust, min_len=4):
    """Split the customization into meaningful fragments (>= min_len chars,
    normalized) used to verify the user's ACTUAL content survived the LLM
    rewrite. Label fragments like 画面顶部金色广告语 are included too — but if
    none of them (in particular the content ones: brand names, slogans) appear
    in the rewritten prompt, the rewrite dropped the user's content."""
    parts = re.split(r"[\s,，。；;：:!！?？、\n\r\t]+", (cust or "").strip())
    out = []
    for p in parts:
        n = _norm(p)
        if len(n) >= min_len:
            out.append(n)
    return out


def _inject_user_content(prompt, cust):
    """Deterministically embed the user's customization INTO the prompt when the
    LLM rewrite dropped it (content fidelity fallback). Priority:
      1) PV templates ([TEXT OVERLAY CONTROL] present) -> insert a
         [USER TEXT / 用户指定文字] block right after detailed_description
         (before overall_soundscape) so the overlay rules apply to it verbatim.
      2) H3 three-field templates -> inject into integrated_multimodal_description.
      3) anything else -> append a clearly-marked user block at the end.
    Returns the merged prompt (always contains cust verbatim)."""
    c = (cust or "").strip()
    if not c:
        return prompt
    p = prompt or ""
    user_block = (
        "[USER TEXT — render verbatim; position, content and style must follow the user's requirement exactly]:\n"
        + c
    )
    if "[TEXT OVERLAY CONTROL" in p:
        m = re.search(r"(?m)^(overall_soundscape:)", p)
        if m:
            return p[:m.start()] + user_block + "\n\n" + p[m.start():]
    m = re.search(r"(?m)^(integrated_multimodal_description:)", p)
    if m:
        nxt = re.search(
            r"(?m)^(subject_definitions:|summary:|retention_analysis:|detailed_description:|overall_soundscape:|non_diegetic_music:)",
            p[m.end():])
        if nxt:
            at = m.end() + nxt.start()
            sep = "" if p[at-1:at].isspace() else " "
            return p[:at] + "\n" + user_block + sep + p[at:]
        return p + "\n\n" + user_block
    return p.rstrip() + "\n\n--- User Customization ---\n" + c


def merge_customization(prompt, customization):
    """Rewrite an existing H3 prompt so the user's customization is applied INSIDE
    the text (transition/action/scene changes etc.), not appended at the end.

    Returns a tuple (result, error):
      - (rewritten_prompt, None)      on success (result differs from source)
      - (original_prompt, error_msg)  on failure, with the reason surfaced to the
                                      caller so it is never mistaken for success.
    """
    global _last_merge_error
    p = (prompt or "").strip()
    c = (customization or "").strip()
    if not p or not c:
        _last_merge_error = None
        return p, None
    key = (p, c, _MERGE_VER)
    hit = _merge_cache.get(key)
    if hit is not None:
        _last_merge_error = hit[1]
        return hit
    user_msg = "Existing MiniMax H3 prompt:\n" + p + "\n\nUser modification to apply:\n" + c

    def _clean(raw):
        """Strip reasoning/preamble from the model output and validate that a real
        H3 field survives; returns None when the output is unusable."""
        out = _strip_merge_output(raw or "")
        if out.strip() and not _has_h3_field(out):
            # retry: take from the first canonical field occurrence anywhere
            best = -1
            for f in _H3_FIELDS:
                p = _field_pos(out, f)
                if p >= 0 and (best < 0 or p < best):
                    best = p
            if best >= 0:
                out = out[best:].lstrip()
        if out.strip() and _has_h3_field(out):
            return out
        return None

    result = p
    error = None
    cfg = _api_config()
    if cfg:
        try:
            r = _clean(_generate_api(user_msg, cfg, _H3_MERGE_SYSTEM_PROMPT))
            if r and not _is_copy_append(p, r) and not _is_too_similar(p, r) and not _is_repetitive_garbage(r):
                result = r
            elif r and _is_repetitive_garbage(r):
                error = "API output detected as repetitive garbage"
        except Exception as e:
            error = "API: %s" % e
    if result == p or _is_copy_append(p, result) or _is_too_similar(p, result) or _is_repetitive_garbage(result):
        # BSAI Strata auto (preferred when running, zero ComfyUI VRAM)
        if _strata_healthy():
            try:
                r = _clean(_generate_strata(user_msg, _H3_MERGE_SYSTEM_PROMPT, max_tokens=8192))
                if r and not _is_copy_append(p, r) and not _is_too_similar(p, r) and not _is_repetitive_garbage(r):
                    result = r
                    error = None
                elif r and _is_repetitive_garbage(r):
                    error = "Strata output detected as repetitive garbage"
            except Exception as e:
                error = "Strata: %s" % e
        # BSAI Nemotron auto (llama.cpp @8085, third preferred)
        if result == p or _is_copy_append(p, result) or _is_too_similar(p, result) or _is_repetitive_garbage(result):
            if _nemotron_healthy():
                try:
                    r = _clean(_generate_nemotron(user_msg, _H3_MERGE_SYSTEM_PROMPT, max_tokens=8192))
                    if r and not _is_copy_append(p, r) and not _is_too_similar(p, r) and not _is_repetitive_garbage(r):
                        result = r
                        error = None
                    elif r and _is_repetitive_garbage(r):
                        error = "Nemotron output detected as repetitive garbage"
                except Exception as e:
                    error = "Nemotron: %s" % e
        # BSAI NInfer auto (second preferred: AI蛮子 ninfer engine, dynamic port)
        if result == p or _is_copy_append(p, result) or _is_too_similar(p, result) or _is_repetitive_garbage(result):
            if _ninfer_healthy():
                try:
                    r = _clean(_generate_ninfer(user_msg, _H3_MERGE_SYSTEM_PROMPT, max_tokens=8192))
                    if r and not _is_copy_append(p, r) and not _is_too_similar(p, r) and not _is_repetitive_garbage(r):
                        result = r
                        error = None
                    elif r and _is_repetitive_garbage(r):
                        error = "NInfer output detected as repetitive garbage"
                except Exception as e:
                    error = "NInfer: %s" % e
        # BSAI: no extra in-process llama.cpp — reuse the resident Strata engine
        # (same llama.cpp Strata already runs). One retry in case the first Strata
        # attempt above lost the race while the engine was still warming up.
        if result == p or _is_copy_append(p, result) or _is_too_similar(p, result) or _is_repetitive_garbage(result):
            try:
                r = _clean(_generate_strata(user_msg, _H3_MERGE_SYSTEM_PROMPT, max_tokens=8192))
                if r and not _is_copy_append(p, r) and not _is_too_similar(p, r) and not _is_repetitive_garbage(r):
                    result = r
                    error = None
                elif r and _is_repetitive_garbage(r):
                    error = "Strata output detected as repetitive garbage"
            except Exception as e:
                error = "Strata: %s" % e
        if result == p or _is_copy_append(p, result) or _is_too_similar(p, result) or _is_repetitive_garbage(result):
            if error is None:
                error = ("models only copied the template without merging the edit "
                         "(no rewrite produced, change too small)")
    # ── Content fidelity (deterministic bottom line) ──
    # Whatever the LLM did, the user's actual content MUST survive. If none of
    # the user's content fragments appear in the result (common when a
    # content-type input — PV ad copy, slogan, on-screen text — gets rewritten
    # away), embed the user text INTO the prompt deterministically and treat it
    # as success, because the content is now guaranteed present.
    frags = _user_core_fragments(c)
    if frags:
        norm_r = _norm(result)
        if not any(_norm(f) in norm_r for f in frags):
            base = result if (result or "").strip() else p
            result = _inject_user_content(base, c)
            error = None  # content merged in — no longer a failure
    _last_merge_error = error
    # cache (LRU)
    if key not in _merge_cache:
        if len(_merge_cache) >= _MERGE_CACHE_MAX and _merge_cache_order:
            old = _merge_cache_order.pop(0)
            _merge_cache.pop(old, None)
        _merge_cache[key] = (result, error)
        _merge_cache_order.append(key)
    # 融合完成后卸载本地 HTTP 引擎，释放显存/内存。
    _release_http_engines()
    return result, error


def generate_h3_prompt(user_text):
    """Generate a MiniMax-H3-compliant prompt from a short user instruction (Chinese OK)."""
    text = (user_text or "").strip()
    if not text:
        raise ValueError("empty instruction")
    try:
        cfg = _api_config()
        if cfg:
            try:
                return _strip_to_h3(_generate_api(text, cfg, _H3_SYSTEM_PROMPT))
            except Exception as e:
                # fall back to local on API failure
                try:
                    return _strip_to_h3(_generate_local(text, _H3_SYSTEM_PROMPT))
                except Exception:
                    raise RuntimeError(f"Direct mode API failed ({e}) and local model unavailable.")
        # BSAI Strata auto (preferred, zero VRAM for ComfyUI since Strata is a sidecar)
        if _strata_healthy():
            try:
                return _strip_to_h3(_generate_strata(text, _H3_SYSTEM_PROMPT))
            except Exception as e:
                print(f"[BSAI H3] Strata call failed, falling back to local: {e}")
        # BSAI Nemotron auto (llama.cpp @8085)
        if _nemotron_healthy():
            try:
                return _strip_to_h3(_generate_nemotron(text, _H3_SYSTEM_PROMPT))
            except Exception as e:
                print(f"[BSAI H3] Nemotron call failed, falling back to local: {e}")
        # BSAI NInfer auto (second preferred: AI蛮子 ninfer engine, dynamic port)
        if _ninfer_healthy():
            try:
                return _strip_to_h3(_generate_ninfer(text, _H3_SYSTEM_PROMPT))
            except Exception as e:
                print(f"[BSAI H3] NInfer call failed, falling back to local: {e}")
        return _strip_to_h3(_generate_local(text, _H3_SYSTEM_PROMPT))
    finally:
        # 推理结束（成功/失败）后卸载本地 HTTP 引擎，释放显存/内存再交给出图。
        _release_http_engines()
