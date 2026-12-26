#!/usr/bin/env python3
"""Add the 10 official MiniMax-H3 VFX effect templates from the Bilibili video
BV1YWS3zFEzG ("MiniMax-H3 官方特效文本嵌入文件").

Effects covered: 爆炸 / 花开 / 子弹时间 / 暗黑魔法 / 火焰吐息 / 四季更替 / 亲吻环绕 /
螺旋上升 / 风暴魔法 / 楚门的世界.

Two source-of-truth datasets stay in sync:
  - templates/prompt_templates.json      (backend node, BSAI_H3_PromptTemplate)
  - web/templates_data.json              (single source for the web browser)

After running this script, regenerate the lazy-loaded web layers with:
    python tools/split_templates.py

Both JSON files are loaded and re-serialized, so malformed data aborts early.
"""

import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BACKEND = os.path.join(ROOT, "templates", "prompt_templates.json")
WEB = os.path.join(ROOT, "web", "templates_data.json")

CAT_ID = "vfx_official"
SUB_ID = "official_all"

CAT_META = {
    "id": CAT_ID,
    "name": "官方特效大片 | Official VFX Effects",
    "name_en": "Official VFX Blockbuster Effects",
    "description": "源自 MiniMax-H3 官方特效文本嵌入的 10 大大片质感特效：爆炸、花开、子弹时间、暗黑魔法、火焰吐息、四季更替、亲吻环绕、螺旋上升、风暴魔法、楚门的世界。三段式标准 H3 格式，纯文生视频即可出片。",
    "icon": "💥",
}
SUB_META = {
    "id": SUB_ID,
    "name": "官方特效合集",
    "name_en": "Official Effects Collection",
    "description": "10 个官方特效模板合集，纯文生视频（图1/场景图可选参考）",
}


def tpl(eid, name, name_en, desc, desc_en, desc_zh, preview, duration,
        tags, tags_en, prompt, prompt_zh):
    return {
        "id": eid,
        "name": name,
        "name_en": name_en,
        "description": desc,
        "description_en": desc_en,
        "description_zh": desc_zh,
        "preview": eid + ".png",
        "generation_mode": "Text to Video",
        "generation_mode_zh": "Text to Video (文生视频)",
        "duration": duration,
        "needs_image": False,
        "needs_video": False,
        "needs_audio": False,
        "tags": tags,
        "tags_en": tags_en,
        "prompt": prompt,
        "prompt_zh": prompt_zh,
    }


def desc(en, zh):
    return en, zh


TEMPLATES = [
    tpl(
        "vfx_official_explosion", "官方特效·爆炸", "Official VFX: Explosion",
        "剧烈爆炸冲击波爆发，火光碎片与烟尘腾空而起，慢动作强化大片质感",
        "A violent explosion erupts: shockwave, fireball, debris and smoke blast outward, slow-motion for blockbuster impact",
        "单瞬间爆炸特效展示：慢动作冲击波、火球与飞散碎片，电影级高对比火光。",
        "vfx_official_explosion.webp", 6,
        ["爆炸", "冲击波", "火焰", "碎片", "大片", "慢动作"],
        ["explosion", "shockwave", "fireball", "debris", "blockbuster", "slow motion"],
        "integrated_multimodal_description: [Shot 1] [0-1.5s] A cinematic wide shot, the scene sits steady in balanced light, a dramatic focal point centered in frame. [Shot 2] [1.5-4.5s] A powerful explosion erupts at the focal point: a blinding white-orange fireball expands rapidly, a ring-shaped shockwave ripples outward through the air, glowing fragments and scorched debris blast in every direction, thick roiling smoke and sparks billowing up; the action is rendered in elegant slow motion, each ember and shard clearly traced, high-contrast firelight lighting the frame. [Shot 3] [4.5-6s] The fireball rolls and contracts, embers and debris drift down through the smoke, the camera holds a stabilized low-angle push-in toward the fading blast. The frame stays stable, no flicker, no extra limbs or distortion.\n\noverall_soundscape: Deep detonation boom, layered whoosh of the shockwave, crackling fire and snapping embers, debris clattering and falling, low rumbling hot wind. No dialogue.\n\nnon_diegetic_music: Epic blockbuster orchestral hit, heavy taiko percussion and rising brass, climaxing on the explosion, then resolving into a low sustained drone.",
        "integrated_multimodal_description: [镜头1] [0-1.5s] 电影级广角全景，场景在均衡光线中稳定呈现，戏剧化焦点居中。[镜头2] [1.5-4.5s] 焦点处猛烈爆炸：白橙色耀眼火球迅速膨胀，环形冲击波向四周空气扩散，发光碎片与焦黑碎屑向四面飞散，翻涌浓烟与火星升腾；动作以优雅慢动作呈现，每颗火星与碎片轨迹清晰，高对比火光照亮画面。[镜头3] [4.5-6s] 火球翻滚收缩，火星与碎屑在烟尘中飘落，镜头以稳定低角度缓推逼近渐弱的爆点。画面稳定，无闪烁，无多余肢体或畸变。\n\noverall_soundscape: 深沉爆炸声、冲击波分层呼啸、火焰噼啪与火星爆裂、碎屑滚落碰撞、低沉灼热风声。无对白。\n\nnon_diegetic_music: 史诗大片管弦重击，厚重太鼓打击乐与攀升铜管，在爆炸瞬间推向高潮，随后回落为低沉持续音。",
    ),
    tpl(
        "vfx_official_bloom", "官方特效·花开绽放", "Official VFX: Bloom Blossom",
        "花苞逐层绽放，花瓣舒展翻飞，光粒子沿花径流转，唯美大片级生长特效",
        "A flower blooms layer by layer, petals unfurling and fluttering, light particles flowing along the stem, an elegant blockbuster growth effect",
        "唯美花开特效展示：花瓣逐层舒展、光粒子沿花径升腾，柔和电影逆光。",
        "vfx_official_bloom.webp", 6,
        ["花开", "绽放", "花瓣", "生长", "唯美", "粒子"],
        ["bloom", "blossom", "petals", "growth", "elegant", "particles"],
        "integrated_multimodal_description: [Shot 1] [0-1.5s] Close cinematic shot of a tight closed bud, soft morning light, gentle shallow depth of field, a few dew drops on the petals. [Shot 2] [1.5-4.5s] The bud begins to open: outer petals peel outward in sequence, inner petals unfolding one layer after another, thin petals trembling and drifting in a soft breeze; golden light particles rise along the stem and swirl around the opening bloom, the flower rotating slowly toward the light as it fully opens. [Shot 3] [4.5-6s] The fully opened flower sways gently, loose petals float off and drift through the air, the camera slowly orbits the bloom while soft light particles keep drifting. The frame stays stable, no flicker, no distortion.\n\noverall_soundscape: Soft airy rustle of opening petals, gentle breeze, faint shimmering chime as light particles flow, light studio-room ambience. No dialogue.\n\nnon_diegetic_music: Delicate music-box and harp arpeggio with warm strings, rising softly as the flower blooms, ending on a gentle sustaining chord.",
        "integrated_multimodal_description: [镜头1] [0-1.5s] 花苞特写，柔和晨光，浅景深，花瓣上带几颗露珠。[镜头2] [1.5-4.5s] 花苞开始绽开：外层花瓣依次向外舒展，内层花瓣一层接一层展开，薄花瓣在微风中轻颤飘摆；金色光粒子沿花茎升腾，环绕绽放中的花朵盘旋，花朵朝向光线缓缓旋转至完全盛开。[镜头3] [4.5-6s] 完全绽放的花朵轻摇，零星花瓣脱离并在空中飘远，镜头环绕花朵缓缓移动，柔光粒子持续漂浮。画面稳定，无闪烁，无畸变。\n\noverall_soundscape: 花瓣舒展的轻柔沙沙声、微风、光粒子流动时的细碎风铃轻响、轻量室内环境音。无对白。\n\nnon_diegetic_music: 精致八音盒与竖琴琶音配温暖弦乐，随花开轻柔上扬，收束于柔和持续和弦。",
    ),
    tpl(
        "vfx_official_bullet_time", "官方特效·子弹时间", "Official VFX: Bullet Time",
        "角色在高速动作瞬间定格，镜头 360° 环绕，子弹/气流缓缓飞过，经典黑客帝国式慢镜",
        "The character freezes at the peak of a high-speed action while the camera orbits 360°, bullets and air currents drifting slowly past — a classic Matrix-style slow-motion bullet time",
        "经典子弹时间动作特效：定格动态姿势、360°环绕、子弹与火花缓速飞过，超慢动作。",
        "vfx_official_bullet_time.webp", 8,
        ["子弹时间", "慢动作", "环绕运镜", "定格", "动作", "大片"],
        ["bullet time", "slow motion", "orbit camera", "frozen frame", "action", "blockbuster"],
        "integrated_multimodal_description: [Shot 1] [0-1.5s] A cinematic action scene, the character captured mid-motion in a dynamic stance, balanced key light and a clean cinematic background. [Shot 2] [1.5-6.5s] The motion freezes at its peak: the character holds the frozen dynamic pose mid-air, hair and clothing suspended in place, while the camera performs a smooth 360° orbit around the character; one or more bullets (or fast-moving air currents and sparks) drift slowly past the character through the air, their trajectories clearly visible, everything rendered in ultra-slow motion with crisp motion detail. [Shot 3] [6.5-8s] The camera settles on the orbit, the frozen pose held, a last spark drifting past, then a subtle breath of motion resumes. The frame stays stable, no flicker, no extra limbs or distortion.\n\noverall_soundscape: Time-stretched deep whoosh around the frozen pose, faint ringing of passing bullets, suspended low air tone, distant suppressed impact echoes. No dialogue.\n\nnon_diegetic_music: Tense suspenseful score, pulsing low strings and a sparse clock-like pulse, widening into a cinematic swell during the orbit.",
        "integrated_multimodal_description: [镜头1] [0-1.5s] 电影级动作场景，人物在动态姿态中被捕捉，主光均衡，背景干净具电影感。[镜头2] [1.5-6.5s] 动作在顶点瞬间定格：人物在空中保持冻结的动态姿势，头发与衣物悬停，镜头围绕人物完成平滑 360° 环绕；一发或多发子弹（或高速气流与火花）在空中缓速飘过人物身旁，轨迹清晰可见，全部以超慢动作呈现，运动细节锐利。[镜头3] [6.5-8s] 镜头在环绕中收定，定格姿势保持，最后一颗火花飘过，随后恢复一丝轻微运动。画面稳定，无闪烁，无多余肢体或畸变。\n\noverall_soundscape: 定格姿势周围被时间拉长的深沉呼啸、子弹掠过的微弱锐鸣、悬浮低沉空气音、远处压抑的撞击回声。无对白。\n\nnon_diegetic_music: 紧张悬疑配乐，低频弦乐脉动与稀疏钟摆式节拍，环绕时扩展为电影级渐强。",
    ),
    tpl(
        "vfx_official_dark_magic", "官方特效·暗黑魔法", "Official VFX: Dark Magic",
        "暗黑法师掌心跳动紫黑能量，黑雾与暗影符文盘旋升腾，邪魅大片级魔法特效",
        "A dark sorcerer channels pulsing violet-black energy from the palm, black mist and shadow runes spiraling upward, an ominous blockbuster magic effect",
        "暗黑魔法特效展示：掌心凝聚紫黑能量、黑雾与暗影符文盘旋升腾，冷轮廓光电影阴影。",
        "vfx_official_dark_magic.webp", 8,
        ["暗黑魔法", "魔法", "黑雾", "符文", "紫黑能量", "奇幻"],
        ["dark magic", "magic", "black mist", "runes", "violet-black energy", "fantasy"],
        "integrated_multimodal_description: [Shot 1] [0-1.5s] Dim cinematic setting, a dark-robed sorcerer standing centered, low cold rim light, mist hanging near the ground, shadows pooling in the background. [Shot 2] [1.5-6s] The sorcerer raises one palm: a ball of pulsing violet-black energy condenses above the hand, dark tendrils and black mist twisting and swirling outward; glowing shadow runes spiral upward around the figure, the energy core beating like a heart, faint purple light washing across the face and robe; black fog coils around the arms and shoulders, the camera slowly pushing in on the palm. [Shot 3] [6-8s] The dark energy flares briefly brighter, runes and mist rising together, then condensing back into the palm; the sorcerer holds the ominous glowing stance. The frame stays stable, no flicker, no extra limbs or distortion.\n\noverall_soundscape: Deep demonic resonance, low whoosh of swirling black mist, faint crackling hum of dark energy, whispered shadow rustle, cavernous reverb. No dialogue.\n\nnon_diegetic_music: Ominous dark-fantasy score, deep taiko drums and a low menacing choir, slow and heavy, swelling as the dark energy flares.",
        "integrated_multimodal_description: [镜头1] [0-1.5s] 昏暗电影场景，黑袍法师居中站立，低冷轮廓光，地面薄雾缭绕，背景阴影聚集。[镜头2] [1.5-6s] 法师抬起一只手掌：一团跳动的紫黑能量在掌心上方凝聚，暗色触须与黑雾翻卷外旋；发光暗影符文绕着人物盘旋升腾，能量核心如心跳般搏动，微弱紫光扫过面部与长袍；黑雾缠绕手臂与肩部，镜头缓缓推近手掌。[镜头3] [6-8s] 暗黑能量短暂炽亮，符文与黑雾一同升腾，随后收回掌心；法师保持邪魅发光姿态。画面稳定，无闪烁，无多余肢体或畸变。\n\noverall_soundscape: 深沉恶魔共鸣、黑雾盘旋低沉呼啸、暗黑能量微弱噼啪嗡鸣、暗影低语沙沙声、洞穴混响。无对白。\n\nnon_diegetic_music: 不祥暗黑奇幻配乐，低沉太鼓与压迫感低吟合唱，缓慢沉重，随暗黑能量炽亮渐强。",
    ),
    tpl(
        "vfx_official_flame_breath", "官方特效·火焰吐息", "Official VFX: Flame Breath",
        "巨龙/角色张口喷出一道炽烈火柱，焰舌翻卷扫过画面，火星与浓烟飞溅，史诗级火焰特效",
        "A dragon or character unleashes a searing jet of flame from the mouth, tongues of fire sweeping across the frame, sparks and thick smoke flying, an epic fire effect",
        "火焰吐息特效展示：炽烈火柱扫过画面、焰舌翻卷，火星浓烟飞溅，高对比逆光火光。",
        "vfx_official_flame_breath.webp", 6,
        ["火焰吐息", "火龙", "火焰", "焰柱", "火星", "史诗"],
        ["flame breath", "dragon", "fire", "fire jet", "sparks", "epic"],
        "integrated_multimodal_description: [Shot 1] [0-1.5s] Dark smoky environment, a dragon-headed or fire-breathing figure centered, backlit, glowing embers drifting in the air, high-contrast firelight building in front of the mouth. [Shot 2] [1.5-4.5s] The figure opens its jaws and exhales a fierce jet of flame: a searing orange-white fire column shoots forward, tongues of fire curling and sweeping across the frame, sparks and burning embers scattering outward with every beat, thick smoke rolling behind the flame; the firelight flickers intensely across the scales or face. [Shot 3] [4.5-6s] The flame breath tapers and dies down, embers and smoke lingering in the air, the camera holding a stabilized low angle facing the fading fire. The frame stays stable, no flicker, no extra limbs or distortion.\n\noverall_soundscape: Roaring ignition whoosh, crackling fire and snapping embers, low hot wind, sparks hissing as they drift, heavy burning rumble. No dialogue.\n\nnon_diegetic_music: Intense epic orchestral build, driving taiko drums and rising brass, climaxing on the fire breath and ending on a heavy fire-hit.",
        "integrated_multimodal_description: [镜头1] [0-1.5s] 昏暗烟熏环境，龙首或喷火角色居中，逆光，空气中漂浮余烬，嘴前高对比火光渐起。[镜头2] [1.5-4.5s] 角色张口喷出凶猛焰柱：橙白色炽烈火柱向前射出，焰舌翻卷扫过画面，火星与燃烧余烬随节拍向外飞溅，火焰后方浓烟翻滚；火光在鳞片或面部剧烈闪动。[镜头3] [4.5-6s] 火焰吐息减弱消散，火星与烟雾在空气中滞留，镜头以稳定低角度朝向渐弱火焰。画面稳定，无闪烁，无多余肢体或畸变。\n\noverall_soundscape: 轰鸣点火呼啸、火焰噼啪与火星爆裂、低沉热风、火星飘过嘶嘶声、沉重燃烧轰鸣。无对白。\n\nnon_diegetic_music: 紧张史诗管弦渐强，驱动性太鼓与攀升铜管，在吐火瞬间推向高潮，收束于沉重火焰重击。",
    ),
    tpl(
        "vfx_official_four_seasons", "官方特效·四季更替", "Official VFX: Four Seasons",
        "同一画面在春绿、夏盛、秋金、冬雪之间无缝流转，季节色彩与落叶飘雪延时切换",
        "The same scene transitions seamlessly between spring green, summer lushness, autumn gold and winter snow, seasonal colors, falling leaves and snow drifting in a time-lapse handoff",
        "四季更替延时特效：同一固定画面流转春→夏→秋→冬，色彩与植被无缝过渡，落叶飘雪。",
        "vfx_official_four_seasons.webp", 8,
        ["四季更替", "延时", "季节", "春", "秋", "冬雪"],
        ["four seasons", "time-lapse", "seasons", "spring", "autumn", "winter snow"],
        "integrated_multimodal_description: [Shot 1] [0-2s] The same fixed landscape, opening in spring: fresh green leaves and blossoms, soft warm light, gentle breeze through the branches. [Shot 2] [2-4s] It shifts into lush summer: foliage deepens into rich saturated green, sunlight brightens and intensifies, leaves dense and shimmering in the heat. [Shot 3] [4-6s] It transitions to autumn: leaves turn amber and gold, leaves detach and swirl down through the air, warm golden-hour light covers the ground. [Shot 4] [6-8s] It turns to winter: branches bare, a soft blanket of snow settling on the ground and limbs, snowflakes drifting down through a cold blue-grey sky, breath visible in the chill. The camera never moves, the framing and layout stay identical across every season; the frame stays stable, no flicker, no distortion.\n\noverall_soundscape: Seasonal ambient handoff: spring birdsong and breeze, summer cicadas and warm wind, autumn dry rustle of falling leaves, winter quiet air and soft wind over snow. No dialogue.\n\nnon_diegetic_music: A gentle four-movement pastoral piece, soft piano and strings changing color with each season, flowing continuously from spring to winter.",
        "integrated_multimodal_description: [镜头1] [0-2s] 同一固定风景，开篇为春：嫩绿新叶与花朵，柔和暖光，枝条间微风轻拂。[镜头2] [2-4s] 转入繁茂盛夏：叶色加深为浓郁饱和绿，阳光变亮增强，枝叶在热浪中浓密闪光。[镜头3] [4-6s] 过渡到秋：叶片转为琥珀与金色，落叶脱离并在空中旋转飘下，温暖黄金时刻光线覆盖地面。[镜头4] [6-8s] 转为冬：枝条光秃，地面与枝桠覆盖一层薄雪，雪花在冷灰蓝天空中飘落，寒气中可见呼吸。镜头全程不动，构图与布局在每个季节完全一致；画面稳定，无闪烁，无畸变。\n\noverall_soundscape: 季节环境音交接：春鸟鸣与微风、夏蝉鸣与暖风、秋落叶干燥沙沙声、冬宁静空气与雪上轻风。无对白。\n\nnon_diegetic_music: 轻柔四乐章田园曲，柔和钢琴与弦乐随季节变换色彩，从春连续流淌至冬。",
    ),
    tpl(
        "vfx_official_kiss_orbit", "官方特效·亲吻环绕", "Official VFX: Kiss Orbit",
        "一对恋人在中心相拥亲吻，镜头环绕飞行，爱心粒子与柔光在两人周围盘旋，浪漫大片特效",
        "A couple embrace and kiss at the center while the camera orbits around them, heart particles and soft light circling the pair, a romantic blockbuster effect",
        "浪漫亲吻环绕特效：恋人中心相拥亲吻、360°环绕，爱心粒子与柔光盘旋周身，温暖电影光晕。",
        "vfx_official_kiss_orbit.webp", 8,
        ["亲吻", "环绕", "浪漫", "爱心粒子", "情侣", "柔光"],
        ["kiss", "orbit", "romantic", "heart particles", "couple", "soft light"],
        "integrated_multimodal_description: [Shot 1] [0-1.5s] Romantic cinematic setting, a couple standing face to face at the center, warm soft key light, a gentle blurred backdrop with a few floating bokeh lights. [Shot 2] [1.5-6.5s] The couple leans in, embraces and kisses, the camera executing a smooth 360° orbit around the pair; glowing heart-shaped particles and soft warm light motes swirl in a ring around them, drifting gently with the orbit, a soft halo of light wrapping the two figures. [Shot 3] [6.5-8s] The orbit settles behind a three-quarter view, the couple still holding the kiss, last heart particles floating around them, the light staying soft and warm. The frame stays stable, no flicker, no extra limbs or distortion.\n\noverall_soundscape: Soft warm breeze, gentle fabric rustle as they embrace, faint shimmering chime on the heart particles, quiet romantic room tone. No dialogue.\n\nnon_diegetic_music: Sweeping romantic strings and piano, tender and warm, rising softly during the orbit and resolving on a gentle sustaining chord.",
        "integrated_multimodal_description: [镜头1] [0-1.5s] 浪漫电影场景，一对恋人面对面居中站立，温暖柔和主光，柔和虚化背景带几颗漂浮光斑。[镜头2] [1.5-6.5s] 恋人相拥亲吻，镜头围绕两人完成平滑 360° 环绕；发光心形粒子与温暖柔光光点成环盘旋周身，随环绕缓缓漂浮，柔和光晕包裹两人。[镜头3] [6.5-8s] 环绕收定至四分之三侧后景，两人仍保持亲吻，最后几颗爱心粒子在身旁漂浮，光线保持柔和温暖。画面稳定，无闪烁，无多余肢体或畸变。\n\noverall_soundscape: 温暖微风、相拥时轻柔衣物摩擦声、爱心粒子细碎风铃轻响、安静浪漫室内音。无对白。\n\nnon_diegetic_music: 舒展浪漫弦乐与钢琴，温柔温暖，环绕时轻柔上扬，收束于柔和持续和弦。",
    ),
    tpl(
        "vfx_official_spiral_rise", "官方特效·螺旋上升", "Official VFX: Spiral Ascension",
        "角色/光体沿螺旋轨迹盘旋升空，光带与粒子呈螺旋上升，仰拍大片级升腾特效",
        "A character or light form spirals upward along a helical trajectory, light ribbons and particles rising in a spiral, an upward-surging low-angle blockbuster effect",
        "螺旋上升升腾特效：沿螺旋轨迹盘旋升空、光带粒子缠绕上升，仰拍跟随上摇，发光升腾。",
        "vfx_official_spiral_rise.webp", 8,
        ["螺旋上升", "升腾", "螺旋", "光带", "仰拍", "粒子"],
        ["spiral ascension", "ascension", "helix", "light ribbons", "low angle", "particles"],
        "integrated_multimodal_description: [Shot 1] [0-1.5s] Low-angle cinematic shot, the figure or glowing light form centered on the ground, dark backdrop with faint light motes rising around. [Shot 2] [1.5-6s] The figure lifts off and spirals upward along a helical path: flowing ribbons of light and glowing particles coil in a rising spiral around the body, the figure turning slowly as it climbs, the camera tilting up and following the ascent; trails of light wind upward into the air. [Shot 3] [6-8s] The spiral continues rising toward the top of frame, the light ribbons and particles dispersing softly upward, the figure hovering with a steady upward glow. The frame stays stable, no flicker, no extra limbs or distortion.\n\noverall_soundscape: Rising airy whoosh lifting with the ascent, shimmering particle chimes, low sustained energy drone, faint wind spiraling upward. No dialogue.\n\nnon_diegetic_music: Uplifting cinematic score, building strings and piano arpeggios rising with the spiral, climaxing on a bright sustained chord as the figure ascends.",
        "integrated_multimodal_description: [镜头1] [0-1.5s] 低角度电影镜头，人物或发光光体在地面居中，暗色背景，周围微光粒子升腾。[镜头2] [1.5-6s] 人物离地，沿螺旋轨迹盘旋升空：流动光带与发光粒子在身体周围缠绕成上升螺旋，攀升中缓慢旋转，镜头上摇跟随；光迹向空中盘绕上升。[镜头3] [6-8s] 螺旋继续向画面顶部升起，光带与粒子向上轻柔散开，人物悬停，保持稳定向上发光。画面稳定，无闪烁，无多余肢体或畸变。\n\noverall_soundscape: 随升腾上扬的空气呼啸、粒子闪烁风铃、低沉持续能量嗡鸣、微弱盘旋上升的风。无对白。\n\nnon_diegetic_music: 上扬电影配乐，渐强弦乐与钢琴琶音随螺旋上升，在人物飞升时推向明亮持续和弦。",
    ),
    tpl(
        "vfx_official_storm_magic", "官方特效·风暴魔法", "Official VFX: Storm Magic",
        "法师头顶乌云汇聚、雷电盘旋，狂风卷起碎屑与气流，乌云与闪电环绕周身，史诗风暴特效",
        "A sorcerer gathers dark storm clouds overhead, lightning spiraling, gale winds lifting debris and air currents, clouds and lightning circling the figure, an epic storm effect",
        "风暴魔法特效展示：头顶乌云汇聚盘旋、闪电环绕，狂风卷起碎屑气流，云雨雷电周身环绕。",
        "vfx_official_storm_magic.webp", 8,
        ["风暴魔法", "风暴", "雷电", "乌云", "狂风", "史诗"],
        ["storm magic", "storm", "lightning", "dark clouds", "gale wind", "epic"],
        "integrated_multimodal_description: [Shot 1] [0-1.5s] Brooding cinematic setting, the sorcerer standing centered under an overcast sky, cold wind already stirring, dark clouds massing on the horizon. [Shot 2] [1.5-6s] Dark storm clouds swirl and gather directly above the figure, a vortex of cloud and shadow rotating overhead; lightning bolts flicker and spiral around the silhouette, gale-force winds lifting leaves, dust and debris in circling currents, the robe and hair whipped by the storm; rain begins to slant through the flashes, the camera slowly pushing in on the figure. [Shot 3] [6-8s] The storm peaks, a ring of lightning around the sorcerer, clouds and wind coiling together, then the energy holds in a charged hovering stance. The frame stays stable, no flicker, no extra limbs or distortion.\n\noverall_soundscape: Roaring gale wind, distant rolling thunder, crackling lightning discharges, debris and leaves whipping through the air, low storm rumble. No dialogue.\n\nnon_diegetic_music: Epic storm-orchestral score, heavy drums and stormy brass, rising through the wind and lightning, climaxing on a thunderous hit.",
        "integrated_multimodal_description: [镜头1] [0-1.5s] 阴沉电影场景，法师在阴云天空下居中站立，冷风已起，地平线乌云汇聚。[镜头2] [1.5-6s] 暗黑暴风云在人物头顶盘旋汇聚，云与暗影涡旋在头顶旋转；闪电在轮廓周围闪烁盘旋，狂风将落叶、尘土与碎屑卷起成回旋气流，长袍与头发被风暴扬起；雨丝在闪光中斜落，镜头缓缓推近人物。[镜头3] [6-8s] 风暴达到顶点，一道闪电环绕法师周身，乌云与风一同盘旋，能量保持蓄势悬停姿态。画面稳定，无闪烁，无多余肢体或畸变。\n\noverall_soundscape: 狂风呼啸、远处滚滚雷声、闪电噼啪放电、碎屑落叶在空中抽响、低沉风暴轰鸣。无对白。\n\nnon_diegetic_music: 史诗风暴管弦，厚重鼓点与风暴铜管，随风雨雷电攀升，在雷鸣重击处推向高潮。",
    ),
    tpl(
        "vfx_official_truman_world", "官方特效·楚门的世界", "Official VFX: Truman Show World",
        "角色行走中世界边界显露：天空/布景出现接缝与镜头光，舞台幕布与探照灯从画面边缘拉开，戏中戏大片特效",
        "As the character walks, the edges of the world reveal themselves: seams and lens glints appear in the sky/backdrop, stage curtains and spotlights pull back from the frame edges — a behind-the-scenes 'show within a show' blockbuster effect",
        "楚门的世界揭幕特效：行走布景显露天空接缝与镜头光，舞台幕布与探照灯从边缘拉开，露出幕后。",
        "vfx_official_truman_world.webp", 8,
        ["楚门的世界", "戏中戏", "布景", "幕布", "镜头光", "超现实"],
        ["Truman Show", "show within a show", "backdrop", "curtains", "lens glint", "surreal"],
        "integrated_multimodal_description: [Shot 1] [0-2s] A bright overly tidy cinematic set, the character walking forward down a familiar street, flat even lighting, everything slightly staged and artificial. [Shot 2] [2-6s] The character pauses and looks around: a faint seam appears in the sky and backdrop, lens-shaped light glints crawl along the edge of the frame; from the sides, large stage curtains begin to part and pull back, revealing a dark studio space behind, bright spotlight beams swing in from the edges; the set's painted backdrop edges show where it meets the real stage. [Shot 3] [6-8s] The curtains open wider, the character stands in the half-revealed boundary between the set and the backstage, spotlight beams crossing overhead, a final seam line visible running across the frame. The frame stays stable, no flicker, no extra limbs or distortion.\n\noverall_soundscape: Bright theatrical room tone, faint curtain-slide rustle, stage spotlight mechanical hum, an audible whir as the backdrop seam opens, gentle audience-room ambience. No dialogue.\n\nnon_diegetic_music: Playful yet uncanny show-tune score, glockenspiel and light strings, gently rising as the set reveals itself, ending on a spotlight fanfare.",
        "integrated_multimodal_description: [镜头1] [0-2s] 明亮过度整洁的电影布景，人物沿熟悉街道向前走，光线平匀，一切略带布景人造感。[镜头2] [2-6s] 人物停下环顾：天空与布景出现一道细缝，镜头状高光沿画面边缘爬过；两侧巨大幕布开始分开后拉，露出后方黑暗演播空间，明亮探照灯光束从边缘扫入；彩绘布景边缘显露与真实舞台的交界。[镜头3] [6-8s] 幕布进一步拉开，人物站在布景与幕后之间半显露的边界处，光束在头顶交错，画面上可见一道贯穿的接缝线。画面稳定，无闪烁，无多余肢体或畸变。\n\noverall_soundscape: 明亮剧场室内音、幕布滑动轻响、舞台探照灯机械嗡鸣、布景接缝展开时可闻的转动声、轻柔观众厅环境音。无对白。\n\nnon_diegetic_music: 俏皮又略带诡异的歌舞秀配乐，钟琴与轻弦乐，随布景显露轻柔上扬，收束于探照灯号角。",
    ),
]


def load(path):
    with io.open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, data, indent):
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)
        f.write("\n")


def ensure_category(data):
    cats = data.setdefault("categories", [])
    cat = next((c for c in cats if c.get("id") == CAT_ID), None)
    if cat is None:
        cat = dict(CAT_META)
        cat["subcategories"] = []
        cats.append(cat)
    sub = next((s for s in cat.get("subcategories", []) if s.get("id") == SUB_ID), None)
    if sub is None:
        sub = dict(SUB_META)
        sub["templates"] = []
        cat.setdefault("subcategories", []).append(sub)
    return cat, sub


def main():
    backend = load(BACKEND)
    web = load(WEB)

    for data, label in ((backend, "backend"), (web, "web")):
        cat, sub = ensure_category(data)
        existing = {t.get("id") for t in sub.get("templates", [])}
        added = 0
        for t in TEMPLATES:
            if t["id"] in existing:
                continue
            sub.setdefault("templates", []).append(t)
            added += 1
        print("%s: category %s, templates %d (added %d)"
              % (label, CAT_ID, len(sub["templates"]), added))

    save(BACKEND, backend, 1)
    save(WEB, web, 2)

    total = sum(len(s["templates"]) for c in web["categories"] for s in c["subcategories"])
    print("web total templates: %d" % total)
    print("done. Now regenerate layers: python tools/split_templates.py")


if __name__ == "__main__":
    main()
