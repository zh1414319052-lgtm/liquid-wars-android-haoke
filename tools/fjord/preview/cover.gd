# SPDX-License-Identifier: GPL-3.0-or-later
## One real battle moment without buttons, for the loading cover.
##   chart=20 still=duel out=/file.png [zoom=1.0]
extends SceneTree
var g
func _initialize()->void:
    run.call_deferred()
func run()->void:
    var opt:={"chart":"20","still":"duel","out":"/tmp/cover.png","zoom":"1.0","x":"0","y":"0"}
    for a in OS.get_cmdline_user_args():
        var kv:=a.split("=")
        if kv.size()==2:opt[kv[0]]=kv[1]
    g=load("res://fjord.tscn").instantiate()
    root.add_child(g)
    for i in 12:await process_frame
    var n:=int(opt.chart)
    var s:Array=g.roster(n).stills[opt.still]
    g.chosen=n
    g.sides=int(s[5]) if s.size()>5 else 2
    g.starting=int(s[4])
    g.level=1
    if not g.load_round(true,false,true):
        push_error("load failed")
        quit(3)
        return
    if opt.has("sides"):
        g.bridge.bay(n,int(opt.sides),1,21849,0,true)
    var left:=int(s[0])
    while left>0:
        g.record=g.bridge.tide(mini(20,left))
        left-=20
    g.set_process(false)
    g.aim_camera(Vector2(s[1]+float(opt.x),s[2]+float(opt.y)),float(s[3])*float(opt.zoom),90.,true)
    var t:float=g.record[0]*.001
    g.water.feed(g.record,g.bridge.ocean(),t)
    g.chart.turn(t,false,false)
    g.loot.tick(g.record,t,g.camera,false,false,true)
    g.bursts.step(g.record,g.camera,false)
    g.ui.visible=false
    await process_frame
    await process_frame
    RenderingServer.force_draw()
    root.get_texture().get_image().save_png(opt.out)
    quit(0)
