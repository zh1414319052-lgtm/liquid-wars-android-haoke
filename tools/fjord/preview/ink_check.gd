# SPDX-License-Identifier: GPL-3.0-or-later
extends SceneTree
var g
var folder:String
var faults:=0
func _initialize()->void:run.call_deferred()
func ink(label:String,pos:Vector2,height:float)->void:
    g.aim_camera(pos,height,90.,true)
    g.pinned=true
    g.refresh(.027)
    var drops:=[]
    for i in range(760,820,5):
        if g.record[i+2]>=0:drops.append(Array(g.record.slice(i,i+5)))
    print(label," ",g.record[0]," ",g.record[64],"/",g.record[144]," beads ",g.water.tiles.visible_instance_count," active arcs ",g.water.last_contacts," ",drops)
    for i in 2:
        await process_frame
        RenderingServer.force_draw(false)
    var frame:=root.get_texture().get_image()
    if not frame or frame.save_png(folder.path_join(label+".png"))!=OK:faults+=1
func pass_time(ticks:int)->void:
    g.record=g.bridge.tide(ticks)
    g.refresh(maxf(.01,ticks*.007))
    g.presentation+=ticks*.007
func run()->void:
    folder=OS.get_cmdline_user_args()[0]
    g=load("res://fjord.tscn").instantiate()
    root.add_child(g)
    await process_frame
    g.sound.mute(true)
    g.frozen=true
    g.load_round(false,true)
    g.ui.visible=false
    var start:Vector2=g.army_pos(0)
    await ink("mass",start,111.)
    g.command(g.TRACK,1,0,0)
    for i in range(4):
        pass_time(71)
        await ink("swim%d"%i,g.army_pos(0),127.)
    var result:=false
    var old:=0
    for i in range(480):
        pass_time(17)
        if g.record[64]!=1000:
            await ink("contact",g.army_pos(0).lerp(g.army_pos(1),.5),124.)
            result=true
            break
    if result:
        for k in 12:
            pass_time(16)
            await ink("brawl%d"%k,g.army_pos(0) if g.record[64] else g.army_pos(1),163.)
    else:
        push_error("No contact")
        faults+=1
    g.queue_free()
    for i in 6:await process_frame
    print("Ink • done")
    quit(0 if not faults else 3)
