# SPDX-License-Identifier: GPL-3.0-or-later
## Pictures of the zoom button and a three-way split at each view.
extends SceneTree
var g
func _initialize()->void:
    run.call_deferred()
func shot(path:String)->void:
    g.ui.queue_redraw()
    await process_frame
    await process_frame
    RenderingServer.force_draw()
    root.get_texture().get_image().save_png(path)
func live(seconds:float)->void:
    g.frozen=false
    while seconds>0.:
        g._process(.05)
        seconds-=.05
    g.frozen=true
func run()->void:
    var out:=OS.get_cmdline_user_args()[-1]
    g=load("res://fjord.tscn").instantiate()
    root.add_child(g)
    for i in 12:await process_frame
    g.set_process(false)
    g.frozen=true
    g.chosen=20
    g.sides=4
    g.gesture_split=true
    g.load_round(false,false,true)
    live(2.)
    await shot(out+"/zoom0.png")
    for step in 3:
        for e in g.ui.boxes:
            if e[1]=="zoom":
                g.touch(e[0].get_center(),3,true)
                g.touch(e[0].get_center(),3,false)
                break
        live(.8)
        var mid:Vector2=g.ui.size*.5
        for k in 3:g.touch(mid+[Vector2(-230,-70),Vector2(190,90),Vector2(40,-130)][k],20+k,true)
        live(2.4)
        await shot(out+"/zoom%d.png"%(step+1))
        for k in [2,1,0]:g.touch(g.touches[20+k],20+k,false)
        live(.4)
    g.phase=g.OPTIONS
    g.opt_tab=1
    await shot(out+"/zoom4.png")
    g.en=true
    g.gesture_split=false
    await shot(out+"/zoom5.png")
    quit(0)
