# SPDX-License-Identifier: GPL-3.0-or-later
## Reproduce all public battle cameras. This is a desktop test only.
extends SceneTree
var g
var failed:=false

func _initialize()->void:
    check.call_deferred()

func check()->void:
    var args:=OS.get_cmdline_user_args()
    g=load("res://fjord.tscn").instantiate()
    root.add_child(g)
    await process_frame
    if not g.ready_to_steer:
        quit(2)
        return
    g.sound.mute(true)
    g.frozen=true
    for q in range(1,args.size()):
        var id:=int(args[q])
        g.chosen=id
        g.home()
        for i in 7:
            var label:String=["full","detail","duel","melee","charge","crowd","frost"][i]
            g.survey(id,i)
            g.ui.queue_redraw()
            for f in 2:
                await process_frame
                RenderingServer.force_draw(false)
            var out_path:=args[0].path_join("%02d-"%id+label+".png")
            var img:=root.get_texture().get_image()
            if img.save_png(out_path)!=OK:failed=true
            var p:Vector2=g.chart_to_screen(g.focus)
            var aim:Vector2=g.focus+Vector2(17.,17.)
            var v:Vector2=g.chart_to_screen(aim)
            if absf(absf(v.x-p.x)-absf(v.y-p.y))>.006 or g.location(v).distance_to(aim)>.006:failed=true
            if i>=2:
                var snap:Array=g.chart.row.stills[label]
                if snap[0]!=g.record[9] or g.water.last_cell_count<1:failed=true
            print(id," ",label," ",g.focus," span=",g.camera.size," step=",g.record[9]," army=",g.water.last_cell_count," FX=",g.bursts.cast_count)
    quit(2 if failed else 0)
