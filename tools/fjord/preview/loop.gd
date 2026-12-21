# SPDX-License-Identifier: GPL-3.0-or-later
## Same deployment and top-down view through every exit of the atlas.
extends SceneTree
var deadline:=0
var g
func _initialize()->void:
    deadline=Time.get_ticks_msec()+200000
    run.call_deferred()

func _process(_delta:float)->bool:
    if Time.get_ticks_msec()>deadline:
        push_error("Timed out in the atlas")
        quit(4)
    return false

func run()->void:
    g=load("res://fjord.tscn").instantiate()
    root.add_child(g)
    g.frozen=true
    await process_frame
    if not g.desktop_test or not g.ready_to_steer:
        quit(2)
        return
    var bins:=[0,0,0,0,0]
    var launches:=0
    var rotors:=0
    for n in range(1,51):
        var desc:Dictionary=g.roster(n)
        var a:Texture2D=load("res://shoals/tools/%02d.png"%n)
        if desc.is_empty() or not a or a.get_size()!=Vector2(208,208):
            push_error("Missing map token %d"%n)
            quit(3)
            return
        bins[int(desc.sides)-2]+=1
        g.chosen=n
        g.level=n%3
        g.quiet=n%2==0
        for count in range(2,7):
            g.sides=count
            g.starting=(n+1)%count
            if not g.load_round(false,false,true) or g.record[46]!=count*1000 or g.record[2]!=count or g.record[3]!=n or g.record[7]!=g.starting:
                push_error("Wrong opening on field %d teams %d"%[n,count])
                quit(5)
                return
            g.record=g.bridge.tide(19)
            g.refresh(.093)
            if not g.camera.global_basis.z.is_equal_approx(Vector3.UP) or g.water.last_cell_count!=g.record[18] or g.chart.gear.size()!=2 or g.chart.index!=n:
                push_error("Invalid presentation on %d"%n)
                quit(6)
                return
            launches+=1
        if g.chart.rotor:rotors+=1
        g.survey(n,1)
        if g.phase!=g.VIEW or g.focus.distance_to(g.chart.pt(7))>.25:
            push_error("Monument lens %d"%n)
            quit(7)
            return
        await process_frame
    g.queue_free()
    await process_frame
    if bins!=[10,10,10,10,10] or launches!=250:
        push_error("Unexpected roster %s"%str(bins))
        quit(8)
        return
    print("Classic • all 50 arenas · ",launches," starts and ",rotors," animated monuments")
    quit(0)
