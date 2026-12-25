# SPDX-License-Identifier: GPL-3.0-or-later
extends SceneTree
var g
var folder:String
var faults:=0
var shot_count:=0
var visible_sets:PackedStringArray
var start:=0
func _initialize()->void:run.call_deferred()
func snap(label:String,focal:Vector2,height:float,console:bool=false)->void:
    g.ui.visible=console
    g.pinned=true
    g.aim_camera(focal,height,90.,true)
    g.refresh(0.)
    g.ui.queue_redraw()
    for k in 2:
        await process_frame
        RenderingServer.force_draw(false)
    var frame:=root.get_texture().get_image()
    if not frame or frame.save_png(folder.path_join(label+".png"))!=OK:faults+=1
    var budget:=[]
    for group in g.bursts.chains:budget.append(group.batch.visible_instance_count)
    print(label," ",g.record[0]," ",g.record[64],"/",g.record[144]," hole ",g.record[30]," cues ",g.bursts.current_events.size()," ",budget)
    shot_count+=1
func advance(ticks:int)->void:
    while ticks>0:
        var span:=mini(120,ticks)
        g.record=g.bridge.tide(span)
        g.presentation+=span*.007
        g.refresh(span*.007)
        ticks-=span
func at(ms:int)->void:
    advance(maxi(0,roundi((ms+start-g.record[0])/7.)))
func ready()->void:
    g.load_round(false,true)
    g.command(g.DEMO,1)
    g.ui.visible=false
    g.pinned=true
    g.guide_hand=-1.
    advance(47)
    start=g.record[0]
func use(n:int)->void:
    g.press("power/%d"%n)
    g.refresh(.0)
    start=g.record[0]
func want(name:String)->bool:return name in visible_sets or visible_sets.size()<2
func run()->void:
    visible_sets=OS.get_cmdline_user_args()
    folder=visible_sets[0]
    if "--fjord-test" in visible_sets:visible_sets.remove_at(visible_sets.find("--fjord-test"))
    g=load("res://fjord.tscn").instantiate()
    root.add_child(g)
    await process_frame
    if not g.ready_to_steer:quit(1);return
    g.sound.mute(true)
    g.frozen=true
    g.sides=4
    if want("black"):
        ready()
        g.command(g.ORDER,600,360,0)
        advance(586)
        use(2)
        for duration in [245,752,1311,1776,2387,3561,5360,7028,9511,10221,10863]:
            at(duration)
            await snap("hole%d"%duration,g.centre,258.)
            if duration in [1776,5360]:await snap("wide%d"%duration,g.centre,g.full_size(),true)
            if duration==3561:await snap("void",g.centre,152.)
    if want("ice"):
        ready()
        g.command(g.TRY_ITEM,11,2)
        use(0)
        for duration in [147,385,673,881,1299,2661]:
            at(duration)
            if duration<=1299:await snap("ice%d"%duration,g.army_pos(0),225.)
            await snap("victim%d"%duration,g.army_pos(1),177.)
            if duration in [385,881]:await snap("cold%d"%duration,g.centre,g.full_size(),true)
            if duration==385:await snap("repel",g.army_pos(2),187.)
    if want("cure"):
        ready()
        g.command(g.TRY_ITEM,2,1)
        advance(349)
        await snap("trapped",g.army_pos(0),183.)
        use(1)
        for duration in [98,235,423,692,1185,1602]:
            at(duration)
            await snap("cure%d"%duration,g.army_pos(0),208.)
        g.command(g.ORDER,579,350,0)
        advance(199)
        await snap("freed",g.army_pos(0),241.)
    if want("evap"):
        ready()
        g.command(g.TRY_ITEM,6,2)
        g.command(g.TRY_ITEM,16,3)
        advance(314)
        use(3)
        for duration in [120,308,469,705,1029,1485]:
            at(duration)
            if duration<1029:await snap("fire%d"%duration,g.army_pos(0),216.)
            await snap("singe%d"%duration,g.army_pos(1),187.)
            if duration==469:
                await snap("shield",g.army_pos(2),163.)
                await snap("charm",g.army_pos(3),163.)
                await snap("golden",g.centre,g.full_size(),true)
    if want("relic"):
        for k in 20:
            if k in [2,4,7]:continue
            ready()
            if k==15:g.command(g.TRY_ITEM,6,1)
            g.command(g.TRY_ITEM,k,0)
            advance(64)
            await snap("art%02d"%k,g.army_pos(0),194.)
            if k in [3,8]:
                g.command(g.RESOLVE,1 if k==8 else 600,360)
                advance(52)
                await snap("cast%02d"%k,g.army_pos(0),227.)
    if want("chaos"):
        ready()
        g.command(g.TRY_ITEM,6,1)
        use(0)
        use(2)
        use(1)
        use(3)
        at(450)
        await snap("chaos",g.centre,g.full_size(),true)
    g.queue_free()
    for k in 5:await process_frame
    print("Choreography • ",shot_count," frames, ",faults," errors")
    quit(0 if not faults else 3)
