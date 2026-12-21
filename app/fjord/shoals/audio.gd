# SPDX-License-Identifier: GPL-3.0-or-later
extends Node
## Extra sounds use a bounded voice pool. Continuous conversion events never
## queue a sound per dot. The master device volume is never read or touched.
const Sheet=preload("res://shoals/soundtrack.gd")
const TIMBRES:=["gust","flame","sluice","hoist","prism","lift","shore","discovery","brace","beacon","honour"]
const CUES:=["tap","move","split","join","start","collect","rise","sink","ease","lock","warn","dash","spin","freeze","break","foam","win","lose"]
var clips:={}
var voices:Array[AudioStreamPlayer]=[]
var bed:=AudioStreamPlayer.new()
var wake:=AudioStreamPlayer.new()
var retreat:=AudioStreamPlayer.new()
var music_mix:=0
var wanted:=""
var current:=""
var previous_gain:=-80.
var crossfade:=0.
var drive:=0.
var align_time:=0.
var chime_delay:=0.
var family:=""
var enabled:=false
var playing_round:=false
var next_voice:=0
var next_power:=0
var duck:=.0
var serial:=0
var last_hits:=0
var last_epoch:=0
var wait_arc:=0.
var wait_voice:={}
var foam_delay:=0.
var rushing:=0.
var warning_voice:AudioStreamPlayer

func prepare()->void:
    var notes:Array[String]=["cache","arrive","forecast"]
    for n in 23:notes.append("power%02d"%n)
    for n in 4:notes.append("arc%d"%n)
    for n in 6:notes.append("switch%d"%n)
    for key in notes:clips[key]=load("res://audio/circuit/"+key+".wav")
    for key in CUES:
        clips[key]=load("res://audio/"+key+".wav")
    for key in TIMBRES:clips[key]=load("res://audio/atlas/"+key+".wav")
    var theme:=preload("res://audio/fjord.wav") as AudioStreamWAV
    theme.loop_mode=AudioStreamWAV.LOOP_FORWARD
    theme.loop_begin=0
    theme.loop_end=roundi(theme.get_length()*theme.mix_rate)
    bed.stream=theme
    bed.volume_db=-17.
    add_child(bed)
    add_child(wake)
    add_child(retreat)
    for i in 9:
        var voice:=AudioStreamPlayer.new()
        add_child(voice)
        voices.append(voice)

func location(index:int,profile:String="")->void:
    family=profile
    wanted=Sheet.THEME[clampi(index,0,59)]
    if index==0:wanted="orbit"
    if enabled and music_mix!=1:start_score()

func start_score()->void:
    if current==wanted and bed.playing:return
    var blend:=bed.playing
    if blend:
        retreat.stop()
        retreat.stream=bed.stream
        previous_gain=bed.volume_db
        retreat.volume_db=previous_gain
        retreat.play(bed.get_playback_position())
    bed.stop()
    wake.stop()
    wake.stream=null
    current=wanted
    drive=0.
    align_time=0.
    crossfade=.5 if blend else 0.
    if current.is_empty():
        bed.stream=preload("res://audio/fjord.wav")
    else:
        var base:="res://audio/atlas/"+current
        var score:=load(base+".ogg") as AudioStreamOggVorbis
        var pulse:=load(base+"-wake.ogg") as AudioStreamOggVorbis
        if not score or not pulse:
            push_error("Score unavailable for "+current)
            return
        score.loop=true
        pulse.loop=true
        bed.stream=score
        wake.stream=pulse
    bed.volume_db=-58. if blend else (-14. if playing_round else -17.)
    wake.volume_db=-72.
    bed.play()
    if wake.stream:wake.play()

func mute(disabled:bool,mix_preset:int=0)->void:
    music_mix=mix_preset
    enabled=not disabled
    if enabled and music_mix!=1:
        start_score()
    else:
        bed.stop()
        wake.stop()
        retreat.stop()
        retreat.stream=null
        crossfade=0.
    if disabled or music_mix==2:
        for v in voices:v.stop()

func _process(delta:float)->void:
    if not enabled:return
    chime_delay=maxf(0.,chime_delay-delta)
    if music_mix==1 or not bed.playing:return
    duck=maxf(.0,duck-delta)
    var level:=(-14. if playing_round else -17.)-rushing*2.-3.8*smoothstep(.0,.29,duck)
    if crossfade>0.:
        crossfade=maxf(0.,crossfade-delta)
        var portion:=crossfade*2.
        retreat.volume_db=previous_gain+linear_to_db(maxf(.001,portion))
        bed.volume_db=level+linear_to_db(maxf(.001,1.-portion))
        if crossfade==0.:
            retreat.stop()
            retreat.stream=null
    else:bed.volume_db=lerpf(bed.volume_db,level,clampf(delta*3.,0.,1.))
    if not wake.playing:return
    var target:=-61. if not playing_round else -26.+drive*14.
    wake.volume_db=lerpf(wake.volume_db,target,clampf(delta*4.,0.,1.))
    align_time+=delta
    if align_time>4.:
        align_time=0.
        var lead:=bed.get_playback_position()
        var lag:=absf(lead-wake.get_playback_position())
        if minf(lag,absf(bed.stream.get_length()-lag))>.049:wake.seek(lead)

func local_event(e:int)->bool:
    if e==18:cue("lift")
    elif e in [19,23]:cue("shore")
    elif e==20:cue("discovery")
    elif e==21:cue("beacon")
    elif e in [15,16,17,22]:
        if e!=17 and chime_delay>0.:return true
        chime_delay=.85
        if e==22:cue("brace")
        elif current=="kiln" and family not in ["cart","arc"]:cue("flame")
        elif family in ["portal","wave","arc","launch","track"]:cue("prism")
        elif family in ["wind","mist","slide"]:cue("gust")
        elif family in ["gate","rock","cart","spring"]:cue("hoist")
        else:cue("sluice")
    else:return false
    return true

func cue(what:String,level:=0.,pitch:=1.)->void:
    if not enabled or music_mix==2 or not clips.has(what):return
    if what in ["lock","ease","break","win","lose","hoist","flame","prism","honour"] and warning_voice and warning_voice.stream==clips["warn"]:
        warning_voice.stop()
    # Reserve a separate bank so a line of menu taps, footsteps or cracks
    # cannot steal the tail of an active ability.
    var main:=what in ["power04","power07","power20","power21","power22"]
    var v:=voices[6+next_power] if main else voices[next_voice]
    if main:
        next_power=(next_power+1)%3
        duck=.66
    else:next_voice=(next_voice+1)%6
    if what=="warn":warning_voice=v
    v.stream=clips[what]
    v.volume_db=-10. if what in ["tap","move","foam","spin"] else -6.5
    v.volume_db+=level
    v.pitch_scale=pitch
    if what in ["move","foam","collect"]:
        serial=(serial+1)%7
        v.pitch_scale=.953+serial*.016
    v.play()

func set_battle(in_play:bool)->void:
    playing_round=in_play
    duck=.0
    foam_delay=0.
    last_hits=0
    wait_voice.clear()
    last_epoch=-1
    wait_arc=0.
    if not in_play:drive=0.
    if not in_play:
        last_hits=0
        rushing=0.
        for v in voices:v.stop()

func battle_feed(s:PackedInt32Array,sounds:Array,dt:float,own:=0)->void:
    if not enabled or not playing_round:return
    if last_epoch!=s[8]:
        last_epoch=s[8]
        last_hits=0
        wait_voice.clear()
        wait_arc=0.
    var hits:=maxi(0,s[19]-last_hits)
    wait_arc-=dt
    if hits>0 and wait_arc<=.0:
        var rank:=0
        var ours:=false
        # Look at the current hops, not the round record. Only a live
        # nearby transfer steps the chord up. No queued droplet sounds.
        for j in range(s[62],s[63],8):
            if s[j+5]>=177 or s[j+6]<=0:continue
            if s[j+4]==own:
                rank=maxi(rank,s[j+6])
                ours=true
            elif not ours:rank=maxi(rank,mini(2,s[j+6]))
        if rank:
            var sound:=3 if rank>=6 else 2 if rank>=4 else 1 if rank>=2 else 0
            cue("arc%d"%sound,(-9. if ours else -16.5)-3.*duck,1.+minf(.19,hits*.013))
            wait_arc=.213 if ours else .413
    for voice in sounds:
        var key:String=voice[0]
        if int(wait_voice.get(key,-1))>s[0]:continue
        var level:=float(voice[2])
        if level< -4. and s[0]<int(wait_voice.get("periphery",-1)):continue
        var accent:String={"deny":"brace","store":"cache","ward":"lock"}.get(key,key)
        cue(accent,level)
        if level< -4.:wait_voice["periphery"]=s[0]+350
        wait_voice[key]=s[0]+(417 if key.begins_with("power") else 267)
    var target:=clampf(s[23]*.031+float(hits)*.142,0.,1.)
    var energy:=.11+.56*target+.21*clampf(s[29]/1700.,.0,1.)
    if s[39]<990000:energy+=.24*clampf(1.-(s[39]-s[0])/21000.,0.,1.)
    drive=lerpf(drive,clampf(energy,0.,1.),clampf(dt*(5. if energy>drive else 1.4),0.,1.))
    last_hits=s[19]

func _exit_tree()->void:
    mute(true)
    for voice in voices:voice.stream=null
    bed.stream=null
    wake.stream=null
    clips.clear()
