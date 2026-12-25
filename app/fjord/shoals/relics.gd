# SPDX-License-Identifier: GPL-3.0-or-later
extends RefCounted
const SLOTS=[20,21,22,7]
const LABELS=["增殖核心","噬岩之牙","时间冻结","瞬间移动","重置时间","无障碍穿行","无敌时间","半数蒸发","朋友时间","抑制增殖","岩层封印","破冰暖流","空间锚","因果锁","相位钉","破盾裁决","替命符","独立宣言","暗影披风","显影火花","主动冻结","净化","黑洞"]
const TITLES=["Growth core","Rock fang","Time freeze","Teleport","Rewind","Phasing","Invincibility","Evaporate","Truce","Growth ban","Rock seal","Warm current","Spatial anchor","Causal lock","Phase pin","Shatter","Life charm","Independence","Shadow cloak","Reveal","Freeze","Cleanse","Black hole"]
const USES=[
    ["兵力增加四分之一，最多增加开局兵力的一半。","绕到两队交锋的侧面，带着新生液滴包过去。","Gain 25% more liquid, up to half your starting force.","Close the far side of a pincer with your new drops."],
    ["5 秒内能啃开内墙，挖出的通道全场可走。","从侧壁抄近路。敌人也能沿着缺口追过来。","Chew through inner walls for 5 seconds.","Take a shortcut. Rivals can use your opening too."],
    ["0.8 秒寒霜预警后冰封 2.5 秒，随后 1.7 秒寒霜减速并附 8 秒抗冻。","预警时可速散开或净化，冰封中快速拖动可加速破冰。","0.8s frost warning, 2.5s solid freeze, 1.7s chill, then 8s immunity.","Scatter or Cleanse on warning; drag rapidly while frozen to break ice."],
    ["点空地传送整队。落点拥挤时保留机会。","点小地图也能落地。小心对手的空间锚。","Tap open ground to move your entire force.","Aim on the radar too. Crowded landing? Try again."],
    ["恢复本局开场，再给各方 3 秒集结。整局只刷一次。","落后时再吃。有人拿着因果锁就无法回溯。","Reset the field with 3 seconds to regroup. Spawns once.","Save it for a comeback. Causal lock prevents a reset."],
    ["穿过内部障碍 5 秒，途中仍可吞噬。","从墙里包抄。效果结束会回到可通行的地面。","Cross inner obstacles for 5 seconds. Combat stays live.","Ambush through a wall. You exit safely when it wears off."],
    ["5 秒内抵挡吞噬和半数蒸发。","顶住两个方向的围攻。留心破盾裁决。","Immune to bites and evaporation for 5 seconds.","Push between two rivals. Watch out for Shatter."],
    ["所有未受保护的敌队各失去一半粒子。冷却 45 秒。","等护盾消失再按。替命符也能替对手挡下这次。","Halve every unprotected rival. 45-second cooldown.","Wait out shields. A life charm can also block one hit."],
    ["点一支敌队停战 5 秒。双方暂时不能互吞。","大队夹击时先稳住一侧。停战双方各自争胜。","Choose a rival for a 5-second ceasefire.","Separate two threats. A truce does not share victory."],
    ["压制对手的增殖和噬岩增兵 5 秒。","抢在敌人吃绿珠之前下手。吞噬还能增兵。","Halt enemy growth and rock bonuses for 5 seconds.","Beat them to the core. Combat can still win drops."],
    ["阻止敌方继续啃墙 5 秒，不填补已有缺口。","守窄口时吃掉它，逼对方从正面来。","Block enemy digging for 5 seconds. Gaps stay open.","Defend a narrow entry and force an open fight."],
    ["立即解除冻结，并防止再次冻结 5 秒。","天蓝雪花附近先拿暖流，保住移动机会。","Thaw instantly and resist freezes for 5 seconds.","Claim it before the enemy reaches a snowflake."],
    ["阻止敌方传送 5 秒，已拾取的传送卡仍在。","围住对手时封住最后一条退路。","Block enemy teleports for 5 seconds. Cards are kept.","Shut off the last escape as you close in."],
    ["5 秒内，敌方无法用怀表重置本局。","领先时盯住怀表，同时让分队去吃这把锁。","Prevent rivals from rewinding for 5 seconds.","Guard a lead by splitting off a squad for the lock."],
    ["解除对手的穿墙，并封锁穿墙 5 秒。","等敌军进入障碍，再逼它从边沿现身。","End enemy phasing and block it for 5 seconds.","Wait until rivals are inside a wall to force them out."],
    ["打掉对手的护盾，5 秒内无法再次获得无敌。","留给开盾突进的大团。破盾后仍要靠吞噬取胜。","Break invincibility and block new shields for 5 seconds.","Punish a rush. The next bite is yours to earn."],
    ["5 秒内挡一次半数蒸发。效果不叠加。","带着它逼对手交技能，普通吞噬仍然有效。","Survive one evaporation within 5 seconds. No stacking.","Bait a cast. Enemy drops can still surround you."],
    ["解除牵涉自己的停战，5 秒内不再被强制停战。","靠近停战对手再吃，立即抢回进攻机会。","End your truce and resist forced truces for 5 seconds.","Get in position before ending a ceasefire."],
    ["隐身 5 秒，敌人看不到你的液体和小地图位置。","绕后或抢道具。显影火花能让你重新现身。","Disappear from enemy view and radar for 5 seconds.","Flank or steal a drop. Reveal exposes hidden armies."],
    ["解除敌方隐身，并提供 5 秒显影保护。","对手突然消失时吃，找回它的去向。","Expose hidden rivals and gain 5 seconds of vision.","Use when a rival vanishes to resume the chase."],
    ["主动冰封：0.8 秒预警 + 2.5 秒冰封 + 寒霜减速，附 8 秒抗冻。冷却 30 秒。","贴近再释放；冰封中拖动可破冰，净化或暖流可秒解。","Active freeze: 0.8s warning, 2.5s freeze, chill & 8s resist. 30s CD.","Cast up close. Drag rapidly to crack ice, or Cleanse immediately."],
    ["解除冻结与本次黑洞牵引，防冻 5 秒。冷却 8 秒。","被冻结时也能按。等黑洞出现再净化。","Escape this vortex. Thaw and resist ice for 5 seconds. Cooldown 8s.","Works while frozen. Cleanse after the hole appears."],
    ["选定落点释放黑洞，持续 8 秒，含 1.5 秒预警。","拖动预览，松手释放。自己也会被吸，净化可脱身。","Place an 8-second vortex, including a 1.5-second warning.","Drag and release. It pulls you too. Cleanse lets you escape."]]

static func title(k:int,en:bool)->String:
    if k==23:k=7
    return (TITLES if en else LABELS)[k] if k>=0 and k<23 else ""

static func kind(i:int,en:bool)->String:
    if i in SLOTS:return "Active" if en else "主动释放"
    if i in [3,8]:return "Choose a target" if en else "选择目标"
    return "On pickup" if en else "吃完生效"
