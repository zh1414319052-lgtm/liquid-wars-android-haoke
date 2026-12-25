# SPDX-License-Identifier: GPL-3.0-or-later
## Classic Liquid Wars. All item, field and victory decisions come from Shoal.
extends Node3D
const Roster=preload("res://shoals/roster.gd")
const Vault=preload("res://shoals/vault.gd")
const Vitrine=preload("res://shoals/vitrine.gd")
const Drawer=preload("res://shoals/drawer.gd")
const Waters=preload("res://shoals/waters.gd")
const Seabed=preload("res://shoals/seabed.gd")
const Drops=preload("res://shoals/drops.gd")
const Fireworks=preload("res://shoals/fireworks.gd")
const Hud=preload("res://shoals/hud.gd")
const Sound=preload("res://shoals/audio.gd")
const Guide=preload("res://shoals/relics.gd")
const Relief=preload("res://shoals/relief.gd")
var centre:=Vector2(600,360)
const LOBBY:="lobby"
const PLAY:="play"
const PAUSE:="pause"
const FINAL:="final"
const ATLAS:="atlas"
const VIEW:="survey"
const REEL:="glimpse"
const ITEMS:="items"
const CABINET:="cabinet"
const OPTIONS:="options"
const EXIT:="exit"
const LIMITS:=[180,30,60,120,300,600,0]
const TOTALS:=[1000,100,200,400,800,1500,2000,3000,4500]
const ORDER:=1
const DIVIDE:=2
const CAST:=3
const ACTIVE:=4
const RESOLVE:=5
const TRY_ITEM:=6
const PILOT:=7
const TRACK:=8
const SKIP_TARGET:=9
const DEMO:=10
const FOLLOW:=11
const PROBE_HOLE:=12
const PLACE_HOLE:=13
const STRUGGLE_ICE:=14
const CHOOSE_GENE:=15
const WAYPOINT_PATH:=16
const FORMATION:=17
const FINGER_TOUCH:=18
const BUTTON_DRAG:=10.
const GUARD_TIME:=.195
# The zoom button steps through these: close, middle, a third of the chart.
const LENSES:=[4.,2.,1.]
# A finger resting this long on a button is an order when others hold the field.
const REST_TIME:=.35
const PATH_LIMIT:=24
# A room accepts 16 orders per player and step. Leave a few for the rest.
const PATH_LIMIT_ONLINE:=12
@onready var sun:DirectionalLight3D=$Sun
@onready var camera:Camera3D=$Camera
var bridge
var desktop:=false
var en:=false
var book=Vault.new()
var reel=preload("res://shoals/glimpse.gd").new()
var cabinet:Vitrine
var drawer:Drawer
var case_time:=0.
var record:=PackedInt32Array()
var water:=Waters.new()
var chart:=Seabed.new()
var loot:=Drops.new()
var bursts:=Fireworks.new()
var sound:=Sound.new()
var ui:=Hud.new()
var phase:=""
var previous:=""
var lab:=false
var ready_to_steer:=false
var muted:=false
var thin:=false
var official:=false
var quiet:=false
var contrast:=false
var color:=0
var chosen:=50
var sides:=2
var level:=1
var number:=0
var seconds:=0
var starting:=0
var classic_items:=true
var scenery:=true
var item_mode:=0 # 0=标准全道具, 1=平衡竞技, 2=无道具
var king_mode:=false
var gene_mode:=false
var fog_mode:=false
var storm_mode:=false
var ally_mode:=false
var spectate_mode:=false
var conquest_mode:=false
var gesture_split:=false
var prefs:="user://bay.ini"
var next_hold:=0.
var slide_told:=false
var zoom_slid:={}
var finger_offset:=0
var tutorial_done:=false
var climbed:=false
var below:=false
var opt_tab:=0
var tactical_pause:=false
var draw_mode:=false
var draw_points:Array[Vector2]=[]
var draw_tip:=centre
var draw_gap:=1.
var plan_since:=-1.
var plan_routes:={}
var form_open:=false
var tutorial_step:=0
var wing_aims:Array[Vector2]=[centre,centre,centre]
var wing_stamps:Array[float]=[-10.,-10.,-10.]
var multi_hint_shown:=false
var grab_hints:=0
var finger_slots:={}
var live_finger_spots:={}
var live_finger_stamps:={}
var flank_serial:=0
var flank_pos:=centre
var flank_tier:=0
var flank_until:=0.
var rout_serial:=0
var king_serial:=0
var last_struggle_at:=0.
var dice:=0
var presentation:=0.
var unspent:=0.
var pace:=1.
var focus:=centre
var pivot:=centre
var extent:=764.
var desired:=764.
var angle:=90.
var pitch:=90.
var lift:=0.
var pinch_middle:=Vector2.ZERO
var edge_since:=0.
var yaw:=0.
var follow_cam:=true
var see_all:=false
var series:=-1
var group:=0
var highlight:=20
var tab:=0
var field_notes:=false
var selected_chart:=0
var opening:=0
var photo:=0
var stay:=0.
var watching:=0
# The match keeps the same faction numbers on all devices. Only the
# camera, personal inventory, input ownership and local prompts use my_side.
var my_side:=0
var row_offset:=0
var online:=false
var via_bluetooth:=false
var waiting:=false
var room_info:=PackedInt32Array()
var poll_room:=0.
var division_pending:=-1
var pending_count:=0
var division_timeout:=0.
var steering:=true
var aim_stamp:=-1.
var aim_at:=Vector2.ZERO
var touch_buttons:={}
var touches:={}
var tracked:={}
var active_drag:=-1
var pinch_distance:=0.
var info:=""
var info_until:=0.
var urgent:=false
var frozen:=false
var slow_time:=0.
var next_frame:=0.
var guide_hand:=0.
var relay_best:=0
var relay_stamp:=-2000
var chooser:=false
var placing:=false
var placed_from_local:=false
var hole_point:=Vector2i(-1,-1)
var hole_at:=Vector2.ZERO
var hole_clear:=false
var hole_pointer:=-1
var watch_until:=-1
var guard_tips:=0.
var guarded:={}
var restore_view:=false
# Aiming shows the whole chart, more than the widest view of a round.
var restore_all:=false
var restore_height:=184.
var play_zoom:=162.
var restore_point:=centre
var tool_at:=-10.
var previous_tool:=0
var menu_time:=0.
var sample_point:=centre
var return_gallery:=LOBBY
var desktop_test:=false
var show_tools:=false
var pending_trial:=-1
var cinematic:=false
var pinned:=false
var tip_idle:=0.
var first_revision:=0
var trail:=PackedInt32Array()
var next_line:=0.
var held_at:={}
var silent_focus:=false
var idle_frames:=0

func _ready()->void:
    if Engine.has_singleton("FjordCore"):
        bridge=Engine.get_singleton("FjordCore")
    elif ResourceLoader.exists("res://preview/host.gd"):
        desktop=true
        bridge=load("res://preview/host.gd").new(get_tree())
    if not bridge:
        push_error("Open tools/fjord/preview.command to load the Liquid Wars simulation.")
        return
    en=bridge.english()
    lights()
    if not book.unpack():return
    cabinet=Vitrine.new()
    add_child(cabinet)
    cabinet.arrange(book)
    thin=not desktop and bridge.standalone()
    official=not desktop and bridge.isOfficialBuild()
    desktop_test=desktop and bridge.testing
    if desktop_test and DisplayServer.get_name()=="headless":muted=true
    load_options()
    for thing in [water,chart,loot,bursts,sound,ui]:add_child(thing)
    water.setup()
    water.palette(contrast,color,quiet)
    loot.setup(book,chart,water)
    bursts.prepare(book,water,chart)
    sound.prepare()
    ui.setup(self)
    if not load_round(true):
        push_error("Initial arena did not load")
        return
    sound.mute(muted)
    ready_to_steer=true
    call_deferred("announce")
    print("Shoal · ready ",chosen," / ",sides)


func _exit_tree()->void:
    if desktop and bridge:bridge.stop()

func lights()->void:
    var sky:=Environment.new()
    sky.background_mode=Environment.BG_COLOR
    sky.background_color=Color("071d2e")
    sky.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    sky.ambient_light_color=Color(.74,.86,.985)
    sky.ambient_light_energy=.44
    sky.tonemap_mode=Environment.TONE_MAPPER_LINEAR
    sky.tonemap_exposure=1.
    var world:=WorldEnvironment.new()
    world.environment=sky
    add_child(world)
    sun.position=Vector3(-820,1290,-570)
    sun.look_at(Vector3.ZERO,Vector3.UP)
    sun.light_angular_distance=1.

func announce()->void:
    bridge.revealed()

func local(zh:String,en_text:String)->String:
    return en_text if en else zh

# Said once per launch, when the player's liquid first walks up a ramp.
func climb_hint()->void:
    if observing() or record[64+row_offset]==0:return
    var here:=Relief.at(army_pos(my_side).x,army_pos(my_side).y)
    if here<6.:below=true
    elif below and here>=30. and info_until<=presentation:
        climbed=true
        say(local("占住高台！敌人上坡更慢，也更难咬到你","High ground! Rivals climb slowly and bite less"),2.4)

func say(text:String,duration:=1.88,warn:=false)->void:
    info=text
    info_until=presentation+duration
    urgent=warn

func load_options()->void:
    if desktop_test:return
    var cfg:=ConfigFile.new()
    if cfg.load(prefs)!=OK:
        # Fresh players start with the balanced 3D item pool and direct multi-finger split enabled.
        item_mode=1
        classic_items=true
        gesture_split=true
        return
    for key in ["muted","quiet","contrast","classic_items","scenery","follow_cam","king_mode","gene_mode","fog_mode","storm_mode","ally_mode","spectate_mode","conquest_mode","gesture_split","tutorial_done"]:
        set(key,bool(cfg.get_value("preferences",key,get(key))))
    for key in ["chosen","sides","color","number","seconds","level","starting","item_mode","finger_offset"]:
        set(key,int(cfg.get_value("preferences",key,get(key))))
    if not cfg.has_section_key("preferences","item_mode"):
        item_mode=1 if classic_items else 2
    if int(cfg.get_value("preferences","prefs_v",0))<2201:
        # Up to 2.20.0 the button that said zoom stored this as off.
        gesture_split=true
    sides=clampi(sides,2,6)
    starting=clampi(starting,0,sides-1)
    color=posmod(color,6)
    number=posmod(number,TOTALS.size())
    seconds=posmod(seconds,LIMITS.size())
    level=clampi(level,0,3)
    item_mode=clampi(item_mode,0,2)
    classic_items=(item_mode!=2)
    finger_offset=clampi(finger_offset,0,2)
    if chosen not in range(1,51) or Roster.ARENAS[chosen].is_empty():chosen=50

func save_options()->void:
    if desktop_test:return
    var cfg:=ConfigFile.new()
    cfg.set_value("preferences","prefs_v",2201)
    for key in ["muted","quiet","contrast","classic_items","scenery","follow_cam","chosen","sides","color","number","seconds","level","starting","item_mode","king_mode","gene_mode","fog_mode","storm_mode","ally_mode","spectate_mode","conquest_mode","gesture_split","finger_offset","tutorial_done"]:
        cfg.set_value("preferences",key,get(key))
    cfg.save(prefs)

func change(next:String)->void:
    if phase==PLAY and next!=PLAY:
        if placing:finish_placement(false)
        if watch_until>=0:leave_overview()
        # The simulation must hear about it too, or the lifted fingers
        # would keep pulling the army apart behind the menu.
        lift_fingers()
        draw_points.clear()
    guarded.clear()
    zoom_slid.clear()
    if phase==REEL and next!=REEL:reel.clear()
    if phase==ITEMS and next!=ITEMS:cabinet.close()
    if phase==CABINET and drawer:
        drawer.queue_free()
        drawer=null
    phase=next
    if official:bridge.setHomeVisible(next==LOBBY)
    touch_buttons.clear()
    touches.clear()
    tracked.clear()
    held_at.clear()
    finger_slots.clear()
    live_finger_spots.clear()
    live_finger_stamps.clear()
    active_drag=-1
    pinch_distance=0.
    info=""
    info_until=0.
    unspent=0.
    ui.queue_redraw()

func settings_code()->int:
    var opts:=int(not scenery)
    if item_mode==2:opts|=2
    elif item_mode==1:opts|=4
    if king_mode:opts|=8
    if gene_mode:opts|=16
    if fog_mode:opts|=32
    if storm_mode:opts|=64
    if ally_mode and sides>=3:opts|=128
    if spectate_mode and not online:opts|=256
    if conquest_mode:opts|=512
    return mini(starting,sides-1)+number*10+seconds*100+opts*1000

func end_link()->void:
    if not online:return
    bridge.leaveRoom()
    online=false
    waiting=false
    my_side=0
    row_offset=0
    bursts.local_team=0
    room_info=PackedInt32Array()
    division_pending=-1
    water.palette(contrast,color,quiet)

func room_update()->bool:
    if not online:
        if phase!=LOBBY or desktop or presentation<poll_room:return true
        poll_room=presentation+.12
        var packet:PackedInt32Array=bridge.takeRoom()
        if packet.is_empty():return true
        if packet.size()!=8:
            say(local("房间已关闭","Room closed"),2.,true)
            return true
        online=true
        room_info=packet
        my_side=packet[5]
        row_offset=80*my_side
        via_bluetooth=packet[7]!=0
        waiting=true
        bursts.local_team=my_side
        water.palette(contrast,0,quiet)
        if not load_round():
            home()
            say(local("联机地图载入失败","Could not load the multiplayer map"),2.3,true)
        return false
    if phase==FINAL:return true
    var status:int=bridge.roomState()
    if status<0:
        home()
        say(local("两端战局不一致，请确认版本相同","Simulation mismatch. Use matching versions.") if status==-4 else local("连接已断开，已返回首页","Disconnected. Back at home."),3.1,true)
        return false
    var was_waiting:=waiting
    waiting=status==0
    if was_waiting and not waiting:
        say(local("开战  ·  你是第 %d 方","Battle started  ·  You are team %d")%(my_side+1),2.2)
        unspent=0.
    if (status&126)!=0:say(local("有玩家离开，电脑接手","A player left. The computer took over."),2.3)
    elif (status>>8)>0:
        division_pending=-1
        say(local("指令未生效，请重新选择","Order unavailable. Try again."),1.5,true)
    return true

func load_round(demo:=false,practice:=false,same_seed:=false)->bool:
    var id:=chosen
    var count:=sides
    var params:=settings_code()
    var difficulty:=level
    var map_seed:=dice
    if demo:
        count=int(Roster.ARENAS[id].sides)
        params=0
        map_seed=21849
    elif online:
        id=room_info[0]
        count=room_info[1]
        difficulty=room_info[2]
        map_seed=room_info[3]
        params=room_info[4]
    elif not same_seed:
        dice=(randi()&0x3fffffff) if not desktop_test else 21849
        map_seed=dice
    if not bridge.bay(id,count,difficulty if not demo else 1,map_seed,params,practice or demo):return false
    lab=practice
    chooser=false
    tactical_pause=false
    plan_since=-1.
    plan_routes.clear()
    wing_stamps.fill(-10.)
    draw_mode=false
    draw_points.clear()
    form_open=false
    flank_serial=0
    flank_until=0.
    rout_serial=0
    king_serial=0
    below=false
    tutorial_step=1 if (not demo and not practice and not online and not desktop_test and not tutorial_done and not spectate_mode) else 0
    previous_tool=0
    tool_at=-10.
    pace=1.
    see_all=false
    steering=true
    sound.set_battle(not demo)
    sound.location(14 if id==49 else 53 if id==50 else int(Roster.ARENAS[id].key))
    water.clear()
    water.environment_tint(Color(Roster.ARENAS[id].colors[1]))
    if not chart.load_chart(id,water.sheet,water.hues):return false
    measure()
    terrain_reset()
    var snap:Array=[]
    if demo:
        snap=Roster.ARENAS[id].get("stills",{}).get("lobby",[788,600,360,124 if count==2 else 161])
        bridge.helm(DEMO,5,int(snap[4]) if snap.size()>4 else 0,0)
        var left:=int(snap[0])
        while left>0:
            var part:=mini(197,left)
            bridge.tide(part)
            left-=part
        change(LOBBY)
        menu_time=presentation
    else:
        change(PLAY)
        sound.cue("start")
        if online:
            if not bridge.roomLoaded(room_info[6],my_side):return false
        elif not desktop_test:save_options()
    record=bridge.tide(0)
    if record.size()<832:return false
    first_revision=record[40]
    series=record[8]
    guide_hand=presentation+3.2
    var target:=army_pos(my_side)
    if demo:
        target=Vector2(snap[1],snap[2])
        sample_point=target
        stay=.48
        var distance:=float(snap[3])
        aim_camera(target-Vector2(distance*aspect()*.183,0.),distance,90.,true)
    else:
        play_zoom=starting_span(count,record[38])
        aim_camera(target,play_zoom,90.,true)
        if spectating():
            whole()
            aim_camera(pivot,desired,90.,true)
    if practice:
        bridge.helm(DEMO,1,0,0)
        if pending_trial>=0:trial(pending_trial)
        pending_trial=-1
        record=bridge.tide(0)
    refresh(0.)
    return true

func terrain_reset()->void:
    if placing:finish_placement(false)
    if watch_until>=0:leave_overview()
    guarded.clear()
    loot.reset()
    bursts.reset()
    trail.clear()
    next_line=0.
    chart.resets()
    group=0
    watching=my_side
    division_pending=-1
    aim_stamp=-10.
    wing_stamps=[-10.,-10.,-10.]
    multi_hint_shown=false
    finger_slots.clear()
    live_finger_spots.clear()
    live_finger_stamps.clear()
    yaw=0.
    relay_best=0
    relay_stamp=-2000
    first_revision=0
    stay=0.

func roster(index:int)->Dictionary:
    return Roster.ARENAS[index]

func army_pos(side:int)->Vector2:
    var offset:=82+80*side
    return Vector2(record[offset],record[offset+1])

func showpiece()->Vector2:
    var k_end:=int(record[63])
    if record[23]>0:
        var near:=Vector2.ZERO
        var total:=0.
        for a in range(record[62],k_end,8):
            if record[a+6]<0:continue
            var pos:=Vector2(record[a+2],record[a+3])*.0625
            if near!=Vector2.ZERO and pos.distance_squared_to(near/maxf(.001,total))>130.*130.:continue
            var weight:=maxf(.1,1.-record[a+5]/332.)
            near+=pos*weight
            total+=weight
        if total>.0:return near/total
    if record[2]==2:return (army_pos(0)+army_pos(1))*.5
    var best:=-100000.
    var result:=centre
    for i in record[2]:
        var k:=64+80*i
        if record[k]<20 or record[k+2]:continue
        var p:=army_pos(i)
        var rank:=minf(60.,record[k]*.054)-.115*p.distance_to(centre)
        for j in record[2]:
            if j==i or record[64+j*80]<25 or record[66+j*80]:continue
            rank+=maxf(0.,280.-p.distance_to(army_pos(j)))
        if rank>best:
            result=p
            best=rank
    return result.lerp(centre,.126)

func aspect()->float:
    var s:=get_viewport().get_visible_rect().size
    return s.x/s.y

func aim_camera(at:Vector2,height:float,_degrees:float,snap:=false)->void:
    pivot=at
    desired=height
    pitch=90.
    if snap:
        focus=pivot
        extent=desired
        angle=90.
        lift=Relief.at(focus.x,focus.y)
        place_camera()

# Every chart has a size of its own.
func measure()->void:
    centre=chart.span*.5
    water.fit(chart.span)

func place_camera()->void:
    # One fixed slant for every chart. The ground is a picture taken from
    # this very angle, so only the place and the zoom may change.
    camera.size=extent
    camera.basis=Basis(Vector3.RIGHT,Vector3(0.,Relief.CE,-Relief.SE),Vector3(0.,Relief.SE,Relief.CE))
    camera.position=Vector3(focus.x,lift,focus.y)+camera.basis.z*Relief.AWAY

# Give larger deployments room for flanks and the first nearby pickup.
# Never touch the practice stills or the player's zoom during a round.
func starting_span(count:int,units:int)->float:
    var height:=162. if count<3 else 184. if count==3 else 220.+(count-4)*13.
    return minf(326.,height*clampf(sqrt(float(units)/1000.)*.89,1.,1.52))

# Zoomed all the way out in a round, a third of the chart fits the screen.
# The rest is reached by marching there, by the radar or by a two-finger pan.
func full_size()->float:
    if phase==VIEW:return entire()
    return clampf(sqrt(chart.span.x*chart.span.y*Relief.SE/3./aspect()),420.,entire())

# The whole chart, for the gallery and for choosing a target anywhere.
func entire()->float:
    return maxf(chart.span.y*Relief.SE+116.,(chart.span.x+116.)/aspect())

func whole()->void:
    see_all=true
    aim_camera(centre if observing() else resting_point(),full_size(),90.,quiet)

# Only commit a black hole on a valid one-finger release. A preview
# reads collision state from the engine and never spends a charge.
func aim_hole()->void:
    if placing:
        finish_placement(false)
        return
    if record[24]:
        say(local("先选好手上的目标","Finish aiming first"))
        return
    if record[50]<=0:
        say(local("先吞下黑洞","Find a black hole"))
        return
    if record[601]==2 or record[29]>0 or record[54]>0 or record[10]>0:
        say(local("场上已有黑洞","A vortex is already open") if record[29] else local("暂时无法释放","Cannot cast yet"))
        return
    if watch_until>=0:leave_overview()
    placing=true
    hole_pointer=-1
    hole_point=Vector2i(-1,-1)
    hole_clear=false
    placed_from_local=true
    restore_all=see_all
    restore_height=desired
    restore_point=pivot
    see_all=true
    aim_camera(centre,entire(),90.,true)
    info_until=0.
    # Any other fingers already down belong to the old controls.
    for i in touch_buttons:touch_buttons[i]="blocked"
    active_drag=-1
    ui.queue_redraw()

func preview_hole(pos:Vector2,id:int)->void:
    if not placing or hole_pointer!=id:return
    hole_at=pos
    info_until=0.
    var spot:=unbounded_location(pos)
    var target:=Vector2i(spot.round())
    if not Rect2(Vector2.ZERO,chart.span).has_point(spot) or not Rect2(Vector2.ZERO,ui.size).has_point(pos) or ui.under(pos)=="cancel_hole":
        target=Vector2i(-1,-1)
    if target==hole_point:return
    hole_point=target
    hole_clear=target.x>=0 and bridge.helm(PROBE_HOLE,target.x,target.y,0)>0

func leave_overview()->void:
    watch_until=-1
    if not placed_from_local:return
    placed_from_local=false
    see_all=restore_all
    aim_camera(restore_point,restore_height,90.,quiet)
    stay=.11

func finish_placement(cast:bool)->void:
    placing=false
    hole_pointer=-1
    hole_clear=false
    for i in touch_buttons:
        if touch_buttons[i]=="hole":touch_buttons[i]="blocked"
    if cast and placed_from_local:
        # Let the player see the warning and the beginning of the pull.
        # Never pull the camera back underneath a moving finger.
        # In practice there is nothing else to watch, so stay until it is over.
        watch_until=record[0]+(8200 if lab else 1650)
    else:leave_overview()

func release_hole(pos:Vector2,id:int)->void:
    if not placing or hole_pointer!=id:return
    preview_hole(pos,id)
    hole_pointer=-1
    if not hole_clear:
        say(local("请选可通行的空地，次数已保留","Pick open ground. Charge kept."),1.26)
        return
    var result:int=command(PLACE_HOLE,hole_point.x,hole_point.y)
    if result>0:
        info_until=0.
        finish_placement(true)
    elif result==-4:
        hole_point=Vector2i(-1,-1)
        hole_clear=false
        say(local("落点被占，换一处释放","Spot blocked. Choose again."),1.16)
    else:
        finish_placement(false)
        say(local("暂时无法释放，次数已保留","Cannot cast. Charge kept."),1.32)

func gear_target(start:bool)->void:
    if start==chooser:return
    chooser=start
    if chooser:
        restore_view=true
        restore_all=see_all
        restore_height=desired
        restore_point=pivot
        see_all=true
        aim_camera(centre,entire(),90.,true)
    elif restore_view:
        see_all=restore_all
        aim_camera(restore_point,restore_height,90.,quiet)
        stay=.14
    restore_view=restore_view and chooser

# Fingers on the field keep the view where it is. Only its size changes.
func resting_point()->Vector2:
    return pivot if active_drag>=0 or not live_finger_spots.is_empty() else current_focus()

func lens()->float:
    return full_size()/maxf(1.,desired)

# One tap goes one view further out, and from the widest back to the closest.
func step_zoom()->void:
    if chooser or placing:return
    var now:=lens()
    var next:float=LENSES[0]
    if now<.96:next=1.
    else:
        for z in LENSES:
            if z<=now/1.4:
                next=z
                break
    magnify(next/now)
    if not slide_told:
        slide_told=true
        say(local("点一下换一档 · 按住左右滑可细调","Tap for the next view. Hold and slide for any other"),2.2)

# The ground moves under a resting finger while the view changes size. Send
# the army after the finger, or the next tremble would make it jump there.
func hold_orders()->void:
    if phase!=PLAY or placing or chooser or record[24] or observing() or presentation<next_hold:return
    if absf(extent-desired)<.4 and focus.distance_to(pivot)<.4:return
    next_hold=presentation+.1
    for id in finger_slots:
        if touch_buttons.get(id,"")!="multi" or not touches.has(id):continue
        if finger_spot(touches[id],id).distance_to(live_finger_spots.get(finger_slots[id],Vector2.INF))>1.5:push_finger(id,touches[id])
    if tracked.has(active_drag) and touches.has(active_drag) and touch_buttons.get(active_drag,"") in ["","aim"]:steer(touches[active_drag],active_drag)

func local_view()->void:
    see_all=false
    aim_camera(resting_point(),play_zoom,90.,quiet)

func chart_to_screen(p:Vector2,y:=0.)->Vector2:
    return camera.unproject_position(Vector3(p.x,y+Relief.at(p.x,p.y),p.y))

# Where the finger meets the floor at the height the camera looks at.
func flat_location(screen:Vector2)->Vector2:
    var o:=camera.project_ray_origin(screen)
    var d:=camera.project_ray_normal(screen)
    var v:=o-d*(o.y-lift)/d.y
    return Vector2(v.x,v.z)

# Where the finger meets the terrain that is drawn under it.
func unbounded_location(screen:Vector2)->Vector2:
    var o:=camera.project_ray_origin(screen)
    var d:=camera.project_ray_normal(screen)
    var v:=o-d*o.y/d.y
    return Relief.meet(v.x,v.z)

func location(screen:Vector2)->Vector2:
    return unbounded_location(screen).clamp(Vector2.ZERO,chart.span-Vector2.ONE)

func spectating()->bool:
    return record.size()>=832 and record[663]!=0

# No army to command: a pure observer, or a player who is already out.
func observing()->bool:
    return spectating() or (record.size()>=832 and record[64+row_offset]==0)

func allied_with(side:int)->bool:
    return side>=0 and side!=my_side and (record[600]&512)!=0 and record[826+side]==record[826+my_side]

func fall_text(loser:int,winner:int,king:bool)->String:
    var a:=loser+1
    var b:=winner+1
    if winner<0:return local("第 %d 方溃散","Team %d collapsed")%a
    if not spectating():
        if loser==my_side:
            return (local("你的王核失守，全军归顺第 %d 方","Your King fell. Your army joins team %d") if king else local("你的残部溃散，归顺第 %d 方","Your last drops rout to team %d"))%b
        if allied_with(loser):
            return (local("盟友第 %d 方王核失守！","Your ally, team %d, lost its King!") if king else local("盟友第 %d 方残部溃散","Your ally, team %d, has routed"))%a
        if winner==my_side:
            return (local("斩首成功！第 %d 方全军归顺你","King captured! Team %d joins you") if king else local("第 %d 方残军溃散，全员归顺你","Team %d routs and joins you"))%a
    return (local("第 %d 方斩首第 %d 方，全军归顺","Team %d captured the King of team %d") if king else local("第 %d 方收编第 %d 方残军","Team %d absorbed the rout of team %d"))%[b,a]

# The centre of mass still drives simulation. When a command stretches
# troops around a headland, the group pin and camera follow its main lobe.
func squad_pin(side:int,j:int)->Vector2:
    var at:=544+9*side+3*j
    if record[at+2]>0:return Vector2(record[at],record[at+1])
    var u:=104+80*side+9*j
    return Vector2(record[u+1],record[u+2])

func main_group(side:int)->int:
    var k:=64+80*side
    var leader:=0
    for i in range(1,record[k+3]):
        if record[k+40+i*9]>record[k+40+leader*9]:leader=i
    return leader

func current_focus()->Vector2:
    var k:=64+watching*80
    if not record[k] or record[k+2]:return centre
    if watching!=my_side:return squad_pin(watching,main_group(watching))
    var j:=104+row_offset+9*group
    if group<record[35] and record[j]>0:
        var p:=squad_pin(my_side,group)
        var delta:=Vector2(record[j+3],record[j+4])-p
        return p+delta.limit_length(desired*.135)
    return squad_pin(my_side,main_group(my_side))

func step_camera(dt:float)->void:
    var chase:=6.2
    var tracking:=false
    if phase==LOBBY:
        chase=1.04
        stay-=dt
        if stay<=0.:
            sample_point=showpiece()
            stay=.48
        if not quiet:pivot=sample_point-Vector2(minf(197.,desired*aspect()*.183),0.)
    elif phase==PLAY and not (see_all and (observing() or placing or chooser or watch_until>=0)) and follow_cam and not pinned and active_drag<0 and tracked.is_empty() and live_finger_spots.is_empty():
        if stay>0.:stay-=dt
        else:
            pivot=current_focus()
            tracking=true
    if phase==PLAY:edge_scroll(dt)
    # Stop a little past the coast. The buttons and the radar cover the
    # corners, so the outer rows of the chart must clear them.
    var half_w:=desired*aspect()*.5
    var half_h:=desired*.5/Relief.SE
    var spare:=48.+desired*.09
    pivot.x=clampf(pivot.x,minf(centre.x,half_w-spare),maxf(centre.x,chart.span.x+spare-half_w))
    pivot.y=clampf(pivot.y,minf(centre.y,half_h-spare),maxf(centre.y,chart.span.y+spare-half_h))
    var fraction:=1.-exp(-chase*dt)
    var shift:=(pivot-focus)*fraction
    if tracking and absf(extent-desired)<.14*desired:
        # Follow a breaking flotilla without snapping between distant lobes.
        # Manual overview, explicit pinch and pan retain their own easing.
        shift=shift.limit_length(dt*desired*(1.57 if quiet else 2.08))
    focus+=shift
    var rise:=1.-exp(-10.*dt)
    extent=lerpf(extent,desired,rise)
    lift=lerpf(lift,Relief.at(focus.x,focus.y),1.-exp(-4.*dt))
    angle=90.
    place_camera()
    hold_orders()

# Holding an order near the rim of the screen moves the view that way, so a
# march can go further than one screen without lifting the finger.
func edge_scroll(dt:float)->void:
    var key:String=touch_buttons.get(active_drag,"none") if active_drag>=0 else "none"
    if observing() or placing or chooser or record[24] or not key in ["","aim"] or not touches.has(active_drag) or not tracked.has(active_drag):
        edge_since=0.
        return
    var pos:Vector2=touches[active_drag]
    var rim:=ui.size.y*.115
    var push:=Vector2(maxf(0.,1.-(ui.size.x-pos.x)/rim)-maxf(0.,1.-pos.x/rim),maxf(0.,1.-(ui.size.y-pos.y)/rim)-maxf(0.,1.-pos.y/rim))
    if push.length()<.05:
        edge_since=0.
        return
    edge_since+=dt
    if edge_since<.22:return
    pivot+=push.limit_length(1.)*desired*.78*dt
    stay=.9
    steer(pos,active_drag)

func survey(id:int,detail:int)->void:
    change(VIEW)
    photo=detail
    water.clear()
    water.environment_tint(Color(Roster.ARENAS[id].colors[1]))
    bursts.reset()
    if not chart.load_chart(id,water.sheet,water.hues):
        home()
        return
    measure()
    loot.reset()
    chart.resets()
    yaw=0.
    if detail==0:aim_camera(centre,entire(),90.,true)
    elif detail==1:aim_camera(chart.pt(7),222.,90.,true)
    else:
        # An inspectable, reproducible live simulation. Each team receives
        # a real movement command. No battle picture or baked flow is used.
        var key:String=["duel","melee","charge","crowd","frost"][detail-2]
        var snap:Array=Roster.ARENAS[id].get("stills",{}).get(key,[])
        var side_count:=int(snap[5]) if snap.size()>=6 else (2 if detail==2 else 6)
        if not bridge.bay(id,side_count,1,21849,0,true):
            survey(id,0)
            return
        bridge.helm(DEMO,5,int(snap[4]) if snap.size()>4 else 0,0)
        var steps:=int(snap[0]) if not snap.is_empty() else (276 if detail==4 else 788)
        var post:=0
        if detail==6 and snap.size()>=7:
            post=steps-int(snap[6])
            steps-=post
        while steps>0:
            var n:=mini(197,steps)
            record=bridge.tide(n)
            steps-=n
        if post:
            # Cast with ordinary practice stock and let the battlefield
            # advance to the same frame as the Cycles camera.
            bridge.helm(DEMO,1,0,0)
            bridge.helm(ACTIVE,0,0,0)
            record=bridge.tide(post)
        if not snap.is_empty():aim_camera(Vector2(snap[1],snap[2]),float(snap[3]) if detail!=3 and detail!=6 else entire(),90.,true)
        elif detail==4:aim_camera(army_pos(0),156.,90.,true)
        elif detail==2:aim_camera(centre,124.,90.,true)
        else:aim_camera(centre,entire(),90.,true)
        water.feed(record,bridge.ocean(),record[0]*.001)
        if post:
            # The full-field casting view also shows the actual item wave.
            # Settle the entry scale since the play clock is stationary here.
            var at:=record[0]*.001
            chart.turn(at,quiet,false)
            loot.tick(record,at,camera,quiet,false,true)
            bursts.step(record,camera,quiet)

func next_photo()->void:
    var size:=7 if chart.row.get("stills",{}).has("frost") else 5
    survey(chart.index,(photo+1)%size)

func refresh(dt:float)->void:
    if record[8]!=series:
        series=record[8]
        first_revision=record[40]
        terrain_reset()
        say(local("时间回溯，重新集结","Rewind · Regroup"),2.64)
    if phase==PLAY:
        if placing and (not record[64+row_offset] or not record[50] or record[29] or record[24] or record[601]==2 or record[1]!=-1):
            finish_placement(false)
        if watch_until>=0 and active_drag<0 and (record[0]>=watch_until or not record[64+row_offset]):
            leave_overview()
        if chooser and (not record[64+row_offset] or not record[36] or record[24]):gear_target(false)
        if record[36]>previous_tool:
            tool_at=presentation
            if not lab and not record[34] and not record[24]:
                say(local("吞下%s，点右侧道具选择机关","%s ready. Tap the tool to choose a trap.")%(chart.row.tool if en else chart.row.kit),1.76)
        previous_tool=record[36]
        if record[131+row_offset]>relay_best:
            relay_best=record[131+row_offset]
            relay_stamp=record[0]
        if record[605]>flank_serial:
            flank_serial=record[605]
            flank_pos=Vector2(record[607],record[608])
            flank_tier=record[610]
            flank_until=presentation+1.35
        if record[611]>rout_serial:
            rout_serial=record[611]
            say(fall_text(record[612],record[613],false),2.4,record[612]==my_side and not spectating())
        if record[625]>king_serial:
            king_serial=record[625]
            say(fall_text(record[626],record[627],true),2.8,true)
        if observing() and record[1]==-1:
            if record[64+watching*80]==0 or record[66+watching*80]:
                for i in record[2]:
                    if record[64+i*80] and not record[66+i*80]:
                        watching=i
                        break
                if not see_all:whole()
        if division_pending>=0:
            if record[35]==pending_count:
                group=division_pending
                division_pending=-1
            elif presentation>division_timeout:division_pending=-1
        group=mini(group,maxi(0,record[35]-1))
        if record[64+row_offset]>0 and record[104+row_offset+group*9]<=0 and active_drag<0:
            group=main_group(my_side)
    step_camera(dt)
    var t:=record[0]*.001
    water.feed(record,bridge.ocean(),t)
    chart.turn(t,quiet,record[40]!=first_revision)
    loot.tick(record,t,camera,quiet,false)
    bursts.step(record,camera,quiet)
    if phase==PLAY:sound.battle_feed(record,bursts.voices,dt,my_side)
    if phase==PLAY and presentation>=next_line:
        next_line=presentation+.128
        trail=bridge.lane(group) if record[64+row_offset] else PackedInt32Array()
    if record[1]!=-1 and (phase==PLAY or (online and phase==PAUSE)):
        if online:bridge.finishRoom()
        change(FINAL)
        sound.set_battle(false)
        sound.cue("win" if spectating() or record[1]==my_side or allied_with(record[1]) else "lose")

func _process(delta:float)->void:
    if not ready_to_steer:return
    var action:int=bridge.screenState()
    if action==2:
        if phase==PLAY and not online:change(PAUSE)
        if not silent_focus:
            sound.mute(true)
            silent_focus=true
        return
    if silent_focus:
        silent_focus=false
        sound.mute(muted)
    if not desktop and not room_update():
        ui.queue_redraw()
        return
    if action==1:back()
    if frozen:return
    var dt:=minf(delta,.113)
    presentation+=dt
    settle_buttons()
    if phase==PLAY or phase==LOBBY or (online and phase==PAUSE):
        if phase==LOBBY and (record[1]!=-1 or presentation-menu_time>22. or (record[0]>10000 and (record[64+row_offset]<40 or record[144]<40))):
            load_round(true)
            return
        if phase==PLAY and tactical_pause and not online:
            if presentation>=next_line:
                next_line=presentation+.128
                plan_preview()
            step_camera(dt)
            ui.queue_redraw()
            return
        # Cards cost reading time. Let the field crawl underneath them.
        unspent+=dt*1000.*(.59 if phase==LOBBY else pace*(.35 if tutorial_step>0 and not online else 1.))
        var ticks:=mini(16,int(unspent/7.))
        if ticks>0:
            unspent-=ticks*7.
            record=bridge.tide(ticks)
            if record.size()<832:
                ready_to_steer=false
                push_error("Lost field data")
                return
            refresh(dt)
            if phase==PLAY and not climbed and not lab and tutorial_step==0:climb_hint()
    elif phase==ITEMS:
        if active_drag==-1:
            if cabinet.spin.length_squared()>.00006:
                cabinet.roll(cabinet.spin*dt)
                cabinet.spin*=exp(-5.*dt)
            elif not quiet and presentation>stay:
                var time:=presentation-stay
                cabinet.rock=.044*sin(time*1.29)
                cabinet.pose()
    elif phase==VIEW:
        step_camera(dt)
    elif phase==REEL:
        reel.step(self,dt)
    ui.queue_redraw()

func trial(k:int,showcase:=false)->void:
    var slot:=Guide.SLOTS.find(k)
    if slot>=0:
        bridge.helm(DEMO,1,0,0)
        bridge.helm(DEMO,2,0,0)
        if k==21:bridge.helm(TRY_ITEM,2,1,0)
        # The seekable film always replays its scripted scene. Hands-on
        # practice uses the same placement gesture as a live round.
        if k==22 and not showcase:
            record=bridge.tide(0)
            aim_hole()
            return
        bridge.helm(ACTIVE,slot,0,0)
    else:bridge.helm(TRY_ITEM,k,0,0)
    record=bridge.tide(0)
    say(Guide.title(k,en),1.3)

func open_book(i:int)->void:
    if phase!=ITEMS:
        if phase!=CABINET:return_gallery=phase
        change(ITEMS)
    highlight=i
    cabinet.exhibit(i)
    stay=presentation+.4

func open_chart(id:int,show_only:bool)->void:
    if opening or id<1 or id>50 or Roster.ARENAS[id].is_empty():return
    if id!=chart.index:
        # Keep the page painted while the ground picture and its heights stream
        # in. Retain both resources until the chart has installed them.
        opening=id
        ui.queue_redraw()
        var queue:Array[String]=[Seabed.mobile_path(id)]
        var keep:Array[Resource]=[]
        var failed:=false
        for asset in queue:
            if ResourceLoader.load_threaded_request(asset)!=OK:failed=true
        await get_tree().process_frame
        for asset in queue:
            var status:=ResourceLoader.load_threaded_get_status(asset)
            while status==ResourceLoader.THREAD_LOAD_IN_PROGRESS:
                await get_tree().process_frame
                status=ResourceLoader.load_threaded_get_status(asset)
            if status==ResourceLoader.THREAD_LOAD_LOADED:
                keep.append(ResourceLoader.load_threaded_get(asset))
            else:failed=true
        if not failed:
            var sheet:=keep[0] as PackedScene
            if sheet==null or not sheet.has_meta("height"):
                failed=true
            else:
                var request:=chart.decode(id,sheet)
                while not WorkerThreadPool.is_task_completed(request):
                    await get_tree().process_frame
                WorkerThreadPool.wait_for_task_completion(request)
        opening=0
        if failed:
            say(local("地图读取失败，请重试","Could not load this map. Try again."),2.,true)
            return
        if show_only:survey(id,0)
        else:enter_chart(id)
        keep.clear()
        return
    if show_only:survey(id,0)
    else:enter_chart(id)

func enter_chart(id:int)->void:
    if id!=chosen:
        sides=int(Roster.ARENAS[id].sides)
        starting=mini(starting,sides-1)
    chosen=id
    home()
    save_options()

func home()->void:
    end_link()
    if phase==VIEW and chosen!=chart.index:
        chosen=chart.index
        sides=int(Roster.ARENAS[chosen].sides)
        starting=mini(sides-1,starting)
        save_options()
    load_round(true)

func back()->void:
    if opening:return
    match phase:
        LOBBY:change(EXIT)
        EXIT:change(LOBBY)
        ITEMS:change(return_gallery)
        CABINET:open_book(highlight)
        OPTIONS:change(previous)
        VIEW:home()
        REEL:
            home()
            open_book(highlight)
        PLAY:
            if tutorial_step>0:
                tutorial_step=0
                tutorial_done=true
                save_options()
            elif placing:finish_placement(false)
            elif draw_mode:
                draw_mode=false
                draw_points.clear()
            elif form_open:form_open=false
            elif chooser:gear_target(false)
            elif record[24]:bridge.helm(SKIP_TARGET,0,0,0)
            else:change(PAUSE)
        PAUSE:change(PLAY)
        FINAL,ATLAS:home()

func command(cmd:int,a:int=0,b:int=0,c:int=0)->int:
    if online:
        if waiting:return -1
        if not record[64+row_offset]:return -1
        if cmd==ACTIVE and (record[48+a]<=0 or record[52+a] or (record[601]==2 and a!=1)):
            say(local("道具还未就绪","Power not ready"),1.34)
            return -1
        if cmd==DIVIDE and division_pending>=0:return -1
    var result:int=bridge.helm(cmd,a,b,c)
    if not online:record=bridge.tide(0)
    if result>0:return result
    match cmd:
        ACTIVE:
            if record[48+a]<=0:say(local("先吃下","Find ")+Guide.title(Guide.SLOTS[a],en),1.6)
            elif record[52+a]>0:say(local("冷却还剩 %d 秒","Ready in %d s")%ceili(record[52+a]/1000.),1.5)
            elif record[601]==2 and a!=1:say(local("冰封中 · 拖动破冰或点净化","Frozen · Drag to break ice or Cleanse"),1.7,true)
            elif a==2:say(local("场上已有黑洞","A vortex is already open"),1.6)
            else:say(local("对手仍有保护","Opponents are protected"),1.6)
        CAST:say(local("这里暂时无法发动","Cannot trigger here yet"))
        RESOLVE:say(local("换一个目标，卡片还在","Pick another target. Card kept."),1.9,true)
        TRACK:say(local("无法锁定这支队伍","Cannot follow this team"),1.4)
        FOLLOW:say(local("附近没有道具","No pickups in play"),1.4)
        _:pass
    return result

# Orders given while the clock stands still have nothing moving to show
# for them. Keep every planned route on the board until the player resumes.
func plan_preview()->void:
    plan_routes.clear()
    if not record[64+row_offset]:return
    for j in mini(3,record[35]):
        if wing_stamps[j]>=plan_since:plan_routes[j]=bridge.lane(j)

func mark_wings()->void:
    # A formation picks its own targets. Show where each wing is heading.
    if online or not record[64+row_offset]:return
    for j in mini(3,record[35]):
        var u:=104+row_offset+9*j
        wing_aims[j]=Vector2(record[u+3],record[u+4])
        wing_stamps[j]=presentation

func press(key:String)->void:
    if online and key in ["play","again","roll","training","try","restock","robots","speed","options","glimpse","cabinet"]:return
    if online and key.begins_with("item"):return
    if key=="":return
    if phase==PLAY and placing:
        if key in ["cancel_hole","back","power/2","skip"]:finish_placement(false)
        return
    if phase==PLAY and watch_until>=0:
        if key=="all":
            leave_overview()
            return
        if key in ["gear","pause","item","back"]:leave_overview()
    var parts:=key.split("/")
    var n:=int(parts[1]) if parts.size()>1 else 0
    if phase==PLAY and spectating() and parts[0] in ["power","split","group","stop","food","auto","draw_route","formation","form","gene","gear","trig","skip","tact_pause","zoom"]:return
    if not parts[0] in ["power","inspect","orbit","radar","item","play","trig"]:sound.cue("tap")
    match parts[0]:
        "back":back()
        "exit":bridge.leave()
        "home":home()
        "options":
            previous=phase
            opt_tab=0
            change(OPTIONS)
        "opt_tab":opt_tab=clampi(n,0,1)
        "mode":
            match n:
                0:king_mode=not king_mode
                1:gene_mode=not gene_mode
                2:fog_mode=not fog_mode
                3:storm_mode=not storm_mode
                4:ally_mode=not ally_mode
                5:conquest_mode=not conquest_mode
                6:spectate_mode=not spectate_mode
            save_options()
            if n==4 and ally_mode and sides<3:say(local("结盟需要三方以上，当前是两方对战","Alliances need three or more teams"),2.2)
        "gesture_split":
            gesture_split=not gesture_split
            if not gesture_split:clear_all_live_fingers()
            save_options()
        "zoom":step_zoom()
        "finger_offset":
            finger_offset=clampi(n,0,2)
            save_options()
        "tut_next":
            if tutorial_step>=4:
                tutorial_step=0
                tutorial_done=true
                save_options()
            else:tutorial_step+=1
        "tut_skip":
            tutorial_step=0
            tutorial_done=true
            save_options()
        "tut_open":
            tutorial_step=1
            if phase==PAUSE:change(PLAY)
            elif phase==OPTIONS:change(previous)
        "tact_pause":
            if not online:
                tactical_pause=not tactical_pause
                plan_routes.clear()
                if tactical_pause:
                    plan_since=presentation
                    info_until=0.
                else:
                    # Flash the plan once more as the army sets off.
                    for j in 3:
                        if wing_stamps[j]>=plan_since:wing_stamps[j]=presentation
                    if aim_stamp>=plan_since:aim_stamp=presentation
                    plan_since=-1.
        "draw_route":
            draw_mode=not draw_mode
            form_open=false
            draw_points.clear()
            if draw_mode:say(local("单指画线行军，画成闭合圈即「画地为牢」","Draw route, or draw a closed loop to Fortify"),2.2)
        "formation":
            form_open=not form_open
            draw_mode=false
        "form":
            form_open=false
            if command(FORMATION,n)>0:
                if not online:
                    group=0
                    trail=bridge.lane(group) if record[64+row_offset] else PackedInt32Array()
                    mark_wings()
                say([local("全军合兵集结","Forces merged"),local("两翼钳形包抄","2-Wing Pincer"),local("三路半月围杀","3-Wing Concave"),local("原地画地固守 +20%防","Fortified Hold +20% DEF")][clampi(n,0,3)],1.6)
        "gene":
            if command(CHOOSE_GENE,n)>0:
                say(local("液态基因已激活","Liquid gene activated"),1.6)
        "play":load_round()
        "again":load_round(false,lab,true)
        "roll":load_round(false,lab)
        "classic":
            if not desktop:bridge.classics()
        "expedition","conquest":
            if not desktop and phase==LOBBY:bridge.legacyMode(1 if key=="expedition" else 2)
        "wifi","bluetooth":
            if not desktop and phase==LOBBY:bridge.multiplayer(key=="bluetooth",chosen,sides,level,settings_code())
        "more":
            if not desktop:bridge.extras()
        "about":
            if official:bridge.about()
        "item":
            open_book(n)
        "cabinet":
            change(CABINET)
            drawer=Drawer.new()
            add_child(drawer)
            drawer.display(book,DisplayServer.window_get_size().x)
            case_time=presentation
        "case":open_book(n)
        "inspect":
            cabinet.exhibit(highlight)
            stay=presentation+1.3
        "nextitem":open_book(Vault.BOOK[posmod(Vault.BOOK.find(highlight)+n,23)])
        "glimpse":
            var k:int=Guide.SLOTS[posmod(Guide.SLOTS.find(highlight)+n,4)]
            if not reel.begin(self,k):
                say(local("未能打开特写","Unable to open close-up"))
        "slow":reel.toggle(self)
        "peak":reel.jump(self,reel.PEAK)
        "glass":
            reel.angle=n
            reel.show_frame(self,reel.frame)
        "clean":reel.clean=not reel.clean
        "try":
            if lab and return_gallery in [PAUSE,PLAY] and record[1]==-1 and record[64+row_offset]>0:
                change(PLAY)
                trial(highlight)
            else:
                pending_trial=highlight
                load_round(false,true)
        "training":
            load_round(false,true)
        "sides":
            sides=n
            starting=mini(starting,sides-1)
            save_options()
        "select":
            field_notes=false
            selected_chart=chosen
            tab=int((chosen-1)/10)
            change(ATLAS)
        "tab":tab=posmod(tab+n,5)
        "notes":field_notes=(n==1)
        "selectmap":open_chart(n,false)
        "survey":open_chart(n,true)
        "detail":next_photo()
        "pause":change(PAUSE)
        "resume":change(PLAY)
        "sound":
            muted=not muted
            sound.mute(muted)
            save_options()
        "calm":
            quiet=not quiet
            update_palette()
        "contrast":
            contrast=not contrast
            update_palette()
        "color":
            color=n
            update_palette()
        "level":
            level=n
            save_options()
        "rules":
            match n:
                0:number=(number+1)%TOTALS.size()
                1:seconds=(seconds+1)%LIMITS.size()
                2:
                    item_mode=(item_mode+1)%3
                    classic_items=(item_mode!=2)
                3:scenery=not scenery
                4:starting=(starting+1)%sides
            save_options()
        "all":
            if chooser:gear_target(false)
            elif see_all:local_view()
            else:whole()
        "follow":
            follow_cam=not follow_cam
            if follow_cam and see_all:local_view()
            save_options()
        "speed":pace=1.5 if is_equal_approx(pace,1.) else 2. if is_equal_approx(pace,1.5) else .5 if pace>1.8 else 1.
        "auto":command(PILOT,1-record[34])
        "lock":
            if record[24]==8:
                command(RESOLVE,n)
            elif observing():
                if record[64+n*80] and not record[66+80*n]:
                    watching=n
                    local_view()
            elif n==my_side:
                if not see_all:aim_camera(current_focus(),desired,pitch)
                else:local_view()
            elif record[66+80*n] and record[64+n*80]:
                say(local("看不见这支队伍，先派兵侦察","Out of sight. Scout them first."),1.5)
            elif command(TRACK,n,0,group)>0:
                say(local("自动追击","Pursuing"),1.26)
        "stop":command(FOLLOW,0,0,group)
        "food":command(FOLLOW,2,0,group)
        "split":
            var target:=n if n else (record[35]+1 if record[35]<3 else 1)
            if command(DIVIDE,target,5)>0:
                if online:
                    division_pending=target-1
                    pending_count=target
                    division_timeout=presentation+1.55
                else:group=target-1
                sound.cue("split" if target>1 else "join")
                if target>1:say(local("选择分队，再拖动指挥","Pick A, B or C, then drag"),1.63)
        "group":
            group=n
            stay=0.
            if not see_all:aim_camera(current_focus(),desired,pitch)
        "power":
            gear_target(false)
            if n==2:
                aim_hole()
                return
            if command(ACTIVE,n)>0:
                say(Guide.title(Guide.SLOTS[n],en),1.18)
        "gear":
            if record[36]<=0:say(local("先吞下","Find ")+(chart.row.tool if en else chart.row.kit))
            elif record[24]:say(local("先选择手上的目标","Finish aiming first"))
            else:gear_target(not chooser)
        "trig":
            if command(CAST,n)>0:
                gear_target(false)
                sound.cue("spin")
                say((chart.row.tool if en else chart.row.kit)+"  ·  %d s"%int(chart.row.span/1000.),1.46)
        "skip":
            if chooser:gear_target(false)
            else:command(SKIP_TARGET)
        "restock":
            command(DEMO,1)
            command(DEMO,2)
            say(local("主动技已补充","Active powers restored"),1.34)
        "robots":command(DEMO,3)
        "aim":pass

func update_palette()->void:
    water.palette(contrast,color,quiet)
    chart.base.set_shader_parameter("tones",water.hues)
    save_options()

func steer(pos:Vector2,id:int,from_radar:=false)->void:
    if phase==PLAY and observing():
        # Nothing to command, so the radar moves the camera instead.
        if from_radar:
            pivot=ui.map_pos(pos)
            stay=5.
        return
    if not record[64+row_offset] or phase!=PLAY:return
    var aim_screen:=pos
    if not from_radar and finger_offset>0 and id!=99:
        aim_screen.y-=[0.,28.,54.][finger_offset]
    var spot:Vector2=ui.map_pos(pos) if from_radar else location(aim_screen)
    if record[24]==3:
        if command(RESOLVE,int(spot.x),int(spot.y))>0:sound.cue("dash")
        touch_buttons[id]="blocked"
        return
    if record[24]==8:
        say(local("点上方队伍，选择停战对象","Pick a team above to call a truce"))
        return
    if chooser:
        var j:=0 if spot.distance_to(chart.pt(3))<spot.distance_to(chart.pt(4)) else 1
        if spot.distance_to(chart.pt(3+j))<chart.row.radius+26.:
            press("trig/%d"%j)
            touch_buttons[id]="blocked"
        return
    if not tracked.has(id):tracked[id]=group
    var wing:int=clampi(int(tracked[id]),0,maxi(0,record[35]-1))
    if spot.distance_to(wing_aims[wing])<1.7 and presentation-wing_stamps[wing]<.075:return
    if command(ORDER,int(spot.x),int(spot.y),wing)>0:
        aim_stamp=presentation
        aim_at=spot
        wing_aims[wing]=spot
        wing_stamps[wing]=presentation
        guide_hand=-1.
        if from_radar:
            stay=1.26
            pivot=spot
        if (presentation-tip_idle)>.23:
            sound.cue("move")
            tip_idle=presentation

func safe_button(key:String)->bool:
    if phase!=PLAY or placing:return false
    return key in ["speed","pause","tact_pause","zoom","draw_route","formation","all","auto","food","stop","gear","split","restock","robots","roll"] or key.begins_with("power/") or key.begins_with("lock/") or key.begins_with("split/") or key.begins_with("group/") or key.begins_with("item/") or key.begins_with("form/")

# Read exactly the visible unit positions used for the board. Called only
# once on a button press, never per frame. This cannot expose hidden rivals.
func occupied(pos:Vector2)->bool:
    if observing() or not record[16]:return false
    var px:=extent/maxf(1.,ui.size.y)
    var pitch_world:float=chart.span.x/record[16]
    var at:=unbounded_location(pos)/pitch_world
    var radius:=17.*px/pitch_world+1.5
    for z in range(record[63],record.size(),2):
        var data:=record[z]
        var more:=record[z+1]
        var y:=((data>>10)&1023)|(((more>>27)&1)<<10)
        if ((data>>20)&7)!=my_side or absf(at.y-y)>radius:continue
        if absf(at.x-((data&1023)|(((more>>25)&3)<<10)))<=radius:return true
    return false

func alloc_finger_slot(id:int)->int:
    if finger_slots.has(id):return int(finger_slots[id])
    var taken:={}
    for v in finger_slots.values():taken[int(v)]=true
    for s in 10:
        if not taken.has(s):
            finger_slots[id]=s
            return s
    return -1

func finger_spot(pos:Vector2,id:int)->Vector2:
    if finger_offset>0 and id!=99:pos.y-=[0.,28.,54.][finger_offset]
    return location(pos)

func push_finger(id:int,pos:Vector2)->void:
    if phase!=PLAY or record.size()<832 or not record[64+row_offset]:return
    var slot:=alloc_finger_slot(id)
    if slot<0:return
    var spot:=finger_spot(pos,id)
    if live_finger_spots.has(slot) and spot.distance_to(live_finger_spots[slot])<1.5 and presentation-float(live_finger_stamps.get(slot,-10.))<.05:
        return
    if command(FINGER_TOUCH,int(spot.x),int(spot.y),16|slot)>0:
        live_finger_spots[slot]=spot
        live_finger_stamps[slot]=presentation
        guide_hand=-1.

func release_finger_slot(id:int)->void:
    if not finger_slots.has(id):return
    var slot:int=int(finger_slots[id])
    finger_slots.erase(id)
    live_finger_spots.erase(slot)
    live_finger_stamps.erase(slot)
    if phase==PLAY and record.size()>=832 and record[64+row_offset]>0:
        command(FINGER_TOUCH,0,0,slot)

# Lift the later fingers first. The army falls back to the oldest one, the
# same way it does when the player lets go by hand.
func lift_fingers()->void:
    var ids:=finger_slots.keys()
    ids.sort_custom(func(a,b):return finger_slots[a]>finger_slots[b])
    for id in ids:release_finger_slot(id)

func clear_all_live_fingers()->void:
    if finger_slots.is_empty() and live_finger_spots.is_empty():return
    finger_slots.clear()
    live_finger_spots.clear()
    live_finger_stamps.clear()
    if phase==PLAY and record.size()>=832 and record[64+row_offset]>0:
        command(FINGER_TOUCH,0,0,15)

# Some phones take three fingers that land together for a screenshot and call
# every touch off. Fingers that land a fifth of a second apart are left alone.
# The game cannot refuse that, so it says what happened, twice at most.
func grabbed_by_phone()->void:
    if phase!=PLAY or not gesture_split or touches.size()<3 or grab_hints>=2:return
    grab_hints+=1
    say(local("手机的三指截屏抢走了触控 · 手指一根接一根按下就不会","Phone screenshot gesture took over. Put fingers down one by one"),3.6)

func cancel_finger(id:int)->void:
    release_finger_slot(id)
    if hole_pointer==id:
        hole_pointer=-1
        hole_clear=false
    if touch_buttons.get(id,"")=="pinch":
        for finger in field_fingers():touch_buttons[finger]="blocked"
        pinch_distance=0.
    if id==active_drag:active_drag=-1
    guarded.erase(id)
    touch_buttons.erase(id)
    touches.erase(id)
    tracked.erase(id)
    held_at.erase(id)
    zoom_slid.erase(id)

# The presentation step is capped on a slow device. A deliberate hold
# must still take the same physical time at every frame rate and speed.
func held_time(id:int)->float:
    var h:Array=held_at[id]
    return maxf(presentation-h[1],(Time.get_ticks_usec()-h[2])*.000001)

func on_field(key:String)->bool:
    return key in ["","orbit","pinch","multi","inspect","aim","hole","radar"]

# A finger on a button is not among them. It stays with its button until it
# moves away or rests there.
func field_fingers()->Array:
    var ids:=[]
    for id in touch_buttons:
        if on_field(touch_buttons[id]):ids.append(id)
    return ids

# Two or more fingers on the field divide the army. Where nothing can be
# divided, or by choice in the settings, they pinch. A new finger on the field
# also claims those already waiting on a button, but never one that zooms.
func gather(claim:=false)->bool:
    var fingers:=field_fingers()
    if claim:
        for id in touch_buttons:
            if touch_buttons[id]!="zoom" and safe_button(touch_buttons[id]):fingers.append(id)
        fingers.sort()
    if fingers.size()<2:return false
    if phase==PLAY and gesture_split and not chooser and not record[24] and not draw_mode and not observing():
        var was_multi:bool=live_finger_spots.size()>=2
        for fid in fingers:
            guarded.erase(fid)
            touch_buttons[fid]="multi"
            push_finger(fid,touches[fid])
        if not was_multi and live_finger_spots.size()>=2:
            sound.cue("split")
            if not multi_hint_shown:
                multi_hint_shown=true
                say(local("多指分兵 · 最多 10 指同时拉路","Split active · up to 10 fingers"),2.0)
        return true
    if phase in [PLAY,VIEW,ITEMS]:
        pinch_distance=maxf(8.,touches[fingers[0]].distance_to(touches[fingers[1]]))
        pinch_middle=(touches[fingers[0]]+touches[fingers[1]])*.5
        for finger in fingers:
            guarded.erase(finger)
            touch_buttons[finger]="pinch"
        return true
    return false

# Buttons cover part of the field. Beside other fingers a tap there is a
# button, a finger that stays is one more order.
func settle_buttons()->void:
    if phase!=PLAY or not gesture_split or placing or chooser or record[24] or draw_mode or observing():return
    for id in touch_buttons.keys():
        var key:String=touch_buttons[id]
        if key=="zoom" or not safe_button(key) or held_time(id)<REST_TIME or field_fingers().is_empty():continue
        touch_buttons[id]=""
        gather()

func touch(pos:Vector2,id:int,down:bool)->void:
    if down:
        var key:=ui.under(pos)
        if phase==PLAY and placing and key!="cancel_hole":key="hole"
        touch_buttons[id]=key
        touches[id]=pos
        held_at[id]=[pos,presentation,Time.get_ticks_usec()]
        if phase==REEL and key=="scan":
            active_drag=id
            reel.seek=ui.scrub_frame(pos.x)
            reel.running=false
            return
        if phase==PLAY and placing:
            if touch_buttons.values().filter(func(k):return k!="blocked").size()>1:
                for other in touch_buttons:touch_buttons[other]="blocked"
                hole_pointer=-1
                hole_clear=false
            elif key=="hole":
                hole_pointer=id
                hole_point=Vector2i(-1,-1)
                preview_hole(pos,id)
            return
        if on_field(key) and gather(true):return
        if phase==PLAY and draw_mode and key=="":
            touch_buttons[id]="draw_path"
            active_drag=id
            draw_points=[location(pos)]
            draw_tip=draw_points[0]
            draw_gap=1.
            return
        # Troops under a button take a quick tap, except where the view itself
        # is changed or where other fingers already lead them.
        if phase==PLAY and (safe_button(key) or key=="radar") and not key in ["zoom","all"] and field_fingers().size()<=int(key=="radar") and not chooser and not record[24] and occupied(pos):
            guarded[id]=true
        if key=="inspect" and phase==ITEMS:
            active_drag=id
            cabinet.spin=Vector2.ZERO
        if phase==PLAY and key in ["","radar","aim"]:
            active_drag=id
            # Ordinary field taps commit on lift, so a two-finger zoom never
            # spends a pending teleport or sends the army to the first finger.
            if key=="radar" and not record[24] and not guarded.has(id):steer(pos,id,true)
        if phase==VIEW and key=="":active_drag=id
        if phase==CABINET:active_drag=id
    elif touch_buttons.has(id):
        var old:String=touch_buttons[id]
        var distance:float=pos.distance_to(held_at[id][0])
        var elapsed:=held_time(id)
        if id==active_drag:
            active_drag=-1
            if phase==ITEMS:stay=presentation+2.
        if old=="hole":
            release_hole(pos,id)
        elif phase==PLAY and old=="cancel_hole":
            if distance<BUTTON_DRAG and ui.under(pos)==old:finish_placement(false)
        elif old=="draw_path":
            commit_draw_path(pos,id)
        elif old=="multi":
            release_finger_slot(id)
        elif old=="pinch":
            for finger in field_fingers():touch_buttons[finger]="blocked"
            pinch_distance=0.
        elif phase==VIEW and old=="" and distance<16.:
            next_photo()
        elif phase==REEL and old=="" and distance<16.:
            reel.clean=not reel.clean
        elif phase==REEL and old=="scan":
            reel.seek=ui.scrub_frame(pos.x)
        elif phase==CABINET:
            if distance<15.:
                if old.begins_with("case/"):press(old)
                else:back()
        elif phase==PLAY and old in ["","radar","aim"]:
            if old=="radar" and guarded.has(id) and (distance>=BUTTON_DRAG or elapsed<GUARD_TIME):
                steer(pos,id)
                guard_hint()
            elif not tracked.has(id) or distance>3.:steer(pos,id,old=="radar")
        elif old=="zoom":
            if not zoom_slid.has(id) and distance<BUTTON_DRAG:press(old)
        elif safe_button(old):
            var clipped:bool=guarded.has(id) and elapsed<GUARD_TIME
            if distance>=BUTTON_DRAG or clipped:
                # A drag routed through the edge is always a field order.
                # A quick tap on liquid covered by a button goes to it too.
                if not chooser and not record[24] and live_finger_spots.is_empty():steer(pos,id)
                if clipped and distance<BUTTON_DRAG:guard_hint()
            elif ui.under(pos)==old:press(old)
        elif old=="inspect":
            if distance<13. and elapsed<.52:press(old)
        elif old not in ["","blocked"] and (ui.under(pos)==old or distance<15.):
            press(old)
        cancel_finger(id)

func guard_hint()->void:
    if guard_tips<=presentation:
        guard_tips=presentation+16.
        say(local("轻点指挥粒子，按住再松手操作按钮","Hold briefly to use a button over troops"),1.63)

func magnify(change_factor:float)->void:
    if placing:return
    if watch_until>=0:
        watch_until=-1
        placed_from_local=false
    if phase==ITEMS:
        cabinet.zoom=clampf(cabinet.zoom*change_factor,.72,2.08)
        cabinet.pose()
        stay=presentation+2.
    elif phase==PLAY or phase==VIEW:
        desired=clampf(desired/change_factor,66.,entire() if chooser else full_size())
        see_all=desired>full_size()-4.
        pitch=90.
        if not see_all and phase==PLAY and not chooser:play_zoom=desired

func drag(pos:Vector2,id:int)->void:
    if not touch_buttons.has(id):return
    var key:String=touch_buttons[id]
    var motion:Vector2=pos-touches[id]
    touches[id]=pos
    if key=="hole":
        preview_hole(pos,id)
        return
    if key=="draw_path":
        draw_tip=location(pos)
        if draw_points.is_empty() or draw_tip.distance_to(draw_points[-1])>=maxf(6.,extent*.035)*draw_gap:
            add_path_point(draw_tip)
        return
    if phase==PLAY and record[601]==2 and motion.length()>=7. and presentation-last_struggle_at>=.20:
        if command(STRUGGLE_ICE)>0:
            last_struggle_at=presentation
            sound.cue("tap")
    if key=="zoom":
        # Slide right to come closer, left to see more.
        if pos.distance_to(held_at[id][0])>=BUTTON_DRAG:zoom_slid[id]=true
        if zoom_slid.has(id):magnify(exp(motion.x*.006))
        return
    if key=="radar" and guarded.has(id) and pos.distance_to(held_at[id][0])<BUTTON_DRAG:return
    if (safe_button(key) or (key=="radar" and guarded.has(id))) and pos.distance_to(held_at[id][0])>=BUTTON_DRAG:
        # Transfer ownership permanently, even if the finger returns to
        # the original button before lifting or crosses a different button.
        guarded.erase(id)
        if chooser or record[24] or not record[64+row_offset]:
            touch_buttons[id]="blocked"
            return
        touch_buttons[id]=""
        key=""
        if gather():return
        active_drag=id
    if key=="multi":
        if not chooser and not record[24]:push_finger(id,pos)
        return
    if key=="pinch":
        var fingers:=field_fingers()
        if fingers.size()<2:return
        var d:=maxf(8.,touches[fingers[0]].distance_to(touches[fingers[1]]))
        if pinch_distance>4.:magnify(clampf(d/pinch_distance,.73,1.38))
        pinch_distance=d
        # The same two fingers carry the chart along.
        var between:Vector2=(touches[fingers[0]]+touches[fingers[1]])*.5
        if phase!=ITEMS and not placing:
            slide(between-pinch_middle)
            focus-=Vector2(between.x-pinch_middle.x,(between.y-pinch_middle.y)/Relief.SE)*extent/maxf(1.,ui.size.y)
            stay=2.6
        pinch_middle=between
        return
    if id!=active_drag and not (gesture_split and phase==PLAY and key in ["","aim"]):return
    if phase==REEL and key=="scan":
        reel.seek=ui.scrub_frame(pos.x)
        return
    if phase==CABINET and drawer:
        drawer.pose(motion*.0076)
        return
    if phase==ITEMS and key=="inspect":
        var spin:=Vector2(motion.x,motion.y)*.0103
        cabinet.spin=spin*31.
        cabinet.roll(spin)
    elif phase==PLAY and key in ["","radar","aim"]:
        if observing():
            if key=="radar":steer(pos,id,true)
            else:
                slide(motion)
                stay=5.
            return
        if record[24] or chooser:return
        if pos.distance_to(held_at[id][0])<5. and not tracked.has(id):return
        steer(pos,id,key=="radar")
    elif phase==VIEW:
        slide(motion)

func slide(motion:Vector2)->void:
    pivot-=Vector2(motion.x,motion.y/Relief.SE)*extent/maxf(1.,ui.size.y)

# A long stroke halves its own detail instead of losing its end.
func add_path_point(pt:Vector2)->void:
    if draw_points.size()>=PATH_LIMIT:
        var kept:Array[Vector2]=[]
        for i in range(0,draw_points.size(),2):kept.append(draw_points[i])
        draw_points=kept
        draw_gap*=2.
    draw_points.append(pt)

# One rule for the hint under the finger and for the order on release.
# The stroke must have gone out and come back: a short straight swipe also
# ends near its first point, but it is a march and not a fence.
func path_closed()->bool:
    if draw_points.is_empty():return false
    var tail:=int(draw_tip.distance_to(draw_points[-1])>=maxf(4.,extent*.02))
    if draw_points.size()+tail<4:return false
    var gap:=draw_tip.distance_to(draw_points[0])
    var reach:=0.
    for p in draw_points:reach=maxf(reach,p.distance_to(draw_points[0]))
    return gap<=clampf(extent*.26,38.,115.) and gap<=reach*.62

func march_points(points:Array[Vector2],limit:int)->Array[Vector2]:
    if points.size()<=limit:return points
    var out:Array[Vector2]=[]
    for i in limit:out.append(points[roundi(float(i)*(points.size()-1)/(limit-1))])
    return out

func commit_draw_path(pos:Vector2,id:int)->void:
    draw_tip=location(pos)
    var closed:=path_closed()
    if draw_points.is_empty() or draw_tip.distance_to(draw_points[-1])>=maxf(4.,extent*.02):
        add_path_point(draw_tip)
    elif draw_points.size()>1:draw_points[-1]=draw_tip
    draw_points=march_points(draw_points,PATH_LIMIT_ONLINE if online else PATH_LIMIT)
    if closed:
        for idx in draw_points.size():
            var flag:=0 if idx==0 else 2 if idx==draw_points.size()-1 else 1
            var p:=draw_points[idx]
            command(WAYPOINT_PATH,int(p.x),int(p.y),group+flag*4)
        sound.cue("move")
        say(local("画地为牢 · 阵地驻守 +20%防御 / 2倍回血","Fortified Guard · +20% DEF / 2x Heal"),2.)
    elif draw_points.size()>=2:
        for idx in draw_points.size():
            var flag:=0 if idx==0 else 1
            var p:=draw_points[idx]
            command(WAYPOINT_PATH,int(p.x),int(p.y),group+flag*4)
        sound.cue("move")
        say(local("已绘制分队行军路线","March route plotted"),1.4)
    else:
        steer(pos,id,false)
    if draw_points.size()>=2:
        # Mark where this wing ends up: the last point, or inside the fence.
        var goal:=draw_points[-1]
        if closed:
            goal=Vector2.ZERO
            for p in draw_points:goal+=p/draw_points.size()
        wing_aims[group]=goal
        wing_stamps[group]=presentation
    draw_mode=false
    draw_points.clear()
    if not online and record[64+row_offset]:trail=bridge.lane(group)

func _input(event:InputEvent)->void:
    if not ready_to_steer or opening:return
    if event is InputEventScreenTouch:
        if event.canceled:
            grabbed_by_phone()
            cancel_finger(event.index)
        else:touch(event.position,event.index,event.pressed)
    elif event is InputEventScreenDrag:drag(event.position,event.index)
    elif event is InputEventMouseButton:
        if event.button_index==MOUSE_BUTTON_LEFT:touch(event.position,99,event.pressed)
        elif event.pressed and event.button_index==MOUSE_BUTTON_WHEEL_UP:magnify(1.17)
        elif event.pressed and event.button_index==MOUSE_BUTTON_WHEEL_DOWN:magnify(1./1.17)
        elif event.button_index==MOUSE_BUTTON_RIGHT and event.pressed:back()
    elif event is InputEventMouseMotion:drag(event.position,99)
    elif event is InputEventKey and event.pressed and not event.echo:
        if event.keycode==KEY_ESCAPE or event.keycode==KEY_BACK:back()
        elif phase==LOBBY and event.keycode==KEY_ENTER:press("play")
        elif phase==REEL:
            if event.keycode==KEY_SPACE:press("slow")
            if event.keycode==KEY_LEFT:reel.jump(self,reel.frame-1)
            if event.keycode==KEY_RIGHT:reel.jump(self,reel.frame+1)
        elif phase==PLAY:
            if event.keycode in [KEY_1,KEY_2,KEY_3,KEY_4]:press("power/%d"%(event.keycode-KEY_1))
            if event.keycode==KEY_SPACE:press("pause")
            if event.keycode==KEY_TAB:press("all")
