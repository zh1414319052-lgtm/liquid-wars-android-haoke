# SPDX-License-Identifier: GPL-3.0-or-later
## Rock eaten by the rock fang, seen close up and without buttons.
##   chart=50 out=/file.png [zoom=300] [rounds=10]
extends SceneTree
func _initialize()->void:
    run.call_deferred()
func run()->void:
    var opt:={"chart":"50","out":"/tmp/dig.png","zoom":"330","rounds":"10"}
    for a in OS.get_cmdline_user_args():
        var kv:=a.split("=")
        if kv.size()==2:opt[kv[0]]=kv[1]
    var g=load("res://fjord.tscn").instantiate()
    root.add_child(g)
    for i in 12:await process_frame
    g.chosen=int(opt.chart)
    g.sides=2
    g.starting=1500
    if not g.load_round(true,false,true):
        push_error("load failed")
        quit(3)
        return
    g.bridge.bay(g.chosen,2,1,21849,0,true)
    g.set_process(false)
    g.record=g.bridge.tide(20)
    var home:Vector2=g.army_pos(0)
    for i in int(opt.rounds):
        g.bridge.helm(g.TRY_ITEM,1,0,0)
        var to:=(home+Vector2.from_angle(i*2.4)*230.).clamp(Vector2.ONE*30.,g.chart.span-Vector2.ONE*30.)
        g.bridge.helm(1,int(to.x),int(to.y),0)
        for j in 14:g.record=g.bridge.tide(20)
    g.bridge.helm(1,int(home.x),int(home.y),0)
    for j in 20:g.record=g.bridge.tide(20)
    g.aim_camera(home,float(opt.zoom),90.,true)
    var t:float=g.record[0]*.001
    g.water.feed(g.record,g.bridge.ocean(),t)
    g.chart.turn(t,false,true)
    g.terrain_reset()
    g.chart.turn(t,false,true)
    g.loot.tick(g.record,t,g.camera,false,false,true)
    g.ui.visible=false
    for i in 3:await process_frame
    RenderingServer.force_draw()
    root.get_texture().get_image().save_png(opt.out)
    quit(0)
