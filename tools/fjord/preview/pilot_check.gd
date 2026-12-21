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
    print(label," phase=",g.phase," time=",g.record[0]," terrain=",g.chart.index," camera=",g.focus," buttons=",g.ui.boxes.size())
func run()->void:
    folder=OS.get_cmdline_user_args()[0]
    g=load("res://fjord.tscn").instantiate()
    root.add_child(g)
    await process_frame
    if not g.ready_to_steer:
        quit(2)
        return
    g.sound.mute(true)
    g.frozen=true
    await shot("home")
    g.open_book(20)
    await shot("freeze")
    g.open_book(18)
    g.cabinet.roll(Vector2(-.28,.21))
    await shot("cape")
    g.back()
    g.press("options")
    await shot("settings")
    g.back()
    g.press("select")
    await shot("atlas")
    g.survey(49,0)
    await shot("full")
    g.survey(49,1)
    await shot("near")
    g.press("play")
    await shot("opening")
    g.press("auto")
    for j in 9:g.record=g.bridge.tide(214)
    g.guide_hand=-1.
    g.whole()
    g.aim_camera(g.pivot,g.desired,g.pitch,true)
    g.refresh(0.)
    await shot("battle")
    g.local_view()
    g.aim_camera(g.current_focus(),211.,90.,true)
    g.refresh(0.)
    await shot("local")
    g.press("pause")
    await shot("pause")
    g.press("training")
    g.press("power/2")
    g.refresh(0.)
    await shot("practice")
    g.press("auto")
    for j in 52:
        g.record=g.bridge.tide(240)
        if g.record[1]!=-1:break
    g.refresh(0.)
    await shot("late")
    g.queue_free()
    for i in 6:await process_frame
    print("Pilot • end")
    quit(0 if ok else 2)
