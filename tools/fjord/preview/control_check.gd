# SPDX-License-Identifier: GPL-3.0-or-later
## Validate the actual HUD hit regions at representative stretched sizes.
extends SceneTree
var g
var mistakes:={}
var count:=0
var boxes:=0
var deadline:=0
var who:=""

func _initialize()->void:
    deadline=Time.get_ticks_msec()+180000
    run.call_deferred()

func _process(_dt:float)->bool:
    if Time.get_ticks_msec()>deadline:
        push_error("Incomplete control checks")
        quit(4)
    return false

func ensure(good:bool,label:String)->void:
    if not good and not mistakes.has(label):
        mistakes[label]=who
        push_error(who+" "+label)

func check(tag:String,needed:Array=[],empty:=false)->void:
    var ui=g.ui
    who="%s %s %s"%[tag,str(ui.size),"English" if g.en else "Chinese"]
    ui.queue_redraw()
    await process_frame
    RenderingServer.force_draw(false)
    count+=1
    var list:={}
    ensure(empty==ui.boxes.is_empty(),"Missing or blocked controls: "+tag)
    for item in ui.boxes:
        var p:Rect2=item[0]
        var cmd:String=item[1]
        list[cmd]=true
        boxes+=1
        ensure(Rect2(Vector2.ZERO,ui.size).grow(.1).encloses(p),"Outside "+cmd+" "+str(p))
        ensure(ui.under(p.get_center())==cmd,"Covered "+cmd+" by "+ui.under(p.get_center()))
        ensure(minf(p.size.x,p.size.y)>=46.,"Short target "+cmd+" "+str(p))
    for item in needed:ensure(list.has(item),tag+" missing "+item)
    if count==1 and ui.boxes.is_empty():
        quit(2)
        return

func run()->void:
    g=load("res://fjord.tscn").instantiate()
    root.add_child(g)
    g.frozen=true
    await process_frame
    if not g.desktop_test or not g.ready_to_steer:
        quit(2)
        return
    g.sound.mute(true)
    g.ui.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT)
    for shape in [Vector2(1600,720),Vector2(1600,900),Vector2(1600,1200),Vector2(1748,720)]:
        for lng in [false,true]:
            g.en=lng
            g.ui.size=shape
            await check("menu",["classic","play","item/20","select","sides/6","expedition","conquest","wifi","bluetooth","more"])
            g.press("select")
            for i in 5:
                g.press("notes/0")
                await check("maps",["selectmap/%d"%(g.tab*10+1),"survey/%d"%(g.tab*10+10),"notes/1"])
                g.press("notes/1")
                await check("tips",["selectmap/%d"%(g.tab*10+10),"notes/0"])
                ensure(g.ui.token_cache.size()==10,"Map tools missing")
                g.press("tab/1")
            g.back()
            g.press("options")
            await check("settings",["training","rules/4","rules/0","level/2","contrast","calm"])
            g.back()
            for k in g.book.BOOK:
                g.open_book(k)
                await check("book",["inspect","item/%d"%k,"try","cabinet"])
            g.open_book(20)
            await check("cast",["glimpse","try"])
            g.press("glimpse")
            await check("motion",["peak","slow","glass/1","scan","glimpse/1","back"])
            g.press("clean")
            await check("clean",[],true)
            g.back()
            g.back()
            g.press("sides/6")
            g.press("play")
            await check("match",["power/0","power/3","lock/5","gear","split","pause","radar"])
            g.press("split")
            await check("pair",["group/1","split/1"])
            g.press("split")
            await check("third",["group/2"])
            g.press("all")
            await check("overview",["all","lock/5","group/1"])
            g.press("pause")
            await check("pause",["home","options","resume","again"])
            g.press("item/20")
            await check("help",["back"])
            g.back()
            g.home()
            g.press("training")
            await check("practice",["restock","robots","gear"])
            g.press("gear")
            await check("activation",["trig/0","trig/1"])
            g.home()
            g.back()
            await check("exit",["exit","back"])
            g.back()
            print("controls ",shape," ",lng," states ",count," inputs ",boxes," issues ",mistakes.size())
    print("Controls · ",count," pages and ",boxes," buttons, issues ",mistakes.size())
    g.queue_free()
    await process_frame
    quit(1 if mistakes else 0)
