# SPDX-License-Identifier: GPL-3.0-or-later
## A short, seekable close-up for the four active powers. Uses the same native
## cast, cooldowns, collision and effect passes as the live practice round.
## This is entered from the lobby only, never in the middle of a game.
extends RefCounted
const END:=79
const PEAK:=11
const RATE:=.35
const MAX_TICKS:=315
const SPAN:=MAX_TICKS*.007
var shots:Array[PackedInt32Array]=[]
var sheets:Array[PackedByteArray]=[]
var screen_size:=0
var frame:=-1
var seconds:=.0
var clean:=false
var running:=false
var angle:=0
var loaded:=-1
var seek:=-1
var storage:=0

func clear()->void:
    shots.clear()
    sheets.clear()
    frame=-1
    clean=false
    running=false
    seconds=.0
    angle=0
    loaded=-1
    seek=-1
    storage=0

func begin(g,k:int)->bool:
    if g.return_gallery!=g.LOBBY or not k in g.Guide.SLOTS or g.chart.index!=g.chosen:return false
    if not g.bridge.bay(g.chosen,2,1,21849,0,true):return false
    clear()
    g.change(g.REEL)
    g.water.clear()
    g.terrain_reset()
    g.sound.set_battle(false)
    g.highlight=k
    g.trial(k,true)
    g.info=""
    g.info_until=0.
    loaded=k
    jump(g,PEAK)
    return frame>=0

func ticks(n:int)->int:return maxi(0,n*4-1)

func index_at(s:float)->int:
    return clampi(roundi((s/.007+1.)*.25),0,END)

func jump(g,n:int)->void:
    running=false
    seconds=ticks(clampi(n,0,END))*.007
    show_frame(g,clampi(n,0,END))

func toggle(g)->void:
    if running:
        running=false
        return
    if frame==END or frame==PEAK:jump(g,0)
    if frame==0:g.sound.cue("power%02d"%loaded,-2.,.93)
    running=true

func step(g,dt:float)->void:
    if seek>=0:
        jump(g,seek)
        seek=-1
    if not running:return
    seconds=minf(SPAN,seconds+dt*RATE)
    var at:=index_at(seconds)
    if at!=frame:show_frame(g,at)
    if seconds>=SPAN:running=false

func show_frame(g,n:int)->void:
    # Each stop retains packed simulation data and a lossless sparse
    # field, never a rendered image. Release all samples upon leaving.
    while shots.size()<=n:
        var j:=shots.size()
        var s:PackedInt32Array=g.bridge.tide(ticks(j)-ticks(j-1))
        var data:PackedByteArray=g.bridge.ocean()
        if s.size()<832 or s[0]!=ticks(j)*7 or data.size()!=g.water.wide*g.water.tall*4+g.water.COUNT:
            g.back()
            return
        screen_size=data.size()
        var compact:=data.compress(FileAccess.COMPRESSION_FASTLZ)
        storage+=s.size()*4+compact.size()
        shots.append(s)
        sheets.append(compact)
    g.record=shots[n]
    var t:float=g.record[0]*.001
    var centre:Vector2=g.army_pos(0)
    var span:=162.
    if angle==1:
        centre=g.centre if loaded==22 else g.army_pos(1)
        span=245. if loaded==22 else 198.
    elif angle==2:
        centre=g.centre
        span=g.entire()
    g.aim_camera(centre,span,90.,true)
    if frame<0 or n<frame:
        g.bursts.reset()
        g.loot.reset()
        g.bursts.step(shots[0],g.camera,g.quiet)
    var pixels:=sheets[n].decompress(screen_size,FileAccess.COMPRESSION_FASTLZ)
    g.water.feed(g.record,pixels,t)
    g.chart.turn(t,g.quiet,false)
    g.loot.tick(g.record,t,g.camera,g.quiet,false,true)
    g.bursts.step(g.record,g.camera,g.quiet)
    frame=n
