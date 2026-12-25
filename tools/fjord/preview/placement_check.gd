# SPDX-License-Identifier: GPL-3.0-or-later
## Drive actual button regions, ray projection, bridge, inventory and clock.
extends SceneTree
var g
var failures:=0
var tests:=0
var deadline:=0

func _initialize()->void:
    deadline=Time.get_ticks_msec()+85000
    run.call_deferred()

func _process(_dt:float)->bool:
    if Time.get_ticks_msec()>deadline:
        push_error("Timeout in placement test")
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

func hit(key:String)->Vector2:
    for entry in g.ui.boxes:
        if entry[1]==key:return entry[0].get_center()
    expect(false,"Missing button "+key)
    return Vector2.ZERO

func click(p:Vector2,long:=false)->void:
    g.touch(p,0,true)
    if long:g.presentation+=.23
    g.touch(p,0,false)
    expect(g.touches.is_empty() and g.guarded.is_empty() and g.active_drag==-1,"Gesture leaked")

func advance(n:int)->void:
    while n>0:
        var k:=mini(n,160)
        g.record=g.bridge.tide(k)
        n-=k
        g.presentation+=k*.007
        g.refresh(k*.007)

func cover(p:Vector2)->void:
    var k:int=g.record[63]
    var a:int=g.record[k]
    var more:int=g.record[k+1]
    var pin:Vector2=Vector2((a&1023)|(((more>>25)&3)<<10),((a>>10)&1023)|(((more>>27)&1)<<10))*(g.chart.span.x/g.record[16])
    g.aim_camera(pin,g.extent,90.,true)
    for i in 3:
        var d:Vector2=(g.chart_to_screen(pin)-p)*(g.extent/g.ui.size.y)
        g.aim_camera(g.focus+Vector2(d.x,d.y/g.Relief.SE),g.extent,90.,true)
    expect(g.occupied(p),"Did not see unit under button")
    expect(g.chart_to_screen(pin).distance_to(p)<1.,"Position drift")

func fresh(n:int,teams:int)->void:
    g.chosen=n
    g.sides=teams
    g.number=0
    g.starting=0
    g.pending_trial=-1
    expect(g.load_round(false,true),"Practice could not start")
    await redraw()
    expect(g.record[50]==1 and g.phase==g.PLAY,"Missing test charge")

func ownership()->void:
    await fresh(50,6)
    var field:Vector2=g.ui.size*.5
    var icon:=hit("power/2")
    expect(g.ui.under(icon+Vector2(29.,29.))=="","Square corner catches movement")
    # Overshoot and return to every button. It can never regain this contact.
    var keys:=["pause","all","speed","gear","power/0","power/1","power/2","power/3","split","stop","food","auto","lock/1","robots","restock","item/20"]
    for key in keys:
        var p:=hit(key)
        g.touch(field,3,true)
        g.drag(p,3)
        g.touch(p,3,false)
        expect(not g.placing and g.phase==g.PLAY and not g.chooser,"Drag into "+key)
        g.presentation+=.25
        g.touch(p,4,true)
        g.drag(field,4)
        expect(g.tracked.has(4) and not g.guarded.has(4),"No transfer from "+key)
        g.drag(p,4)
        g.touch(p,4,false)
        expect(not g.placing and g.phase==g.PLAY and g.pace==1. and not g.see_all and not g.chooser,"Release triggered "+key)
        expect(g.record[35]==1 and not g.record[34] and g.record[36]==2 and g.record[48]+g.record[49]+g.record[50]+g.record[51]==4,"State changed by "+key)
    for key in ["power/2","lock/1","all","split","radar"]:
        var p:=hit(key)
        g.touch(field,9,true)
        g.drag(p,9)
        await redraw()
        expect(g.ui.material==g.ui.edge,"No local clearance "+key)
        g.touch(p,9,false)
        await redraw()
        expect(not g.ui.material and not g.placing,"HUD did not recover "+key)
    g.touch(icon,1,true)
    g.touch(field,2,true)
    g.drag(field+Vector2(34.,0.),2)
    g.touch(field,2,false)
    g.touch(icon,1,false)
    expect(not g.placing and g.record[50]==1,"Pinch started a cast")
    cover(icon)
    click(icon)
    expect(not g.placing and g.record[50]==1 and g.aim_at.distance_to(g.location(icon))<1.,"Overlap swallowed command")
    click(icon,true)
    expect(g.placing and g.record[50]==1,"Hold did not open selector")
    g.back()
    await redraw()
    for key in ["pause","speed","lock/1","split","auto","power/3","radar"]:
        var p:=hit(key)
        cover(p)
        g.presentation+=.4
        click(p)
        expect(g.phase==g.PLAY and g.pace==1. and g.record[35]==1 and not g.record[34] and g.record[51]==1 and g.aim_at.distance_to(g.location(p))<1.,"Overlap "+key)
    g.press("split")
    await redraw()
    for key in ["group/0","group/1","split/1"]:
        var p:=hit(key)
        cover(p)
        click(p)
        expect(g.record[35]==2 and g.group==1,"Squad overlap "+key)
    g.press("split")
    await redraw()
    expect(g.ui.tag_centres.size()==3,"No independent squad marks")
    for x in [0.,80.,g.ui.size.x*.5,g.ui.size.x,246.,g.ui.size.x-170.]:
        for y in [0.,110.,234.,g.ui.size.y*.5,g.ui.size.y]:
            g.ui.tag_centres.clear()
            for i in 3:
                var me:Vector2=g.ui.next_marker(Vector2(x,y))
                expect(g.ui.free_marker(me),"Colliding markers at "+str(me))
                g.ui.tag_centres.append(me)
    var mid:Vector2=g.ui.size*.5
    for delta in [-.4,-.02,.02,.4]:
        g.ui.tag_centres=PackedVector2Array([mid])
        expect(g.ui.next_marker(mid+Vector2(delta,0.)).x>mid.x,"Swapped squad markers at screen centre")
    var radar:=hit("radar")
    cover(radar)
    click(radar,true)
    expect(g.aim_at.distance_to(g.centre)<1.,"Intentional radar tap blocked")
    expect(g.tracked.is_empty() and g.touches.is_empty(),"Left a tracked finger")

func targeting(n:int,wide:bool)->void:
    await fresh(n,2)
    if wide:
        g.press("all")
        g.aim_camera(g.centre,g.full_size(),90.,true)
        await redraw()
    var span:float=g.desired
    var icon:=hit("power/2")
    click(icon,true)
    await redraw()
    expect(g.placing and g.see_all and g.hole_pointer==-1 and not g.record[29],"Committed on first click")
    expect(g.ui.boxes.size()==1,"HUD obstructs aiming")
    var cancel:=hit("cancel_hole")
    var spot:Vector2=g.army_pos(1)
    var remote:Vector2=g.chart_to_screen(spot)
    var miss:Vector2=g.chart_to_screen(Vector2(-35.,178.))
    expect(spot.distance_to(g.centre)>80.,"Need distant target")
    click(miss)
    expect(g.placing and not g.hole_clear and g.record[50]==1,"Out-of-range spent stock")
    g.touch(remote,7,true)
    expect(g.hole_clear and g.record[50]==1,"Live target preview")
    g.drag(miss,7)
    g.touch(miss,7,false)
    expect(g.placing and g.record[50]==1,"Own charge lost after dragging away")
    g.touch(remote,7,true)
    g.touch(miss,5,true)
    g.touch(miss,5,false)
    g.touch(remote,7,false)
    expect(g.placing and g.record[50]==1 and not g.record[29],"Two-finger placement")
    g.touch(remote,7,true)
    g.cancel_finger(7)
    g.touch(remote,7,false)
    expect(g.placing and g.record[50]==1 and not g.record[29],"Cancelled OS gesture")
    click(cancel)
    expect(not g.placing and g.see_all==wide and g.desired==span,"Cancel lost lens")
    g.press("power/2")
    g.back()
    expect(g.phase==g.PLAY and not g.placing and g.desired==span,"Back paused instead of cancelling")
    g.trial(22)
    await redraw()
    expect(g.placing and not g.record[29],"Practice did not ask for target")
    g.touch(miss,4,true)
    g.drag(remote,4)
    expect(g.hole_clear and g.hole_pointer==4,"Could not correct invalid point")
    await redraw()
    g.touch(remote,4,false)
    expect(not g.placing and g.record[29]==8000 and g.record[32]==1500 and not g.record[50],"Exactly one charge")
    expect(Vector2(g.record[598],g.record[599]).distance_to(spot)<2.,"Cast moved to arena centre")
    advance(18)
    var well:Vector3=g.bursts.well_at
    expect(Vector2(well.x,well.z).distance_to(spot)<2.,"Visual attraction moved")
    g.press("restock")
    g.press("power/2")
    expect(not g.placing and g.record[50]==1,"Second vortex during warning")
    g.press("power/1")
    expect(not g.record[31] and g.record[33]==5000,"Cleanse failed")
    advance(195)
    expect(g.see_all and g.record[32]==9 and g.record[29]==6509,"Warning camera")
    advance(26)
    expect(g.see_all and not g.record[32],"Practice left before the pull")
    advance(475)
    expect(g.record[29]==3002 and g.record[33]==128,"Vortex shorter than its span")
    advance(19)
    expect(not g.record[33] and g.record[53]==2995,"Cleanse or its cooldown changed")
    advance(409)
    expect(g.record[29]==6,"Vortex shorter than 8 seconds")
    advance(1)
    expect(not g.record[29] and not g.record[598] and not g.record[599],"Late vortex")
    expect(g.see_all,"Practice left before the end")
    advance(30)
    expect(g.see_all==wide and g.desired==span,"Did not restore original lens")
    expect(g.record[144]<1000 and g.record[64]==1000,"Vortex missed the target or hit a cleansed caster")
    # A real battle goes on elsewhere, so there the camera returns early.
    await fresh(n,2)
    if wide:
        g.press("all")
        g.aim_camera(g.centre,g.full_size(),90.,true)
        await redraw()
    span=g.desired
    g.lab=false
    click(hit("power/2"),true)
    await redraw()
    click(g.chart_to_screen(g.army_pos(1)))
    expect(g.record[29]==8000 and g.see_all,"No vortex in battle")
    advance(234)
    expect(g.see_all,"Battle camera left early")
    advance(3)
    expect(g.see_all==wide and g.desired==span and g.record[29]>6000,"Battle camera stayed")
    g.lab=true
    # Stationary training opponents at the centre of the core can be
    # wiped out. Give the next test a live opponent and full inventory.
    await fresh(n,2)
    g.press("power/0")
    expect(g.record[166]==5000 and g.record[52]==30000,"Freeze time")
    advance(714)
    expect(g.record[166]==2,"Early thaw")
    advance(1)
    expect(g.record[166]==0 and g.record[52]==24995,"Late thaw")

func run()->void:
    g=load("res://fjord.tscn").instantiate()
    root.add_child(g)
    g.frozen=true
    await process_frame
    if not g.desktop_test or not g.ready_to_steer:
        quit(2)
        return
    g.sound.mute(true)
    await ownership()
    for n in [2,50]:
        for wide in [false,true]:await targeting(n,wide)
    print("Placement · %d checks, errors %d"%[tests,failures])
    g.queue_free()
    await process_frame
    quit(1 if failures else 0)
