# SPDX-License-Identifier: GPL-3.0-or-later
extends SceneTree
var g
var errors:=0
var deadline:=0
func _initialize()->void:
    deadline=Time.get_ticks_msec()+105000
    test.call_deferred()

func ok(pass_test:bool,label:String)->void:
    if not pass_test:
        errors+=1
        push_error(label)

func _process(_dt:float)->bool:
    if Time.get_ticks_msec()>deadline:
        push_error("Close-up test stalled")
        quit(9)
    return false

func test()->void:
    g=load("res://fjord.tscn").instantiate()
    root.add_child(g)
    g.frozen=true
    await process_frame
    if not g.ready_to_steer or not g.desktop_test:
        push_error("Missing desktop simulation")
        quit(2)
        return
    g.sound.mute(true)
    var stop=g.reel
    var total:=0
    var longest:=0
    var memory:=0
    var ids:=[50]
    if "--extended" in OS.get_cmdline_user_args():ids=[50,2,16,41,49]
    for id in ids:
        g.enter_chart(id)
        g.press("sides/5")
        g.starting=3
        g.press("item/20")
        for k in g.Guide.SLOTS:
            var start:=Time.get_ticks_msec()
            g.press("glimpse" if k==20 else "glimpse/1")
            if stop.frame!=stop.PEAK or g.phase!=g.REEL:
                push_error("Cannot open special")
                quit(4)
                return
            longest=maxi(longest,Time.get_ticks_msec()-start)
            var origin:PackedInt32Array=g.record.duplicate()
            ok(g.record[0]==301 and g.record[2]==2 and g.record[3]==id and g.record[104]==1000,"Bad lens timing")
            ok(g.record[144]==(500 if k==7 else 1000) and (g.record[29] if k==22 else g.record[52+g.Guide.SLOTS.find(k)])>0,"Did not cast")
            ok(g.ui.scrub_frame(263.)==0 and g.ui.scrub_frame(g.ui.w-333.)==stop.END,"Broken timeline")
            g.press("slow")
            for frame in range(84):
                stop.step(g,.078)
                if frame%13==3:g.press("glass/%d"%int((frame/13)%3))
                ok(g.camera.basis.z.is_equal_approx(Vector3(0.,g.Relief.SE,g.Relief.CE)) and g.camera.projection==Camera3D.PROJECTION_ORTHOGONAL,"Camera tilt")
                if not stop.running:break
            ok(stop.frame==stop.END and not stop.running and g.record[0]==2205,"Did not reach end")
            memory=maxi(memory,stop.storage)
            ok(stop.storage<7200000,"Cache size")
            ok(g.bridge.bay(id,2,1,21849,0,true),"Fresh game")
            g.trial(k,true)
            var now:PackedInt32Array=g.bridge.tide(43)
            ok(now==origin,"Four tick cache differs from fresh 43-tick cast")
            # The blue channel accumulates a decaying wake at render time.
            # Compare with a fresh render at every matching sampling instant.
            ok(g.bridge.bay(id,2,1,21849,0,true),"Fresh field")
            g.trial(k,true)
            for j in stop.PEAK+1:
                var original:PackedInt32Array=g.bridge.tide(stop.ticks(j)-stop.ticks(j-1))
                var layer:PackedByteArray=g.bridge.ocean()
                ok(original==stop.shots[j],"Motion differs")
                ok(layer==stop.sheets[j].decompress(stop.screen_size,FileAccess.COMPRESSION_FASTLZ),"Lost field bits")
            for n in [35,3,43,60,10,79,6,13]:
                stop.jump(g,n)
                ok(g.record[0]==(4*n-1)*7 and g.record[18]==g.water.last_cell_count,"Seek lost troops")
            g.press("glass/0")
            g.press("peak")
            ok(g.record==origin,"Peak seek mismatch")
            g.press("clean")
            ok(stop.clean,"Cannot hide UI")
            g.press("clean")
            total+=1
            print("Close-up ",id," skill ",k," frames ",stop.shots.size()," bytes ",stop.storage)
        g.back()
        ok(g.phase==g.ITEMS and g.highlight==7 and stop.shots.is_empty() and stop.sheets.is_empty(),"Caption, memory or return page")
        g.back()
        ok(g.phase==g.LOBBY and g.sides==5 and g.starting==3 and g.chosen==id,"Leaked settings")
        g.press("play")
        var copy:PackedInt32Array=g.record.duplicate()
        g.press("pause")
        g.open_book(20)
        ok(not stop.begin(g,20) and g.record==copy,"Round replaced")
        g.back()
        g.home()
    g.queue_free()
    for i in 3:await process_frame
    print("Close-ups · ",total," tested, longest entry ",longest," ms, max cache bytes ",memory," errors ",errors)
    quit(0 if errors==0 else 5)
