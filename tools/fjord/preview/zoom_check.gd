# SPDX-License-Identifier: GPL-3.0-or-later
## The zoom button and the divided army, together: a tap must zoom, no zoom
## may switch the fingers off, and a button must work while others are held.
extends SceneTree
var g
var failures:=0
var tests:=0
var deadline:=0
const MODES:=["king_mode","gene_mode","fog_mode","storm_mode","ally_mode","spectate_mode","conquest_mode"]

func _initialize()->void:
    deadline=Time.get_ticks_msec()+80000
    run.call_deferred()

func _process(_dt:float)->bool:
    if Time.get_ticks_msec()>deadline:
        push_error("Timeout in zoom test")
        quit(3)
    return false

func expect(ok:bool,note:String)->void:
    tests+=1
    if not ok:
        push_error(note)
        failures+=1

func redraw()->void:
    g.ui.queue_redraw()
    await process_frame
    RenderingServer.force_draw(false)

func region_of(key:String)->Rect2:
    for entry in g.ui.boxes:
        if entry[1]==key:return entry[0]
    return Rect2()

func fresh(n:int,teams:int,split:=true,on:=[])->void:
    for key in MODES:g.set(key,key in on)
    g.chosen=n
    g.sides=teams
    g.number=0
    g.seconds=0
    g.starting=0
    g.gesture_split=split
    g.pending_trial=-1
    expect(g.load_round(false,false),"Round could not start")
    live(.4)
    await redraw()

func live(seconds:float)->void:
    g.frozen=false
    var left:=seconds
    while left>0.:
        g._process(.05)
        left-=.05
    g.frozen=true

func tap(p:Vector2,id:int)->void:
    g.touch(p,id,true)
    live(.05)
    g.touch(p,id,false)

func lift(n:int)->void:
    for i in range(n-1,-1,-1):
        if g.touches.has(20+i):g.touch(g.touches[20+i],20+i,false)

# The middle of the button that says zoom, whatever it is called inside.
func zoom_at()->Vector2:
    var r:=region_of("zoom")
    if r.size.x<=0.:r=region_of("gesture_split")
    return r.get_center()

func under_fingers(n:int)->float:
    var worst:=0.
    for i in n:
        var slot:int=g.finger_slots.get(20+i,-1)
        if slot<0:return 9999.
        worst=maxf(worst,g.location(g.touches[20+i]).distance_to(g.live_finger_spots[slot]))
    return worst

func run()->void:
    g=load("res://fjord.tscn").instantiate()
    root.add_child(g)
    g.frozen=true
    await process_frame
    if not g.desktop_test or not g.ready_to_steer:
        quit(2)
        return
    g.sound.mute(true)
    g.ui.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT)
    g.ui.size=Vector2(1600,720)
    for step in [button,held,others,resting,crowded,slide,charts,pinching,saved]:
        await step.call()
    print("Zoom and split · ",tests," checks, issues ",failures)
    g.queue_free()
    await process_frame
    quit(1 if failures else 0)

func spots()->Array:
    var mid:Vector2=g.ui.size*.5
    return [mid+Vector2(-210,-60),mid+Vector2(170,80),mid+Vector2(30,-110),mid+Vector2(-90,120),mid+Vector2(260,-70)]

# What the player reported: tap zoom, then divide the army.
func button()->void:
    await fresh(50,2)
    var at:=zoom_at()
    var seen:={}
    for i in 6:
        var was:float=g.desired
        tap(at,3)
        expect(maxf(was/g.desired,g.desired/was)>1.25,"Tap %d on zoom changed nothing: %.0f to %.0f"%[i,was,g.desired])
        seen[roundi(g.desired)]=true
        expect(g.gesture_split,"Zoom switched the divided army off")
        live(.5)
        expect(absf(g.extent-g.desired)<6.,"View did not arrive")
        await redraw()
        for k in 3:g.touch(spots()[k],20+k,true)
        expect(g.record[641]==3 and g.live_finger_spots.size()==3,"No three-way split after zoom tap %d"%i)
        lift(3)
        expect(g.finger_slots.is_empty() and g.touches.is_empty(),"Fingers stuck after zoom")
    expect(seen.size()>=3,"Zoom has only %d views"%seen.size())

# Zoom with a spare finger while the others hold the army.
func held()->void:
    for n in [1,2,3,5]:
        await fresh(27,3)
        for k in n:
            g.touch(spots()[k],20+k,true)
            if n==1:g.drag(spots()[0]+Vector2(12,0),20)
        live(.3)
        var was:float=g.desired
        tap(zoom_at(),9)
        expect(absf(g.desired-was)>20.,"Zoom is dead while %d fingers hold"%n)
        live(1.2)
        if n==1:
            expect(g.finger_slots.is_empty(),"One finger and a zoom tap became a split")
            expect(g.location(g.touches[20]).distance_to(g.wing_aims[g.group])<4.,"Army lost the finger after zoom")
        else:
            expect(g.record[641]==n and g.finger_slots.size()==n,"%d fingers became %d after zoom"%[n,g.record[641]])
            expect(under_fingers(n)<4.,"Wings are %.0f away from the fingers after zoom"%under_fingers(n))
        g.touch(spots()[4]+Vector2(-60,150),29,true)
        expect(g.record[641]==n+1,"Finger %d could not join after zoom"%(n+1))
        g.touch(g.touches[29],29,false)
        lift(n)

# Any other button takes a tap while a finger holds the field.
func others()->void:
    for n in [1,2]:
        await fresh(50,2)
        for k in n:g.touch(spots()[k],20+k,true)
        if n==1:g.drag(spots()[0]+Vector2(12,0),20)
        var pace:float=g.pace
        tap(region_of("speed").get_center(),9)
        expect(g.pace!=pace,"Speed is dead while %d fingers hold"%n)
        g.pace=1.
        var wide:bool=g.see_all
        tap(region_of("all").get_center(),9)
        expect(g.see_all!=wide,"Full view is dead while %d fingers hold"%n)
        tap(region_of("auto").get_center(),9)
        expect(g.record[34]==1 or g.command(g.PILOT,0)>=0,"Auto refused")
        expect(g.finger_slots.size()==(0 if n==1 else n),"A button tap changed the held fingers")
        lift(n)

# Buttons cover the field. A finger that stays or moves there is an order.
func resting()->void:
    await fresh(50,2)
    var on:=region_of("stop").get_center()
    g.touch(spots()[0],20,true)
    g.touch(spots()[1],21,true)
    g.touch(on,22,true)
    live(.6)
    expect(g.record[641]==3,"A finger resting on a button never joined")
    g.touch(on,22,false)
    lift(2)
    await redraw()
    g.touch(spots()[0],20,true)
    g.touch(on,21,true)
    g.drag(on+Vector2(0,-30),21)
    expect(g.record[641]==2,"A finger dragged off a button never joined")
    g.touch(on+Vector2(0,-30),21,false)
    lift(1)

# Our own troops under the button must not swallow the tap.
func crowded()->void:
    await fresh(50,2)
    for key in ["zoom","all"]:
        var at:=zoom_at() if key=="zoom" else region_of(key).get_center()
        g.follow_cam=false
        var army:Vector2=g.army_pos(g.my_side)
        for i in 3:
            var gap:Vector2=army-g.unbounded_location(at)
            g.aim_camera(g.pivot+gap,g.desired,90.,true)
        expect(g.occupied(at),"Setup: no troops under "+key)
        var was:float=g.desired
        tap(at,4)
        expect(absf(g.desired-was)>20.,"Troops under the button swallowed "+key)
        g.follow_cam=true
        live(1.)

# Hold and slide sets any view in between.
func slide()->void:
    if region_of("zoom").size.x<=0.:
        expect(false,"No zoom button to slide on")
        return
    await fresh(50,2)
    var at:=zoom_at()
    var views:=[]
    for dir in [1.,-1.]:
        g.touch(at,5,true)
        for i in 12:
            g.drag(at+Vector2(dir*(i+1)*14.,0),5)
            views.append(g.desired)
        g.touch(at+Vector2(dir*168.,0),5,false)
        expect(g.finger_slots.is_empty() and g.tracked.is_empty(),"Slide gave an order")
    expect(views[11]<views[0]*.6 and views[23]>views[11]*1.6,"Slide does not zoom both ways")
    expect(views.min()>=66. and views.max()<=g.full_size()+.1,"Slide left the allowed views")
    # Three fingers hold while a fourth slides.
    for k in 3:g.touch(spots()[k],20+k,true)
    g.touch(at,5,true)
    for i in 6:
        g.drag(at-Vector2((i+1)*16.,0),5)
        live(.05)
    g.touch(at-Vector2(96,0),5,false)
    live(1.)
    expect(g.record[641]==3 and under_fingers(3)<4.,"Slide broke the split")
    lift(3)

# Every size of chart, both languages and all screen shapes.
func charts()->void:
    for n in [1,9,18,27,34,40,44,50]:
        for shape in [Vector2(1600,720),Vector2(1280,720),Vector2(1600,1200)]:
            g.ui.size=shape
            g.en=n%2==0
            await fresh(n,2+n%5)
            expect(zoom_at()!=Vector2.ZERO,"No zoom button")
            for i in 3:
                var was:float=g.desired
                tap(zoom_at(),3)
                expect(maxf(was/g.desired,g.desired/was)>1.25 and g.desired<=g.full_size()+.1,"Chart %d zoom step %.0f to %.0f"%[n,was,g.desired])
            for k in 2:g.touch(spots()[k]*Vector2(shape.x/1600.,1.),20+k,true)
            expect(g.record[641]==2,"Chart %d no split"%n)
            lift(2)
    g.ui.size=Vector2(1600,720)
    g.en=false

# Players who picked pinching keep it, and the button too.
func pinching()->void:
    await fresh(50,2,false)
    var mid:Vector2=g.ui.size*.5
    var was:float=g.desired
    g.touch(mid+Vector2(-60,0),4,true)
    g.touch(mid+Vector2(60,0),5,true)
    g.drag(mid+Vector2(140,0),5)
    expect(g.desired<was and g.finger_slots.is_empty(),"Pinch does not zoom")
    g.touch(mid+Vector2(140,0),5,false)
    g.touch(mid+Vector2(-60,0),4,false)
    was=g.desired
    g.touch(spots()[0],20,true)
    g.drag(spots()[0]+Vector2(12,0),20)
    tap(zoom_at(),9)
    expect(absf(g.desired-was)>20.,"Zoom is dead beside a marching finger")
    lift(1)
    # A pinch may begin on a button.
    var on:=region_of("stop").get_center()
    was=g.desired
    g.touch(on,4,true)
    g.touch(mid,5,true)
    g.drag(on+Vector2(0,-40),4)
    g.drag(on+Vector2(-20,-10),4)
    g.drag(mid+Vector2(130,-60),5)
    expect(absf(g.desired-was)>4.,"Pinch from a button is dead")
    g.touch(mid+Vector2(130,-60),5,false)
    g.touch(on+Vector2(-20,-10),4,false)
    expect(g.touches.is_empty(),"Pinch left fingers behind")

# The old button stored the off state. One start of the new game repairs it,
# a later choice in the settings is kept.
func saved()->void:
    if not "prefs" in g:
        expect(false,"Stored off state is never repaired")
        return
    g.prefs="user://zoom_check.ini"
    g.desktop_test=false
    var cfg:=ConfigFile.new()
    cfg.set_value("preferences","prefs_v",2192)
    cfg.set_value("preferences","gesture_split",false)
    cfg.set_value("preferences","sides",5)
    cfg.save(g.prefs)
    g.load_options()
    expect(g.gesture_split and g.sides==5,"Stored off state was not repaired")
    g.gesture_split=false
    g.save_options()
    g.gesture_split=true
    g.load_options()
    expect(not g.gesture_split,"A choice in the settings was not kept")
    DirAccess.remove_absolute(ProjectSettings.globalize_path(g.prefs))
    g.desktop_test=true
