# SPDX-License-Identifier: GPL-3.0-or-later
## Exercise the desktop bridge and actual play layers; never read player preferences.
extends SceneTree
var g
var failed:=false
var deadline:=0

func _initialize()->void:
    deadline=Time.get_ticks_msec()+85000
    run.call_deferred()

func _process(_delta:float)->bool:
    if Time.get_ticks_msec()>deadline:
        push_error("The desktop test did not finish in time")
        quit(9)
    return false

func verify(condition:bool,what:String)->void:
    if not condition:
        push_error(what)
        failed=true

func camera_checks()->void:
    verify(g.camera.projection==Camera3D.PROJECTION_ORTHOGONAL,"Perspective camera in battle")
    var se:float=g.Relief.SE
    verify(g.camera.global_basis.z.is_equal_approx(Vector3(0.,se,g.Relief.CE)),"The camera left its fixed slant")
    var c:Vector2=g.camera.unproject_position(Vector3(g.focus.x,g.lift,g.focus.y))
    var v:Vector2=g.camera.unproject_position(Vector3(g.focus.x+13.,g.lift,g.focus.y+13.))
    verify(c.distance_to(g.ui.size*.5)<.02,"The view is not centred on its focus")
    verify(absf((v.x-c.x)*se-(v.y-c.y))<.01 and v.x>c.x,"Uneven world coordinates")
    # Whatever stands in the open can be touched exactly where it is drawn.
    for side in g.record[2]:
        for j in g.record[67+80*side]:
            var p:Vector2=g.squad_pin(side,j)
            verify(g.location(g.chart_to_screen(p)).distance_to(p)<2.5,"Tap and picture disagree at %s"%p)

func effect_overlap()->void:
    var fx=g.bursts
    var before:PackedInt32Array=fx.s
    var lens:float=fx.overview
    # Exercise the same envelope calculator with one spell and many
    # targets, then simultaneous casts, in world time and at both lenses.
    var record:=PackedInt32Array()
    record.resize(922)
    record[2]=6
    record[60]=892
    record[64]=1000
    for i in 9:
        var z:=832+i*10
        record[z+1]=fx.current-341
        record[z+2]=fx.USE
        record[z+3]=i%6
        record[z+6]=20
        record[z+7]=i-1 if i in range(1,6) else -1
        record[z+9]=6 if i in range(1,6) else 2
    fx.s=record
    fx.overview=1.
    verify(is_equal_approx(fx.overview_light(),1.),"Multiple targets dulled a single cast")
    fx.s[60]=922
    verify(fx.overview_light()>.39 and fx.overview_light()<.70,"Simultaneous casts lost separation")
    fx.overview=.0
    verify(is_equal_approx(fx.overview_light(),1.),"Close-up cast changed")
    fx.s=before
    fx.overview=lens

func run()->void:
    g=load("res://fjord.tscn").instantiate()
    if not g or not g.has_method("trial"):
        push_error("Preview script failed to load")
        quit(2)
        return
    root.add_child(g)
    g.frozen=true
    await process_frame
    verify(g.desktop_test and g.ready_to_steer and g.phase==g.LOBBY,"Missing native bridge")
    if failed:
        quit(2)
        return
    g.sound.mute(true)
    camera_checks()
    effect_overlap()
    verify(g.book.models.size()==23 and g.book.art.size()==23,"Missing classic items")
    g.press("select")
    for j in 5:g.press("tab/1")
    g.back()
    g.press("options")
    g.press("contrast")
    g.press("contrast")
    g.press("calm")
    g.press("calm")
    g.back()
    g.press("sides/6")
    g.press("play")
    verify(g.phase==g.PLAY and g.record[2]==6 and g.record[46]==6000,"Bad deployment")
    for side in range(6):
        var lens:=544+9*side
        verify(g.record[lens+2]==1000,"Opening body missing from camera packet")
        verify(g.squad_pin(side,0)==Vector2(g.record[lens],g.record[lens+1]),"Team pin mismatch")
    var span:float=g.desired
    verify(is_equal_approx(span,246.) and is_equal_approx(g.starting_span(2,1000),162.),"Wrong opening span")
    verify(g.starting_span(6,4500)>span and g.starting_span(2,4500)>162.,"Dense deployment cropped")
    g.magnify(1.36)
    var custom:float=g.desired
    verify(custom<span,"Pinch to zoom failed")
    g.press("split/3")
    verify(g.record[35]==3,"Cannot split")
    g.press("group/1")
    verify(g.record[549]>0 and g.main_group(0)==0,"New squad has no visual anchor")
    var pin:Vector2=g.squad_pin(0,1)
    verify(pin.distance_to(g.current_focus())<=custom*.136,"Camera led too far ahead of squad B")
    var route:PackedInt32Array=g.bridge.lane(1)
    verify(route.size()>=4 and Vector2(route[0],route[1])==pin,"Route and B pin disagree")
    var before_drag:Vector2=g.pivot
    g.active_drag=3
    g.step_camera(.016)
    verify(g.pivot.is_equal_approx(before_drag),"Camera pushed manual aim")
    g.active_drag=-1
    g.steer(Vector2(440.,215.),1)
    g.press("split/1")
    verify(g.record[35]==1,"Cannot regroup")
    for j in 2:
        g.press("all")
        g.aim_camera(g.pivot,g.desired,90.,true)
        camera_checks()
    verify(not g.see_all and is_equal_approx(g.desired,custom),"Zoom lost after tactical overview")
    g.gear_target(true)
    verify(g.see_all,"Targeting should show all teams")
    g.gear_target(false)
    verify(not g.see_all and is_equal_approx(g.desired,custom),"Targeting lost live zoom")
    g.press("pause")
    var stamp:int=g.record[0]
    g.frozen=false
    await process_frame
    await process_frame
    g.frozen=true
    verify(g.phase==g.PAUSE and g.record[0]==stamp,"Clock advanced while paused")
    g.back()
    verify(g.phase==g.PLAY,"Cannot resume")
    for k in g.book.BOOK:
        g.pending_trial=-1
        verify(g.load_round(false,true,true),"Practice launch")
        g.trial(k)
        if k==22:
            verify(g.placing and g.record[50]==1,"Trial should wait for a destination")
            var aim:Vector2=g.chart_to_screen(g.army_pos(1))
            g.touch(aim,5,true)
            g.touch(aim,5,false)
            verify(not g.placing and g.record[29]==8000,"Trial vortex missing")
        g.refresh(0.)
        verify(g.lab and g.record[11]==1,"Practice flag missing")
        g.open_book(k)
        g.cabinet.roll(Vector2(.38,-.16))
        g.back()
        for n in [4,12,21,32,46,69,94,96,100]:
            g.record=g.bridge.tide(n)
            g.refresh(.023)
        verify(g.record[3]==g.chosen and g.water.last_cell_count==g.record[18],"Corrupt item frame %d"%k)
    g.press("restock")
    g.press("gear")
    verify(g.chooser and g.see_all,"Cannot aim a map item")
    g.press("trig/0")
    verify(not g.chooser,"Didn't restore previous view")
    g.press("again")
    verify(g.record[0]==0,"Restart retained elapsed time")
    verify(g.relay_best==0 and g.record[131]==0 and g.record[143]==0,"New match retained relay record")
    for i in 7:
        g.survey(50,i)
        camera_checks()
        verify(g.phase==g.VIEW and g.photo==i,"Cannot inspect view %d"%i)
    g.home()
    await process_frame
    if not failed:print("Fjord preview · OK · bridge, orders, pause, projection, 23 powers, 7 lenses")
    g.queue_free()
    await process_frame
    quit(1 if failed else 0)
