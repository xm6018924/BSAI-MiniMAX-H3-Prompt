#!/usr/bin/env python3
"""Sync the 64 BV188mgzJECA fight-move templates into the BSAI-MiniMAX-H3-Prompt plugin.

Source of truth on the Film Factory side:
  BSAI-ComfyUI-H3-Film-Factory/web/js/fight_templates.js  (window.H3_FIGHT_TEMPLATES)

This plugin's two backend datasets stay in sync (same precedent as
tools/add_vfx_official_effects.py):
  templates/prompt_templates.json   (backend node, BSAI_H3_PromptTemplate)
  web/templates_data.json           (single source for the web browser)

After running this, regenerate lazy web layers:
  python tools/split_templates.py

Preview cards are copied from the Film Factory web/previews folder (they already
carry the round BSAI logo in the shared 512x512 card style).
"""

import io
import json
import os
import re
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

BACKEND = os.path.join(ROOT, "templates", "prompt_templates.json")
WEB = os.path.join(ROOT, "web", "templates_data.json")
COMBAT = os.path.join(ROOT, "web", "templates", "combat.json")
PREV_DST = os.path.join(ROOT, "web", "previews")

FF_ROOT = os.path.normpath(os.path.join(
    ROOT, "..", "BSAI-ComfyUI-H3-Film-Factory"))
FF_JS = os.path.join(FF_ROOT, "web", "js", "fight_templates.js")
FF_PREV = os.path.join(FF_ROOT, "web", "previews")

CAT_ID = "fight_pack"
CAT_META = {
    "id": CAT_ID,
    "name": "BSAI 打斗招式包 | BSAI Fight Moves",
    "name_en": "BV188mgzJECA V1.5.1 Fight Pack",
    "description": "源自 B站 BV188mgzJECA《V1.5.1 全能打斗工作台》的 64 条打斗招式：火影忍术、徒手拳腿、摔投缠斗、兵器剑术、法术斗法、群战战场、打斗运镜、命中反馈与环境破坏。对齐 H3 六段式口径，<Subject 1> 进攻方 / <Subject 2> 防守方。",
    "icon": "🥋",
}

SUB_META = {
    "ninja":       {"name": "火影忍术",     "name_en": "Ninja Arts Pack"},
    "strikes":     {"name": "徒手拳腿",     "name_en": "Strikes & Kicks"},
    "grapple":     {"name": "摔投缠斗",     "name_en": "Grapple & Takedown"},
    "weapon":      {"name": "兵器剑术",     "name_en": "Weapons & Swordplay"},
    "spell":       {"name": "法术斗法",     "name_en": "Spell & Energy Duel"},
    "battlefield": {"name": "群战战场",     "name_en": "Battlefield & Group Combat"},
    "fight_camera": {"name": "打斗运镜",    "name_en": "Fight Camera & Cutting"},
    "fx_hit":      {"name": "命中反馈与破坏", "name_en": "Hit Feedback & Destruction"},
}

# Per-template Chinese detailed-description line (display mirror of the English action).
ZH_ACTION = {
    "nin_rashomon": "双掌合十召唤五重巨型木门，从裂地中成排竖起，横亘于攻守之间，木屑碎屑迸溅，木门硬接冲击而不塌。",
    "nin_great_fire_annihilation": "深吸一口气喷出巨大橙红火墙，扇形火浪贴地席卷，火星与热浪扭曲扫向对手位置。",
    "nin_phoenix_shuriken": "掷出数枚缠火手里剑，各自沿弧形火轨扇形散开，赤红火焰尾迹连绵，命中处溅起火花与小爆点。",
    "nin_sharingan": "眼部特写，虹膜旋成红色万花筒写轮眼，勾玉清晰转动，预判来袭轨迹，身体抢先进入闪避线。",
    "nin_amaterasu": "视线所及在对手位置燃起纯黑火焰，黑炎附着缓燃，浓烟黑烬升腾，冷光舔舐，受击方被逼退，灼伤持续。",
    "nin_gate_door": "绿色查克拉护体爆发掀动须发衣物，肌肉绷紧青筋暴起，突进打出裹绿色查克拉的直拳，命中瞬间回收，对手头颈后仰滑步。",
    "nin_shuriken_barrage": "单手接连掷出快速手里剑流，钢铁星形暗器密集铺开，各自可见轨迹；对手侧身闪避，暗器擦中盔甲地面溅出火花。",
    "nin_kunai_lunge": "低身前扑贴身单手握苦无过顶掷出，苦无沿直线空中旋转，髋部拧转发力；对手急闪，苦无钉入后方表面发出闷响。",
    "nin_explosive_tag": "掷出贴地/贴甲的带符苦无，停顿一拍后橙火白烟径向炸开，冲击波推扬尘土碎石，对手被气浪掀得失衡护头穿过爆风。",
    "nin_shadow_clones": "分裂出数个同装同分的影分身，从多个方向错位合围逼近，协同施压；对手转身追踪四周威胁，防守在方向间转换。",
    "nin_chakra_heavy_combo": "查克拉护体中快速近身组合拳：刺探直拳、转体摆拳、上勾拳，每击接触带短能量焰，对手受击逐级踉跄后仰。",
    "st_guard": "双方格斗距离对峙，双拳抬至下巴、肘夹紧、重心落前脚掌，小步弧线移动，紧盯中线，蓄势待发。",
    "st_jab": "踏入距离弹直前手直拳击向面部，拳沿水平线完全伸展，一瞬即收；对手头先转、肩随后偏离拳路。",
    "st_hook": "转髋转肩，后手摆拳横向弧线扫过下颌，拳擦过脸侧即脱离；对手下颌先转、头肩髋依次旋开，滑步卸力。",
    "st_uppercut": "沉身下蹲，垂直上勾拳从下巴下方钻入，屈膝拧身再爆发向上；拳穿过命中线即收，对手头部抬起、腿踉跄。",
    "st_elbow": "缠抱距离内转髋，贴身横肘扫过面颊，肘随躯干转过去再收回；对手头猛侧偏，上背塌陷。",
    "st_palm": "张开手掌向前推击胸肩，手臂伸展带锐髋推力，掌心按拍一拍即放；对手上身后仰、脚跟拖步让出空间。",
    "st_knee": "贴近距离，支撑脚扎稳，锐膝上顶腹肋，大腿 snap 抬起随即落下；对手身体独立前折，肘部下坠。",
    "st_flying_kick": "蹬地前跃腾空，双腿伸直飞踢，身体横移、后腿双臂平衡；脚一瞬接触即收落地恢复势，对手被击退失衡。",
    "st_roundhouse": "支撑脚转体，横向回旋踢划出大弧线扫向头肋，腿扫过命中线即复位抱架；对手下潜或侧倾，踢空或被前臂格挡。",
    "st_low_sweep": "沉身下蹲，低位扫腿横向扫过前脚踝腿，腿擦过支撑腿即收；对手踉跄跳步、手臂风车式恢复平衡。",
    "st_back_lean": "对手拳腿掠过时，躯干从腰际急后倾，收下巴移臂保平衡，来拳在胸前空气滑过；随即弹回抱架。",
    "st_side_slip": "屈膝沉身，躯干向一侧让开直线，来拳从肩上方掠过，重心低伏、头肩绕攻击同步移动；拳过后起身回势。",
    "gr_clinch": "冲入内侧，双臂紧抱对手上身/肩形成站立缠抱，胸贴胸、头贴近，双腿抢位，互相较劲、小步挪位。",
    "gr_parry": "抬前臂硬架来击，前臂以角度迎击来肢，把击偏到侧面而非正面硬吃；手臂在冲击下撑住，肩受震后复位。",
    "gr_throat_clamp": "绕到对手身后，前臂横锁喉颈，另一手扣腕收紧，身体后仰加杠杆；对手抓锁臂、扭步挣扎脱开，重心失衡。",
    "gr_leg_takedown": "低姿钻入，双臂抱住前腿，提起同时勾绊支撑腿；对手底座垮塌侧身重摔落地，进攻方贴住落入压制位。",
    "gr_ground_mount": "在倒地对手身上落入骑乘位，双膝分撑肋侧、重心前压；对手仰躺抬臂格挡、挺髋想逃，上位稳住姿态。",
    "gr_close_grapple": "一臂距离内双方手腕前臂互相把扣，争抢肘肩控制，环绕脚步找角度；手臂较劲、肩转、脚步绕圈，均未摔成。",
    "wp_iaido_thrust": "拔刀并在一个流畅动作里打出直线突刺，刀沿中线直逼胸口，柄与身一同前送；刀尖威胁一瞬即收刀，对手让开线位。",
    "wp_horizontal_slash": "刀沿宽大横弧从一侧扫到另一侧，肩髋随斩转，钢刃沿横扫线呼啸；对手后仰或下潜躲过低空，刀从头顶/身旁掠过带轻尾迹。",
    "wp_sword_qi_breach": "刀身贯入金光，释放月牙形金色剑气前斩，光弧斩碎路径上的石甲，碎屑火花外溅；对手举防，金浪砸上防线碎屑四散。",
    "wp_sword_barrage": "数十柄刀在身周成环旋转，随后向内/向前汇成剑雨齐射，各刃轨迹清晰；对手格挡或在飞铁间闪避，兵器钉入周围地面甲胄。",
    "wp_crescent_wave": "下挥刀身释放半透明月牙气刃，贴地滑向对手，月形光刃带冷光尾缘前掠；对手跃开，月牙在身后表面切出浅沟。",
    "wp_spear_volley": "成排长矛兵协同平刺向前，矛杆齐伸、枪尖成钢墙压上，冲锋波推进，脚步扬起尘土。",
    "wp_staff_clash": "双方棍/刀直接交击，兵器在中心锁定，互顶较劲，接触点火花四溅；双脚扎稳滑步，肌肉绷紧争夺位势。",
    "sp_energy_bolt": "掌心凝聚发光能量球，快速射出光弹直取对手，弹体带紧凑光尾；命中能量爆出光与冲击波，对手被掀向侧方。",
    "sp_purple_lightning": "噼啪紫电从伸出的手掌弧出，分叉电须扑向对手，紫电在受击表面爬动，光在身周频闪；对手弓身受电，肌肉抽搐。",
    "sp_fire_dragon": "咆哮火龙首由旋火聚成扑出，张口拖出缠火龙身，火形压向对手，热浪余烬在前翻涌；对手格挡或闪避，火形砸散成火球。",
    "sp_ice_blade": "凝聚冰刃打出冻结斩击，刃沿带霜晶棱、冷雾剥离；冰斩被格挡时崩碎霜屑；对手以对应反刃格挡，冰屑在两人间飞溅。",
    "sp_ice_dragon": "鳞甲霜雾凝成的蛇形巨龙盘绕战场，身躯螺旋缠绕，冰雾霜晶从身周飘落；冰龙展翼扫向对手，对手在滑溜冰面滑退。",
    "sp_water_burst": "一堵翻涌水墙从施法线向外推成宽浪，浪头白沫飞溅；水浪滚向对手砸上防线，侧向爆成大面积水雾。",
    "sp_dharma_apparition": "巨大半透明多臂法相虚影在身后/上方升起，数只灵臂同步结印持械，灵光光环笼罩；进攻方借虚影施压，灵臂镜像下压。",
    "sp_ring_aura_slash": "光环在身周向外爆成圆环，扩大成光刃扫过地面，光圆扫过周遭，在碎屑雾气中切出干净环迹；对手跃开让环从身下掠过。",
    "sp_golden_dragon_armor": "光化金龙缠绕周身，鳞爪凝成金色护甲壳，龙头停于肩侧，金光从轮廓倾泻；进攻方立于光防之内，来袭擦金壳弹开。",
    "sp_flame_spiral": "裹在旋转火柱中向前爆发，身体切开橙红螺旋火焰，余烬尾迹随突进线追向对手；螺旋火压砸上防线，热浪火花包裹命中。",
    "sp_spinning_flame_slash": "身体旋转释放圆弧火焰，旋成火刃向外扫出，火环绕施法者旋转卷向对手；火斩掠过，余烬散落在地。",
    "bf_army_charge": "密集人阵一同越过开阔地前涌，旗帜兵器随推进线扬起，脚步卷尘，个体汇成压上的正面，逼近敌阵。",
    "bf_aerial_leap": "长距离腾空跃出，身体在破地残骸间高弧掠过，衣发随风后扬，肢体伸展；下降受控，落地屈膝缓冲。",
    "bf_ground_rift": "冲击波贴地外扩，沿直线裂出锯齿地缝，板块翘起、碎屑坠入裂隙，缝中透出红热能量；附近人物沿缝被震得侧晃。",
    "bf_red_ribbon_dash": "长红绫/绸带随疾冲身后拖出流动红弧，绸带破空跟随突进，身体低姿横切向目标线，速度线与扬尘标出突进路径。",
    "bf_wall_of_fire": "连续火墙横贯战场向前滚动，整齐火峰在斗士前方推进，烟雾余烬升腾，热浪扭曲前方线；火线把退却方逼过焦土。",
    "bf_roll_recovery": "被击倒后收下巴侧滚受控翻滚，肩背吸收滚动，随即弹起回抱架；衣尘随旋转拖出，脚步落地站稳。",
    "cam_impact_frame": "命中瞬间画面硬停一拍，受击肢、飞屑、表情定格在动作中，接触点带 hit-stop 微震，锐利细节后恢复运动。",
    "cam_kill_strike": "决胜一击框为特写高光：终结击近身角度、接触慢放、命中点光/冲击波迸发，对手倒地反应留在画面；镜头微推命中点。",
    "cam_artistic": "打斗构图写意：逆光强剪影、人物周围留白、交换间姿态刻意停留，雾气轮廓光刻画身形；镜头先停在构图画面再进入下一击。",
    "cam_handheld_follow": "手持自然微晃跟随交换，侧步并贴近推进保持动作居中；身体移动中快速重新构图，镜头轻摇贴合节奏，纪实写实。",
    "cam_three_hit": "组合以三枚快速匹配剪辑讲述：宽侧角第一击、紧正面第二击、低特写命中第三击；每剪落在一击上，反应跨镜延续。",
    "cam_slowmo_ramp": "常速蓄势，命中瞬间短暂慢动作：接触延长、碎屑汗珠余烬悬停，随后弹回常速恢复；命中降速、收势提速，慢镜仅在终结拍。",
    "cam_beat_sync": "剪辑与打击精准卡在节拍/冲击脉冲上，每击、闪避、闪光对齐锐响，动作随提示 snap 到位；节奏拳路一致，无脱拍动作。",
    "fx_hit_feedback": "每记落击带清晰冲击读数：接触点短闪、压缩冲击波涟漪、受击方匹配身体反应；光焰仅在接触瞬间即消，拳肢在特效之上保持可读。",
    "fx_debris": "重击下石块、木屑、尘粒径向喷溅，碎屑在空中成弧落于击点周围；碎屑沿力向飞散，而非均匀漂浮，爆后受重力沉降。",
    "fx_ground_crack": "重落地/摔砸震裂地面：锯齿裂隙从命中点蛛网外扩，板块边缘翘起，缝中渗尘；破坏由接触中心向外随力道扩大。",
    "fx_continuity": "光迹、火带、护体光效全程形态色彩一致：同一火焰色相、粒子行为、光向从施法到飞行到命中保持，拍与拍之间无形态色彩跳变；特效与施法者/兵器物理连接并持续到消散。",
}

SOUND_EN = ("No dialogue. Short nonverbal exertion sounds: clipped breath bursts, compact effort "
            "grunts, sharp exhalations on impacts. Every landed strike has one distinct synchronized "
            "impact sound; missed swings carry only air sound. Hard footsteps, clothing fabric "
            "swishing, heavy breathing.")
SOUND_ZH = ("无对白。短促发力呼吸、紧凑闷哼、受击时短促呼气；每记命中配一次清晰同步冲击音，"
            "挥空仅配空气声；脚步、衣物摩擦、沉重呼吸。")


def parse_ff_js(text):
    cat_re = re.compile(r'id:\s*"(\w+)",\s*\n\s*name:\s*"([^"]+)",\s*\n\s*name_en:\s*"([^"]+)"')
    tpl_re = re.compile(
        r'id:\s*"([a-z_]+)",\s*\n\s*name:\s*"([^"]+)",\s*\n\s*cn:\s*"([^"]+)",\s*\n\s*tag:\s*"([^"]+)",'
        r'\s*\n\s*preview:\s*"([^"]+)",\s*\n\s*trigger:\s*"([^"]*)",\s*\n\s*prompt:\s*"((?:[^"\\]|\\.)*)"')
    events = []
    for m in cat_re.finditer(text):
        events.append((m.start(), "cat", m.group(1)))
    for m in tpl_re.finditer(text):
        events.append((m.start(), "tpl", m.group(1), m.group(2), m.group(3),
                       m.group(4), m.group(5), m.group(6), m.group(7)))
    events.sort(key=lambda e: e[0])
    current = None
    out = []
    for ev in events:
        if ev[1] == "cat":
            current = ev[2]
        else:
            _, _, tid, en, cn, tag, _prev, trigger, prompt = ev
            out.append({"cat": current, "id": tid, "name_en": en, "cn": cn,
                        "tag": tag, "trigger": trigger, "prompt": prompt})
    return out


def harvest_preambles():
    with io.open(COMBAT, encoding="utf-8") as f:
        data = json.load(f)
    ref = None
    for sub in data.get("subcategories", []):
        for t in sub.get("templates", []):
            if t.get("id") == "combat_sanda_vs_wingchun":
                ref = t
                break
        if ref:
            break
    en = ref["prompt"]
    zh = ref["prompt_zh"]
    en_pre = en[: en.index("subject_definitions:")].rstrip()
    zh_pre = zh[: zh.index("subject_definitions:")].rstrip()
    return en_pre, zh_pre


def build_prompt(tpl, en_pre, zh_pre):
    tag = tpl["tag"]
    summary_en = f'{tpl["name_en"]} — {tag}. A focused combat move from the BSAI fight pack; <Subject 1> attacks, <Subject 2> defends and reacts.'
    detailed_en = (f'{tpl["prompt"]}\nTrigger words: {tpl["trigger"]}')
    prompt_en = (
        f'{en_pre}\n\n'
        f'subject_definitions:\n'
        f'<Subject 1> is the attacking fighter in this move. Facial identity, hairstyle, body proportions and clothing stay consistent throughout. '
        f'<Subject 2> is the defending/opponent fighter; their appearance is not fixed and they serve as the reaction side.\n\n'
        f'summary: {summary_en}\n\n'
        f'retention_analysis: <Subject 1> (appears throughout): fully_preserved. <Subject 2> (appears throughout): consistently portrayed as the same opponent.\n\n'
        f'detailed_description: {detailed_en}\n\n'
        f'overall_soundscape: {SOUND_EN}\n\n'
        f'non_diegetic_music: N/A'
    )

    summary_zh = f'【{tpl["cn"]}】{tag}：{tpl["name_en"]}，BSAI 打斗招式包，<Subject 1> 进攻、<Subject 2> 防守反应。'
    zh_action = ZH_ACTION.get(tpl["id"], f'{tpl["cn"]}（{tag}）。')
    detailed_zh = f'{zh_action}\n触发词：{tpl["trigger"]}'
    prompt_zh = (
        f'{zh_pre}\n\n'
        f'subject_definitions:\n'
        f'<Subject 1> 为本招式的进攻方，面部身份、发型、体型与服装全程保持一致。<Subject 2> 为防守/对手方，外形不固定，作为受击反应方。\n\n'
        f'summary: {summary_zh}\n\n'
        f'retention_analysis: <Subject 1>（全程出现）：完整保留。<Subject 2>（全程出现）：始终保持同一对手形象。\n\n'
        f'detailed_description: {detailed_zh}\n\n'
        f'overall_soundscape: {SOUND_ZH}\n\n'
        f'non_diegetic_music: N/A'
    )
    return prompt_en, prompt_zh


def tags_for(tpl):
    zh = [x for x in tpl["tag"].split("·") if x]
    sub_zh = SUB_META[tpl["cat"]]["name"]
    tags_zh = list(dict.fromkeys(zh + [sub_zh, "打斗"]))[:6]
    words = [w for w in re.split(r"[^a-zA-Z]+", tpl["name_en"].lower()) if len(w) > 3]
    tags_en = list(dict.fromkeys(words + [SUB_META[tpl["cat"]]["name_en"].lower(), "fight"]))[:6]
    return tags_zh, tags_en


def make_record(tpl, en_pre, zh_pre):
    prompt_en, prompt_zh = build_prompt(tpl, en_pre, zh_pre)
    tags_zh, tags_en = tags_for(tpl)
    return {
        "id": tpl["id"],
        "name": f'打斗·{tpl["cn"]}',
        "name_en": tpl["name_en"],
        "description": f'{tpl["tag"]}｜{tpl["name_en"]}',
        "description_en": f'{tpl["tag"]} — {tpl["name_en"]}, from the BV188mgzJECA fight pack.',
        "description_zh": ZH_ACTION.get(tpl["id"], f'{tpl["cn"]}：{tpl["tag"]}。'),
        "preview": f'fight_{tpl["id"]}.png',
        "generation_mode": "Image to Video [Picture 3 optional scene]",
        "generation_mode_zh": "Image to Video (图生视频)【图3可选场景】",
        "duration": 6,
        "needs_image": True,
        "needs_video": False,
        "needs_audio": False,
        "tags": tags_zh,
        "tags_en": tags_en,
        "prompt": prompt_en,
        "prompt_zh": prompt_zh,
    }


def ensure_category(data):
    cats = data.setdefault("categories", [])
    cat = next((c for c in cats if c.get("id") == CAT_ID), None)
    if cat is None:
        cat = dict(CAT_META)
        cat["subcategories"] = []
        cats.append(cat)
    subs = cat.setdefault("subcategories", [])
    by_id = {}
    for sub in subs:
        by_id[sub["id"]] = sub
    return cat, by_id


def main():
    with io.open(FF_JS, encoding="utf-8") as f:
        templates = parse_ff_js(f.read())
    print("FF templates parsed:", len(templates))
    missing = [t["id"] for t in templates if t["id"] not in ZH_ACTION]
    if missing:
        raise SystemExit("missing ZH_ACTION for: " + ", ".join(missing))

    en_pre, zh_pre = harvest_preambles()
    records = {t["id"]: make_record(t, en_pre, zh_pre) for t in templates}

    for path, indent in ((BACKEND, 1), (WEB, 2)):
        with io.open(path, encoding="utf-8") as f:
            data = json.load(f)
        cat, subs = ensure_category(data)
        added = 0
        for tpl in templates:
            sub = subs.get(tpl["cat"])
            if sub is None:
                meta = SUB_META[tpl["cat"]]
                sub = {"id": tpl["cat"], "name": meta["name"], "name_en": meta["name_en"],
                       "templates": []}
                cat["subcategories"].append(sub)
                subs[tpl["cat"]] = sub
            existing = {x.get("id") for x in sub.get("templates", [])}
            if tpl["id"] in existing:
                continue
            sub.setdefault("templates", []).append(records[tpl["id"]])
            added += 1
        with io.open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, ensure_ascii=False, indent=indent)
            f.write("\n")
        total = sum(len(s["templates"]) for c in data["categories"] for s in c["subcategories"])
        print("%s: added %d, total %d" % (os.path.basename(path), added, total))

    # Copy preview cards (already carry the BSAI logo).
    os.makedirs(PREV_DST, exist_ok=True)
    copied = 0
    for tpl in templates:
        src = os.path.join(FF_PREV, f'fight_{tpl["id"]}.png')
        dst = os.path.join(PREV_DST, f'fight_{tpl["id"]}.png')
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.copy2(src, dst)
            copied += 1
    print("preview cards copied:", copied)
    print("done. Then: python tools/split_templates.py")


if __name__ == "__main__":
    main()
