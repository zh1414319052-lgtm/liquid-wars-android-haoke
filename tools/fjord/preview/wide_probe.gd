# SPDX-License-Identifier: GPL-3.0-or-later
## Look at one wide chart in motion. Arguments after `--`:
##   chart=20 sides=4 steps=300 view=play|third|entire at=x,y order=x,y out=/dir
extends SceneTree
var g
func _initialize()->void:
    run.call_deferred()
func shot(path:String)->void:
    await process_frame
    await process_frame
    RenderingServer.force_draw()
    root.get_texture().get_image().save_png(path)
func run()->void:
    var opt:={"chart":"20","sides":"4","steps":"300","view":"play","out":"/tmp","units":"1500","tag":"a"}
    for a in OS.get_cmdline_user_args():
        var kv:=a.split("=")
        if kv.size()==2:opt[kv[0]]=kv[1]
    g=load("res://fjord.tscn").instantiate()
    root.add_child(g)
    for i in 12:await process_frame
    g.chosen=int(opt.chart)
    g.sides=int(opt.sides)
    if not g.load_round(false,false,true):
        push_error("load failed")
        quit(3)
        return
    g.quiet=false
    if opt.has("order"):
        var p:PackedStringArray=opt.order.split(",")
        g.command(g.ORDER,int(p[0]),int(p[1]),0)
    var seen:=[]
    var left:=int(opt.steps)
    var n:=0
    var every:=int(opt.get("every","0"))
    var strip:=0
    while left>0:
        g.record=g.bridge.tide(mini(20,left))
        left-=20
        n+=1
        if every and n%every==0:
            var c:Vector2=g.army_pos(0)
            g.set_process(false)
            g.aim_camera(c,float(opt.view) if opt.view.is_valid_float() else 260.,90.,true)
            var now:float=g.record[0]*.001
            g.water.feed(g.record,g.bridge.ocean(),now)
            g.chart.turn(now,false,false)
            g.loot.tick(g.record,now,g.camera,false,false,true)
            g.bursts.step(g.record,g.camera,false)
            g.ui.queue_redraw()
            await shot(opt.out+"/strip_%s%d.png"%[opt.tag,strip])
            strip+=1
        if n%8==0:
            var c:Vector2=g.army_pos(0)
            seen.append("%d,%d h%.0f"%[c.x,c.y,g.Relief.at(c.x,c.y)])
    print("track ",seen)
    g.set_process(false)
    var target:Vector2=g.army_pos(0)
    if opt.has("at"):
        var p:PackedStringArray=opt.at.split(",")
        target=Vector2(float(p[0]),float(p[1]))
    var span:float=g.starting_span(g.sides,g.record[38])
    if opt.view=="third":span=g.full_size()
    if opt.view=="entire":
        span=g.entire()
        target=g.centre
    if opt.view.is_valid_float():span=float(opt.view)
    # The same stop at the coast as during play.
    var hw:float=span*g.aspect()*.5
    var hh:float=span*.5/g.Relief.SE
    var spare:float=48.+span*.09
    target.x=clampf(target.x,minf(g.centre.x,hw-spare),maxf(g.centre.x,g.chart.span.x+spare-hw))
    target.y=clampf(target.y,minf(g.centre.y,hh-spare),maxf(g.centre.y,g.chart.span.y+spare-hh))
    g.aim_camera(target,span,90.,true)
    g.see_all=opt.view in ["third","entire"]
    var t:float=g.record[0]*.001
    g.water.feed(g.record,g.bridge.ocean(),t)
    g.chart.turn(t,false,false)
    g.loot.tick(g.record,t,g.camera,false,false,true)
    g.bursts.step(g.record,g.camera,false)
    g.ui.queue_redraw()
    print("span ",span," full ",g.full_size()," size ",g.ui.size," cells ",g.record[18]," cols ",g.record[16])
    await shot(opt.out+"/probe_"+opt.tag+".png")
    g.leave() if g.has_method("leave") else null
    quit(0)
