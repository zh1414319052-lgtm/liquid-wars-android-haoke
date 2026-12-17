# SPDX-License-Identifier: GPL-3.0-or-later
# Shared bilingual data, palettes, map/item/gene tables and commercial-font UI theme.
# Font: Noto Sans SC Variable Font (SIL OFL 1.1, commercial-free).
class_name GameData
extends RefCounted

const APP_VERSION := "2.16"
const APP_VERSION_CODE := 89
const SOFTWARE_ID := "f2a585b84fbf5b85"
const APPLICATION_ID := "com.xenris.liquidwarsos.haoke"
const HAOKE_HOME_URL := "https://haoke.org"
const HAOKE_DETAIL_URL := "https://www.haoke.org/software/f2a585b84fbf5b85?platform=windows"
const PORT_TCP := 51055
const PORT_UDP_DISCOVERY := 51056
const LAN_VERSION_CODE := 33

const FLAG_KING := 1 << 0
const FLAG_TERRAIN_STORM := 1 << 1
const FLAG_GENE := 1 << 2
const FLAG_FOG := 1 << 3
const FLAG_SANDBOX := 1 << 4
const FLAG_NO_ITEMS := 1 << 5
const FLAG_BALANCED_ITEMS := 1 << 6
const FLAG_ENDGAME_FAIR := 1 << 7
const TELEMETRY_MAGIC := 0x4c575432

const DEFAULT_CLASSIC_FLAGS := FLAG_KING | FLAG_GENE
const DEFAULT_EXPEDITION_FLAGS := FLAG_KING | FLAG_TERRAIN_STORM | FLAG_GENE | FLAG_FOG

const TEAM_COLORS: Array[Color] = [
	Color(0.24, 0.88, 0.42), # 0 Green
	Color(0.24, 0.62, 0.98), # 1 Blue
	Color(0.95, 0.30, 0.28), # 2 Red
	Color(0.93, 0.95, 0.97), # 3 White
	Color(0.98, 0.84, 0.24), # 4 Yellow
	Color(0.76, 0.38, 0.96), # 5 Purple
	Color(0.22, 0.88, 0.86), # 6 Cyan (3D)
	Color(0.98, 0.56, 0.20), # 7 Orange (3D)
	Color(0.96, 0.48, 0.74), # 8 Pink (3D)
	Color(0.68, 0.92, 0.30), # 9 Lime (3D)
]

const TEAM_NAMES_ZH: PackedStringArray = ["绿队", "蓝队", "红队", "白队", "黄队", "紫队", "青队", "橙队", "粉队", "柠队"]
const TEAM_NAMES_EN: PackedStringArray = ["Green", "Blue", "Red", "White", "Yellow", "Purple", "Cyan", "Orange", "Pink", "Lime"]

const AI_NAMES_ZH: PackedStringArray = ["休闲", "标准", "困难", "宗师"]
const AI_NAMES_EN: PackedStringArray = ["Relaxed", "Standard", "Hard", "Master"]
const AI_DESC_ZH: PackedStringArray = [
	"轻松体验，节奏温和，适合熟悉手感",
	"会控图、进攻与抢夺高价值道具",
	"全图公平视野，高密度穿透压迫与主动道具配合",
	"零作弊最强宗师：薄弱侧切王、反杀护核、黄雀合围与道具斩首连招"
]
const AI_DESC_EN: PackedStringArray = [
	"Gentle pace for learning controls",
	"Contests space and high-value items",
	"Fair full-map awareness with push-through micro & active items",
	"Zero-cheat Grandmaster: weak-side King dives, flanker counters, coalition ambush & item combos"
]

const TIMEOUT_SECONDS: PackedInt32Array = [30, 60, 120, 180, 300, 600, 1987200]
const TIMEOUT_ZH: PackedStringArray = ["30 秒", "1 分钟", "2 分钟", "3 分钟", "5 分钟", "10 分钟", "无限制 (23天)"]
const TIMEOUT_EN: PackedStringArray = ["30 Seconds", "1 Minute", "2 Minutes", "3 Minutes", "5 Minutes", "10 Minutes", "Unlimited (23d)"]

const DOTS_OPTIONS: PackedInt32Array = [100, 200, 400, 800, 1000, 1500, 2000, 3000, 4500]

const MAPS_ZH: PackedStringArray = [
	"随机地图",
	"01 · 风蚀砂谷", "02 · 冰裂峡湾", "03 · 熔岩裂原", "04 · 雨林板根", "05 · 盐晶浅滩",
	"06 · 赤土荒沟", "07 · 红树林湾", "08 · 石灰迷岩", "09 · 高山碎石", "10 · 针叶倒木",
	"11 · 潮汐岩池", "12 · 荧菌洞地", "13 · 陨坑红壤", "14 · 珊瑚环礁", "15 · 黑曜断脊",
	"16 · 硅木林地", "17 · 梯田水埂", "18 · 干河辫道", "19 · 白垩岬湾", "20 · 秋林落叶",
	"21 · 青竹幽径", "22 · 芦苇泥沼", "23 · 冰碛石垄", "24 · 铁红台地", "25 · 钟乳洞坪",
	"26 · 硫泉洼地", "27 · 灰烬沙丘", "28 · 钙华浅池", "29 · 翡翠矿脉", "30 · 石楠荒原",
	"31 · 龟裂泥坪", "32 · 海蚀洞滩", "33 · 石膏晶簇", "34 · 砾石沙嘴", "35 · 冻湖冰排",
	"36 · 河口三角", "37 · 礁柱群湾", "38 · 雾沼草甸", "39 · 沙海绿洲", "40 · 枝珊瑚海",
	"41 · 铜绿蚀地", "42 · 黄土沟壑", "43 · 浮冰裂海", "44 · 焦木灰林", "45 · 砂岩断台",
	"46 · 冻土多边", "47 · 蛇纹石谷", "48 · 紫晶洞盆", "49 · 古骨河床",
	"50 · 4倍 · 断冰峡湾", "51 · 4倍 · 丹霞回廊", "52 · 4倍 · 赤砂风廊", "53 · 4倍 · 熔脉玄原", "54 · 4倍 · 霜盐碎境",
	"55 · 4倍 · 沉船浅滩", "56 · 4倍 · 丛林根脉", "57 · 4倍 · 月海断环", "58 · 4倍 · 紫晶裂隙", "59 · 4倍 · 废城断垣"
]

const MAPS_EN: PackedStringArray = [
	"Random map",
	"01 · Wind-carved Sandstone", "02 · Glacial Fjord", "03 · Basalt Lava Field", "04 · Rainforest Roots", "05 · Salt Crystal Flats",
	"06 · Red Clay Badlands", "07 · Mangrove Estuary", "08 · Karst Pavement", "09 · Alpine Scree", "10 · Taiga Windfall",
	"11 · Tidal Rock Pools", "12 · Fungal Cavern", "13 · Meteor Badlands", "14 · Coral Atoll", "15 · Obsidian Fault",
	"16 · Petrified Woodland", "17 · Terrace Embankments", "18 · Braided Dry River", "19 · Chalk Headland", "20 · Autumn Woodland",
	"21 · Bamboo Groves", "22 · Reed Marsh", "23 · Glacial Moraine", "24 · Ironstone Plateau", "25 · Stalagmite Cave",
	"26 · Sulfur Springs", "27 · Ash Dunes", "28 · Tufa Pools", "29 · Jade Fractures", "30 · Granite Heath",
	"31 · Cracked Mudflat", "32 · Sea-eroded Shelf", "33 · Gypsum Rosettes", "34 · Shingle Spit", "35 · Frozen Lake Floes",
	"36 · River Delta", "37 · Sea-stack Bay", "38 · Foggy Peat Moor", "39 · Desert Oasis", "40 · Branching Reef",
	"41 · Copper Weathering", "42 · Loess Gullies", "43 · Pack Ice Channels", "44 · Burnt Woodland", "45 · Sandstone Steps",
	"46 · Polygonal Tundra", "47 · Serpentinite Valley", "48 · Amethyst Geode", "49 · Fossil Riverbed",
	"50 · 4x · Broken Ice Fjord", "51 · 4x · Sandstone Labyrinth", "52 · 4x · Red Mesa Windways", "53 · 4x · Basalt Emberfield", "54 · 4x · Frostsalt Shards",
	"55 · 4x · Shipwreck Shoals", "56 · 4x · Jungle Rootways", "57 · 4x · Broken Lunar Rings", "58 · 4x · Amethyst Rifts", "59 · 4x · Fallen City Walls"
]

const ITEM_NAMES_ZH: PackedStringArray = [
	"增殖核心", "噬岩之牙", "时间冻结", "瞬间移动", "重置时间",
	"无障碍穿行", "无敌时间", "半数蒸发", "朋友时间", "抑制增殖",
	"岩层封印", "破冰暖流", "空间锚", "因果锁", "相位钉",
	"破盾裁决", "替命符", "独立宣言", "暗影披风", "显影火花",
	"主动·极寒冻结", "主动·净化解冻", "主动·黑洞吞噬"
]

const ITEM_NAMES_EN: PackedStringArray = [
	"Growth Seed", "Stone Eater", "Time Freeze", "Blink Gate", "Time Rewind",
	"Phase Walk", "Invincible Time", "Half Evaporate", "Friend Time", "Mass Balance",
	"Lithic Seal", "Thaw Current", "Spatial Anchor", "Causal Lock", "Phase Nail",
	"Shieldbreaker", "Death Ward", "Declaration", "Shadow Cloak", "Reveal Spark",
	"Active · Freeze", "Active · Cleanse", "Active · Black Hole"
]

const ITEM_DESC_ZH: PackedStringArray = [
	"增加当前兵力 25%，单次最多增加开局每队数量的 50%；受空间与 108000 总上限约束。",
	"啃开内部墙体 10 秒；最多增兵开局数量 25% 且不超过 500 颗，预算用尽仍可开路。",
	"冻结敌方行动 10 秒，破冰暖流或主动净化可预防或解除。",
	"获得一次定点传送卡，可直接点主地图或小地图地面瞬移；点墙保留卡。",
	"整局最多刷出一次，恢复开局布局并进入 3 秒集结；因果锁可阻止。",
	"穿过内部障碍 10 秒，仍与敌方正常互相吞噬，结束自动安全退出墙体。",
	"保护 10 秒免受普通吞噬与半数蒸发；破盾裁决可解除，不加攻击力。",
	"主动道具（最多叠 10 个，冷却 45 秒）。拾取入右下角主动槽，按键释放削减所有非无敌敌军一半兵力（保留王核）。",
	"与指定敌队临时停战 10 秒，不互吞但不共享胜利；全场同时仅一份协议。",
	"10 秒内压制敌方增殖与噬岩增兵，不影响普通吞噬所得粒子。",
	"10 秒内阻止敌方啃墙，不回填已打开的通道。",
	"立即解冻自己和盟友，并保护 10 秒免受冻结。",
	"10 秒内阻止敌方传送；敌方保留传送卡。",
	"10 秒内阻止时间回溯；不会恢复本局回溯出现次数。",
	"解除敌方穿墙并安全退出障碍，10 秒内阻止再穿墙。",
	"解除敌方无敌，10 秒内阻止再获得，不直接伤害兵力。",
	"10 秒内挡一次半数蒸发，普通吞噬不触发，不叠加。",
	"解除涉及自己的临时停战，自己和盟友免疫强制停战 10 秒。",
	"隐身 10 秒，敌方画面与小地图看不到你位置；自己和盟友可见。",
	"解除敌方隐身，为自己和盟友提供 10 秒显影保护。",
	"右下角主动槽 [1/Q]：立即冻结敌方 10 秒（冷却 30 秒，可叠 10 个）。",
	"右下角主动槽 [2/W]：立刻解冻并脱离黑洞引力，附带 6 秒抗冻（冷却 8 秒）。",
	"右下角主动槽 [3/E]：在战场中心召唤吞噬黑洞 10 秒，吸引所有未净化军团！"
]

const ITEM_DESC_EN: PackedStringArray = [
	"Grow 25% of current troops (capped at 50% of start size and 108,000 total cap).",
	"Dig interior walls for 10s; grants up to 25% of start size (max 500).",
	"Freeze hostile movement for 10s; Thaw/Cleanse prevents or clears it.",
	"Grants one Blink Gate card; click main map or minimap floor to teleport.",
	"Appears once per match; restores opening positions with 3s regroup.",
	"Walk through interior walls for 10s; exits obstacles safely on expiry.",
	"Immune to combat conversion and Half Evaporate for 10s; Shieldbreaker clears it.",
	"Active slot [4/R] (stacks to 10, 45s CD): halves all non-invincible enemy armies (keeps Kings).",
	"10s ceasefire with a chosen enemy; one global pact at a time.",
	"Blocks hostile growth effects for 10s without changing normal combat.",
	"Blocks hostile wall digging for 10s; open passages stay open.",
	"Instantly thaws allies and grants 10s freeze immunity.",
	"Blocks hostile teleport for 10s; target keeps its card.",
	"Blocks time rewind for 10s.",
	"Cancels hostile phase walk safely and blocks it for 10s.",
	"Strips hostile invincibility and blocks it for 10s.",
	"10s single-use shield against Half Evaporate.",
	"Ends forced ceasefire and grants 10s immunity for allies.",
	"Invisible to enemies for 10s; allies still see you and combat stays normal.",
	"Reveals cloaked enemies and grants 10s detection.",
	"Active slot [1/Q]: freeze enemies for 10s (30s CD).",
	"Active slot [2/W]: thaw & break free from Black Hole pull + 6s immunity (8s CD).",
	"Active slot [3/E]: summon a central Black Hole vortex for 10s!"
]

const ITEM_SHORT_ZH: PackedStringArray = [
	"增", "噬", "冻", "传", "溯", "穿", "盾", "蒸", "友", "抑",
	"封", "暖", "锚", "锁", "钉", "破", "替", "独", "隐", "显",
	"冻", "净", "洞"
]

const ITEM_LABEL_ZH: PackedStringArray = [
	"增殖", "噬岩", "冻结", "传送", "回溯", "穿墙", "无敌", "蒸发", "停战", "抑增",
	"封岩", "暖流", "空间", "因果", "相位", "破盾", "替命", "独立", "隐身", "显影",
	"冻结", "净化", "黑洞", "蒸发"
]

const ITEM_LABEL_EN: PackedStringArray = [
	"GROW", "DIG", "ICE", "BLNK", "RWND", "PHSE", "INVN", "EVAP", "TRCE", "ANTI",
	"SEAL", "THAW", "ANCH", "LOCK", "NAIL", "BRK", "WARD", "FREE", "CLOK", "SCAN",
	"ICE", "CLNS", "HOLE", "EVAP"
]

static func item_short_label(kind: int) -> String:
	if kind < 0 or kind >= ITEM_LABEL_ZH.size():
		return ""
	return ITEM_LABEL_ZH[kind] if is_zh else ITEM_LABEL_EN[kind]

static func item_category_color(kind: int) -> Color:
	if kind in [2, 12, 13, 14, 20]:
		return Color(0.38, 0.85, 1.0)
	if kind in [7, 15, 23]:
		return Color(1.0, 0.42, 0.46)
	if kind in [22, 3, 4, 5]:
		return Color(0.78, 0.55, 1.0)
	if kind in [0, 1, 8]:
		return Color(0.40, 0.92, 0.61)
	return Color(1.0, 0.87, 0.45)

const ITEM_COLORS: Array[Color] = [
	Color(0.35, 0.90, 0.45), Color(0.86, 0.62, 0.34), Color(0.42, 0.82, 1.00), Color(0.65, 0.50, 1.00), Color(0.95, 0.85, 0.42),
	Color(0.78, 0.56, 0.98), Color(1.00, 0.92, 0.44), Color(0.95, 0.32, 0.40), Color(0.98, 0.62, 0.75), Color(0.68, 0.80, 0.40),
	Color(0.72, 0.58, 0.48), Color(1.00, 0.68, 0.36), Color(0.45, 0.72, 0.92), Color(0.88, 0.74, 0.48), Color(0.72, 0.44, 0.85),
	Color(0.98, 0.50, 0.30), Color(0.55, 0.92, 0.80), Color(0.95, 0.80, 0.55), Color(0.56, 0.62, 0.78), Color(1.00, 0.94, 0.62),
	Color(0.40, 0.84, 1.00), Color(0.45, 0.94, 0.72), Color(0.74, 0.42, 0.98)
]

const GENE_NAMES_ZH: PackedStringArray = ["无基因", "高粘稠护甲", "疾速汞流", "嗜血虹吸", "破冰抗性", "溃散威慑"]
const GENE_NAMES_EN: PackedStringArray = ["No Gene", "Viscous Armor", "Mercury Surge", "Siphon Flow", "Frostbreaker", "Encirclement Rout"]
const GENE_TAGS_ZH: PackedStringArray = ["", "防御型", "突袭型", "续航型", "反控型", "包抄型"]
const GENE_TAGS_EN: PackedStringArray = ["", "DEFENSE", "SPEED", "SUSTAIN", "ANTI-CC", "FLANK"]
const GENE_DESC_ZH: PackedStringArray = [
	"保留纯粹默认属性",
	"受击减伤 +15%，移速 -8% · 正面稳扎稳打",
	"移速 +18%，新转化液滴初始血量 -1 · 极速包抄抢点",
	"每转化 1 颗敌军，为周围最多 3 颗友军回血 · 团战越打越硬",
	"被冻结时长减半，受击转化时每次提前破冰 0.35 秒",
	"五面合围残血敌兵直接触发士气溃散，瞬间变色归降"
]
const GENE_DESC_EN: PackedStringArray = [
	"Standard liquid properties",
	"Damage taken -15%, speed -8%",
	"Speed +18%, fresh converts -1 HP",
	"Each capture heals up to 3 nearby allies",
	"Halves freeze duration; hits thaw faster",
	"5-side surround instantly converts weakened foes"
]
const GENE_COLORS: Array[Color] = [
	Color(0.78, 0.85, 0.83),
	Color(0.49, 0.78, 0.89),
	Color(1.00, 0.82, 0.40),
	Color(0.50, 0.93, 0.60),
	Color(0.55, 0.91, 0.99),
	Color(1.00, 0.56, 0.64)
]

static var is_zh: bool = true
static var _cached_theme: Theme = null
static var _cached_font_base: FontFile = null
static var _cached_font: Font = null
static var _cached_bold_font: Font = null

static func is_zh_primary_tag(tag: String) -> bool:
	var s := tag.strip_edges().to_lower()
	if s.is_empty():
		return false
	return s == "zh" or s.begins_with("zh-") or s.begins_with("zh_")

static func detect_locale(core: Object = null) -> void:
	# Strictly follow the OS primary UI language only (never scan secondary languages):
	# zh* -> Simplified Chinese; en or any other non-zh language -> English.
	var primary := ""
	if core != null and core.has_method("get_system_primary_language"):
		primary = str(core.get_system_primary_language()).strip_edges()
	if primary.is_empty():
		primary = OS.get_locale().strip_edges()
	is_zh = is_zh_primary_tag(primary)

static func app_display_name() -> String:
	return t("液态战争重制版", "Liquid Wars OS")

static func window_title_text() -> String:
	return t("液态战争重制版 %s" % APP_VERSION, "Liquid Wars OS %s" % APP_VERSION)

static func t(zh: String, en: String) -> String:
	return zh if is_zh else en

static func team_name(team: int) -> String:
	if team < 0 or team >= TEAM_NAMES_ZH.size():
		return t("未知", "Unknown")
	return TEAM_NAMES_ZH[team] if is_zh else TEAM_NAMES_EN[team]

static func map_name(selection_idx: int) -> String:
	if selection_idx < 0 or selection_idx >= MAPS_ZH.size():
		return t("随机地图", "Random map")
	return MAPS_ZH[selection_idx] if is_zh else MAPS_EN[selection_idx]

static func ai_name(level: int) -> String:
	var idx := clampi(level, 0, 3)
	return AI_NAMES_ZH[idx] if is_zh else AI_NAMES_EN[idx]

static func ai_desc(level: int) -> String:
	var idx := clampi(level, 0, 3)
	return AI_DESC_ZH[idx] if is_zh else AI_DESC_EN[idx]

static func item_name(kind: int) -> String:
	if kind < 0 or kind >= ITEM_NAMES_ZH.size():
		return t("未知道具", "Unknown Item")
	return ITEM_NAMES_ZH[kind] if is_zh else ITEM_NAMES_EN[kind]

static func item_desc(kind: int) -> String:
	if kind < 0 or kind >= ITEM_DESC_ZH.size():
		return ""
	return ITEM_DESC_ZH[kind] if is_zh else ITEM_DESC_EN[kind]

static func gene_name(g: int) -> String:
	var idx := clampi(g, 0, 5)
	return GENE_NAMES_ZH[idx] if is_zh else GENE_NAMES_EN[idx]

static func gene_tag(g: int) -> String:
	var idx := clampi(g, 0, 5)
	return GENE_TAGS_ZH[idx] if is_zh else GENE_TAGS_EN[idx]

static func gene_desc(g: int) -> String:
	var idx := clampi(g, 0, 5)
	return GENE_DESC_ZH[idx] if is_zh else GENE_DESC_EN[idx]

static func _get_base_font() -> FontFile:
	if _cached_font_base == null:
		# Commercial-free font: Noto Sans SC Variable Font (SIL OFL 1.1)
		var f = load("res://pc/fonts/NotoSansSC-VF.ttf")
		if f is FontFile:
			_cached_font_base = f
		else:
			_cached_font_base = FontFile.new()
			_cached_font_base.load_dynamic_font("res://pc/fonts/NotoSansSC-VF.ttf")
	return _cached_font_base

static func get_font() -> Font:
	if _cached_font == null:
		var fv := FontVariation.new()
		fv.base_font = _get_base_font()
		fv.variation_opentype = { 2003265652: 500 } # OpenType 'wght' tag = 500 Medium
		fv.variation_embolden = 0.18
		_cached_font = fv
	return _cached_font

static func get_bold_font() -> Font:
	if _cached_bold_font == null:
		var fv := FontVariation.new()
		fv.base_font = _get_base_font()
		fv.variation_opentype = { 2003265652: 700 } # OpenType 'wght' tag = 700 Bold
		fv.variation_embolden = 0.28
		_cached_bold_font = fv
	return _cached_bold_font

static func make_stylebox(bg: Color, border: Color = Color(0, 0, 0, 0), radius: int = 10, border_w: int = 1, pad_x: int = 14, pad_y: int = 9) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.border_width_left = border_w
	sb.border_width_right = border_w
	sb.border_width_top = border_w
	sb.border_width_bottom = border_w
	sb.corner_radius_top_left = radius
	sb.corner_radius_top_right = radius
	sb.corner_radius_bottom_left = radius
	sb.corner_radius_bottom_right = radius
	sb.content_margin_left = pad_x
	sb.content_margin_right = pad_x
	sb.content_margin_top = pad_y
	sb.content_margin_bottom = pad_y
	return sb

static func get_theme() -> Theme:
	if _cached_theme != null:
		return _cached_theme
	var th := Theme.new()
	var font := get_font()
	th.default_font = font
	th.default_font_size = 15

	th.set_color("font_color", "Label", Color(0.91, 0.95, 0.93))
	th.set_color("font_color", "Button", Color(0.94, 0.97, 0.95))
	th.set_color("font_hover_color", "Button", Color(1.0, 1.0, 1.0))
	th.set_color("font_pressed_color", "Button", Color(0.84, 0.98, 0.88))
	th.set_color("font_disabled_color", "Button", Color(0.50, 0.58, 0.58))

	th.set_stylebox("normal", "Button", make_stylebox(Color(0.11, 0.22, 0.25, 0.95), Color(0.24, 0.44, 0.46, 0.9), 9, 1, 14, 8))
	th.set_stylebox("hover", "Button", make_stylebox(Color(0.16, 0.31, 0.34, 0.98), Color(0.54, 0.86, 0.66, 0.95), 9, 1, 14, 8))
	th.set_stylebox("pressed", "Button", make_stylebox(Color(0.08, 0.19, 0.22, 1.0), Color(0.77, 0.93, 0.53, 1.0), 9, 2, 14, 8))
	th.set_stylebox("disabled", "Button", make_stylebox(Color(0.09, 0.14, 0.16, 0.65), Color(0.18, 0.26, 0.28, 0.5), 9, 1, 14, 8))
	th.set_stylebox("focus", "Button", make_stylebox(Color(0.14, 0.27, 0.30, 0.95), Color(0.77, 0.93, 0.53, 0.9), 9, 2, 14, 8))

	th.set_stylebox("normal", "OptionButton", make_stylebox(Color(0.10, 0.20, 0.23, 0.96), Color(0.26, 0.46, 0.48, 0.9), 8, 1, 12, 7))
	th.set_stylebox("hover", "OptionButton", make_stylebox(Color(0.14, 0.27, 0.30, 0.98), Color(0.54, 0.86, 0.66, 0.95), 8, 1, 12, 7))
	th.set_stylebox("panel", "PopupMenu", make_stylebox(Color(0.08, 0.16, 0.19, 0.98), Color(0.32, 0.56, 0.54, 0.95), 8, 1, 6, 6))
	th.set_stylebox("hover", "PopupMenu", make_stylebox(Color(0.18, 0.34, 0.36, 1.0), Color(0.65, 0.90, 0.58, 0.8), 6, 1, 8, 4))

	th.set_stylebox("normal", "LineEdit", make_stylebox(Color(0.07, 0.15, 0.18, 0.98), Color(0.26, 0.46, 0.48, 0.9), 8, 1, 10, 7))
	th.set_stylebox("focus", "LineEdit", make_stylebox(Color(0.08, 0.18, 0.21, 1.0), Color(0.75, 0.93, 0.53, 0.95), 8, 2, 10, 7))
	th.set_stylebox("panel", "PanelContainer", make_stylebox(Color(0.07, 0.15, 0.18, 0.92), Color(0.22, 0.38, 0.40, 0.85), 12, 1, 16, 14))
	th.set_stylebox("panel", "Panel", make_stylebox(Color(0.07, 0.15, 0.18, 0.92), Color(0.22, 0.38, 0.40, 0.85), 12, 1, 12, 10))
	th.set_color("font_color", "CheckBox", Color(0.90, 0.95, 0.92))
	th.set_color("font_hover_color", "CheckBox", Color(1.0, 1.0, 1.0))

	_cached_theme = th
	return th
