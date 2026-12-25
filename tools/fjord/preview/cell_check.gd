# SPDX-License-Identifier: GPL-3.0-or-later
extends SceneTree
var g
var folder:=""
var ok:=true

func _initialize()->void:run.call_deferred()
func shot(label:String)->void:
    g.ui.queue_redraw()
    for i in 2:
        await process_frame
        RenderingServer.force_draw(false)
    var img:=root.get_texture().get_image()
    if img.save_png(folder.path_join(label+".png"))!=OK:ok=false
    var p:Vector2=g.chart_to_screen(g.focus)
    var r:=Vector2(13.,13.)
    var q:Vector2=g.chart_to_screen(g.focus+r)
    assert(maxf(absf(absf(p.x-q.x)-absf(p.y-q.y)),g.location(q).distance_to(g.focus+r))<.006)
    print(label," phase=",g.phase," elapsed=",g.record[0]," camera=",g.focus," cells=",g.water.last_cell_count," arcs=",g.water.last_contacts)
func run()->void:
    var args:=OS.get_cmdline_user_args()
    folder=args[0]
    g=load("res://fjord.tscn").instantiate()
    root.add_child(g)
    await process_frame
    if not g.ready_to_steer:
        quit(2)
        return
    g.sound.mute(true)
    g.frozen=true
    var id:=int(args[2]) if args.size()>=3 else 49
    if g.chosen!=id:
        g.chosen=id
        g.load_round(true)
    await shot("home")
    for count in [2,6]:
        var prefix:=str(count)+"-"
        g.sides=count
        g.load_round(false,false)
        g.guide_hand=-2.
        g.refresh(0.)
        await shot(prefix+"base")
        g.press("auto")
        var edge:=false
        for j in 134:
            g.record=g.bridge.tide(38)
            if g.record[1]!=-1:break
            if j==8:
                g.aim_camera(g.current_focus(),206.,90.,true)
                g.refresh(0.)
                await shot(prefix+"mid")
            if not edge and g.record[23]>=5 and g.record[19]>0:
                var s:PackedInt32Array=g.record
                var a:=s[63]-8
                while a>s[62] and s[a+6]<1:a-=8
                var pos:=Vector2(s[a],s[a+1])*.0625
                g.aim_camera(pos,84.,90.,true)
                g.refresh(0.)
                await shot(prefix+"charge")
                g.aim_camera(pos,169.,90.,true)
                g.refresh(0.)
                await shot(prefix+"arc")
                edge=true
            if j==22 or (edge and j>22):
                g.aim_camera(g.centre,g.full_size(),90.,true)
                g.refresh(0.)
                await shot(prefix+"full")
                if edge:break
    g.queue_free()
    for i in 4:await process_frame
    quit(0 if ok else 2)
