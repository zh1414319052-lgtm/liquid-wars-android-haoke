# SPDX-License-Identifier: GPL-3.0-or-later
## 2.19.1 details, driven through the real touch handlers and native rules:
## drawn routes, menus over held fingers, planning, the tutorial card,
## pure observers and what the fog may show.
extends SceneTree
var g
var failures:=0
var tests:=0
var deadline:=0
const MODES:=["king_mode","gene_mode","fog_mode","storm_mode","ally_mode","spectate_mode","conquest_mode"]

func _initialize()->void:
    deadline=Time.get_ticks_msec()+85000
    run.call_deferred()

func _process(_dt:float)->bool:
    if Time.get_ticks_msec()>deadline:
        push_error("Timeout in detail test")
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

func fresh(n:int,teams:int,on:=[],length:=0)->void:
    for key in MODES:g.set(key,key in on)
    g.chosen=n
    g.sides=teams
    g.number=0
    g.seconds=length
    g.starting=0
    g.gesture_split=true
    g.pending_trial=-1
    expect(g.load_round(false,false),"Round could not start")
    await redraw()

# Let the scene run its own frame step for a while.
func live(seconds:float)->void:
    g.frozen=false
    var left:=seconds
    while left>0.:
        g._process(.05)
        left-=.05
    g.frozen=true

func stroke(points:Array)->bool:
    g.press("draw_route")
    g.touch(points[0],8,true)
    for p in points.slice(1):
        g.drag(p,8)
        expect(g.draw_points.size()<=g.PATH_LIMIT,"Route outgrew the engine")
    var promised:bool=g.path_closed()
    g.touch(points[-1],8,false)
    expect(not g.draw_mode and g.draw_points.is_empty(),"Route tool stayed open")
    return promised

func arc_points(mid:Vector2,r:float,turn:float,n:int)->Array:
    var out:=[]
    for i in n+1:out.append(mid+Vector2.from_angle(turn*i/n)*r)
    return out

func routes()->void:
    await fresh(50,2)
    var mid:Vector2=g.ui.size*.5
    # A short straight swipe ends near its first point. It is still a march.
    for reach in [44.,80.,130.,170.]:
        var line:=[]
        for i in 13:line.append(mid+Vector2(reach*i/12.,-reach*.2*i/12.))
        var promised:=stroke(line)
        expect(not promised and not g.record[629],"Straight swipe of %d px became a fence"%reach)
    # Whatever the hint under the finger says is what release does.
    var fences:=0
    var marches:=0
    for r in [46.,90.,150.]:
        for turn in [1.2,2.4,3.6,4.6,5.3,5.8,6.25]:
            var promised:=stroke(arc_points(mid,r,turn,40))
            var fenced:bool=(g.record[629]&1)!=0
            expect(promised==fenced,"Hint and order disagree at r=%d turn=%.1f"%[r,turn])
            if fenced:fences+=1
            else:marches+=1
            if turn>6.:expect(fenced,"Closed loop rejected r=%d"%r)
            if turn<2.:expect(not fenced,"Open bend became a fence r=%d"%r)
            g.press("stop")
            g.press("split/1")
    expect(fences>=3 and marches>=6,"Unbalanced loop samples")
    # A long winding stroke keeps its end, and a huge loop still closes.
    var snake:=[]
    for i in 420:snake.append(Vector2(120.+i*2.4,mid.y+sin(i*.11)*150.))
    var goal:Vector2=g.location(snake[-1])
    var closed:=stroke(snake)
    expect(not closed and g.wing_aims[g.group].distance_to(goal)<2.,"Long route lost its last point")
    var ring:=arc_points(mid,minf(mid.y-90.,250.),TAU*.985,420)
    expect(stroke(ring) and g.record[629]!=0,"Long loop did not close")
    # One host step accepts sixteen orders. A room route has to fit.
    var many:Array[Vector2]=[]
    for i in 24:many.append(Vector2(i*10.,i))
    var few:Array[Vector2]=g.march_points(many,g.PATH_LIMIT_ONLINE)
    expect(few.size()<=12 and few[0]==many[0] and few[-1]==many[-1],"Room route is cut short")
    expect(g.march_points(few,24).size()==few.size(),"Short route changed")

func menus()->void:
    await fresh(50,2)
    var mid:Vector2=g.ui.size*.5
    var spots:=[mid+Vector2(-210,-60),mid+Vector2(170,80),mid+Vector2(30,-110)]
    for i in 3:g.touch(spots[i],20+i,true)
    expect(g.record[641]==3 and g.live_finger_spots.size()==3,"Three fingers did not split")
    var first:Vector2=g.location(spots[0])
    g.press("pause")
    expect(g.phase==g.PAUSE and not g.record[640] and not g.record[641] and g.finger_slots.is_empty(),"Held fingers survive behind the menu")
    for i in 3:g.touch(spots[i],20+i,false)
    g.back()
    await redraw()
    expect(g.phase==g.PLAY and g.touches.is_empty(),"Could not resume")
    var goal:=Vector2(g.record[107],g.record[108])
    expect(goal.distance_to(first)<40.,"Army did not fall back to the first finger "+str(goal)+" / "+str(first))
    # A phone can call off all three fingers for its own screenshot gesture.
    g.info=""
    g.grab_hints=0
    for i in 3:g.touch(spots[i],20+i,true)
    for i in 3:
        var off:=InputEventScreenTouch.new()
        off.index=20+i
        off.position=spots[i]
        off.canceled=true
        g._input(off)
    expect(g.touches.is_empty() and g.finger_slots.is_empty() and not g.record[641],"Called-off fingers still hold the army")
    expect(g.grab_hints==1 and not g.info.is_empty(),"No word about the phone gesture")
    await redraw()
    # An unfinished stroke must not hang over the field after a menu.
    g.press("draw_route")
    g.touch(mid,8,true)
    g.drag(mid+Vector2(60,0),8)
    g.drag(mid+Vector2(110,20),8)
    g.press("pause")
    g.back()
    expect(g.draw_points.is_empty(),"Unfinished route left on the field")
    g.draw_mode=false

func planning()->void:
    await fresh(50,2)
    g.press("split/2")
    var clock:int=g.record[0]
    g.press("tact_pause")
    var mid:Vector2=g.ui.size*.5
    for j in 2:
        g.press("group/%d"%j)
        var p:=mid+Vector2(-150.+j*300.,-90.+j*150.)
        g.touch(p,4,true)
        g.touch(p,4,false)
    live(3.2)
    await redraw()
    expect(g.record[0]==clock,"Clock ran during planning")
    expect(g.plan_routes.size()==2 and g.plan_routes[0].size()>=4 and g.plan_routes[1].size()>=4,"Planned routes vanished")
    for j in 2:expect(g.wing_stamps[j]>=g.plan_since and g.presentation-g.wing_stamps[j]>1.81,"Planned target %d faded"%j)
    g.press("tact_pause")
    expect(g.plan_since<0. and g.plan_routes.is_empty() and g.presentation-g.wing_stamps[1]<.1,"Plan not confirmed on resume")
    live(.4)
    expect(g.record[0]>clock,"Battle did not resume")
    g.press("formation")
    g.press("form/2")
    for j in 3:
        var u:int=104+9*j
        expect(g.wing_aims[j]==Vector2(g.record[u+3],g.record[u+4]) and g.presentation-g.wing_stamps[j]<.1,"Formation wing %d has no target mark"%j)
    g.press("form/3")
    expect(g.record[758]>0 and g.record[724]>0 and g.record[735]>0,"Three guards, but not three rings")

func tutorial()->void:
    var full:Vector2=g.ui.size
    for shape in [Vector2(1280,720),Vector2(1600,720),Vector2(1600,1200)]:
        for english in [false,true]:
            g.en=english
            g.ui.size=shape
            await fresh(50,2)
            g.press("split/2")
            g.press("formation")
            for step in [1,2,3,4]:
                g.tutorial_step=step
                await redraw()
                for key in ["split","draw_route","formation","group/0","group/1","split/1","form/0","form/1","form/2","form/3","tut_skip","tut_next"]:
                    var r:=region_of(key)
                    expect(r.size.x>0. and g.ui.under(r.get_center())==key,"Tutorial hides "+key+" at "+str(shape))
                    expect(Rect2(Vector2.ZERO,shape).encloses(r),"Outside "+key)
            g.tutorial_step=0
            g.form_open=false
    g.en=false
    g.ui.size=full
    await fresh(50,2)
    live(1.)
    var normal:int=g.record[0]
    g.tutorial_step=1
    live(1.)
    var slow:int=g.record[0]-normal
    g.tutorial_step=0
    expect(slow>normal*.2 and slow<normal*.5,"Tutorial pace %d / %d"%[slow,normal])

func observers()->void:
    await fresh(50,3,["spectate_mode","gene_mode","fog_mode"])
    expect(g.spectating() and g.see_all and g.record[34]==1,"Observer does not start on the overview")
    for key in ["split","stop","food","auto","draw_route","formation","power/0","gear","gene/%d"%g.record[621],"tact_pause","zoom","gesture_split"]:
        expect(region_of(key).size.x==0.,"Observer is offered "+key)
    for key in ["pause","all","speed","lock/0","lock/2","roll"]:expect(region_of(key).size.x>0.,"Observer misses "+key)
    for key in ["split","auto","power/0","form/1","stop","gene/2","draw_route","tact_pause"]:g.press(key)
    var mid:Vector2=g.ui.size*.5
    g.touch(mid,2,true)
    g.touch(mid,2,false)
    g.record=g.bridge.tide(4)
    expect(g.record[34]==1 and g.record[35]==1 and not g.draw_mode and not g.tactical_pause and not g.placing,"Observer gave an order")
    g.press("lock/2")
    expect(g.watching==2 and not g.see_all,"Cannot follow a team")
    var was:Vector2=g.pivot
    g.touch(mid,3,true)
    g.drag(mid+Vector2(-70,-20),3)
    g.drag(mid+Vector2(-150,-40),3)
    expect(g.pivot.x>was.x+4. and g.record[34]==1,"Drag does not pan")
    g.touch(mid+Vector2(-150,-40),3,false)
    var kept:Vector2=g.pivot
    live(.5)
    expect(g.pivot.distance_to(kept)<1.,"View snapped back at once")
    # Two fingers zoom here, there is no army to divide.
    var span:float=g.desired
    g.touch(mid+Vector2(-60,0),4,true)
    g.touch(mid+Vector2(60,0),5,true)
    g.drag(mid+Vector2(120,0),5)
    expect(g.desired<span and g.finger_slots.is_empty(),"Observer cannot zoom")
    g.touch(mid+Vector2(120,0),5,false)
    g.touch(mid+Vector2(-60,0),4,false)
    await fresh(50,2,["spectate_mode","conquest_mode"],1)
    for i in 40:
        if g.record[1]!=-1:break
        g.record=g.bridge.tide(240)
    g.refresh(.02)
    await redraw()
    expect(g.phase==g.FINAL and region_of("roll").size.x>0.,"Observer round has no result page")

func mist()->void:
    await fresh(50,2,["fog_mode"])
    expect(g.record[146]==1 and not g.record[553] and g.record[144]>0,"Fog shows a rival on the radar")
    g.press("lock/1")
    expect(g.record[104+5]==-1 and not g.info.is_empty(),"Chasing a rival nobody has seen")

func words()->void:
    await fresh(50,4,["king_mode","ally_mode","conquest_mode"])
    for english in [false,true]:
        g.en=english
        for king in [false,true]:
            var seen:={}
            for pair in [[0,2],[1,2],[2,0],[2,3]]:seen[g.fall_text(pair[0],pair[1],king)]=true
            expect(seen.size()==4,"Own, allied and rival losses read the same")
        for page in ["pause","final"]:
            g.phase=page
            await redraw()
        g.phase=g.PLAY
    g.en=false
    # Winner, then stronghold points, then troops.
    var row:PackedInt32Array=g.record
    for i in 4:
        row[64+80*i]=[0,900,40,0][i]
        row[820+i]=[12,30,180,90][i]
    g.ui.d=row
    var order:=[0,1,2,3]
    order.sort_custom(func(a,b):return g.ui.standing(a,b,2))
    expect(order==[2,3,1,0],"Stronghold table out of order "+str(order))
    row[632]=0
    g.ui.d=row
    order.sort_custom(func(a,b):return g.ui.standing(a,b,1))
    expect(order[0]==1 and order[1]==2,"Troop table out of order "+str(order))
    for cause in [1,3,4]:expect(not g.ui.cause_text(cause,0).is_empty() and not g.ui.cause_text(cause,-1).is_empty(),"No reason given")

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
    g.ui.size=root.get_visible_rect().size
    await routes()
    await menus()
    await planning()
    await tutorial()
    await observers()
    await mist()
    await words()
    print("Details · %d checks, errors %d"%[tests,failures])
    g.queue_free()
    await process_frame
    quit(1 if failures else 0)
