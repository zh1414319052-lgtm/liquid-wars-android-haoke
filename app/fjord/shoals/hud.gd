# SPDX-License-Identifier: GPL-3.0-or-later
extends "res://shoals/ink.gd"
const Guide=preload("res://shoals/relics.gd")
const Vault=preload("res://shoals/vault.gd")
const Roster=preload("res://shoals/roster.gd")
const Notes=preload("res://shoals/field_notes.gd")
const DUSK=Color("031323")
const GOLD=Color("ffca6b")
const SOFT_EDGE=Color("93ced246")
const SUNSET=Color("ff8056")
const SKYLINE=Color("172e44")
const GLASS=Color("071c2fed")
var d:=PackedInt32Array()
var radar:=Rect2()
var t:=0.
var crop:=0.
var time_cache:={}
var fold:=0.
var edge:=ShaderMaterial.new()
var tag_centres:=PackedVector2Array()
# A marker is presentation only. Keep it away from nearby markers, the
# minimap and the edge controls even when all squads have one position.
func free_marker(point:Vector2)->bool:
    if point.y>h-171. and point.x>w-224.:return false
    if point.y>h-159. and point.x<562.:return false
    if point.x<161. and point.y<(277. if game.lab else 144.):return false
    if point.y<150. and absf(point.x-w*.5)<w*.32:return false
    for used in tag_centres:
        if absf(point.x-used.x)<60. and absf(point.y-used.y)<50.:return false
    return true

func next_marker(preferred:Vector2)->Vector2:
    var low:=Vector2(37.,111.)
    var high:=Vector2(w-37.,h-98.)
    var here:=preferred.clamp(low,high)
    # Prefer right and down until a boundary rejects that candidate.
    # Crossing the camera centre must not swap the order of A / B / C.
    if free_marker(here):return here
    for radius in range(1,5):
        # Horizontal separation first. A fixed order prevents rapid flips
        # between two nearly equal positions at a point of contact.
        var step:=Vector2(64.*radius,53.*radius)
        for offset in [Vector2.RIGHT,Vector2.LEFT,Vector2.DOWN,Vector2.UP,Vector2.ONE,Vector2(-1.,1.)]:
            var point:Vector2=(here+step*offset).clamp(low,high)
            if free_marker(point):return point
    return here


func edge_clearance()->void:
    var id:int=game.active_drag
    if game.phase=="play" and not game.placing and not game.chooser and id>=0 and game.touch_buttons.get(id) in ["","aim"] and game.tracked.has(id):
        var point:Vector2=game.touches[id]
        if point.y<180. or point.y>h-247.:
            if not edge.shader:edge.shader=preload("res://shoals/edge.gdshader")
            edge.set_shader_parameter("drag",Vector4(point.x,point.y,w,h))
            if material!=edge:material=edge
            return
    if material:material=null

var sheet_id:=-1
var sheet_cache:Dictionary={}
var token_cache:Dictionary={}
var charm_number:=-1
var charm_image:Texture2D

func local_charm(number:int,spot:Vector2,diameter:float,charged:=true)->void:
    if number!=charm_number:
        charm_number=number
        charm_image=load("res://shoals/tools/%02d.png"%number)
    if charm_image:
        var tint:=Color.WHITE if charged else Color(.66,.72,.87,.58)
        draw_texture_rect(charm_image,Rect2(spot-Vector2.ONE*diameter*.5,Vector2.ONE*diameter),false,tint)


func _draw()->void:
    if not game or game.record.size()<832:return
    initialise()
    edge_clearance()
    d=game.record
    t=game.presentation
    crop=(h-720.)*.5
    if game.phase!="atlas" and sheet_id!=-1:
        token_cache.clear()
        sheet_cache.clear()
        sheet_id=-1
    match game.phase:
        "lobby":lobby()
        "atlas":atlas()
        "play":
            if game.placing:
                radar=Rect2()
                well_sight()
            else:
                field_labels()
                console()
                guarded_touch()
        "pause":pause_panel()
        "final":result()
        "options":options()
        "items":catalogue()
        "cabinet":cabinet_view()
        "exit":confirm()
        "survey":pass
        "glimpse":view_spell()
    if game.opening:
        darken(.73)
        var at:=Vector2(w*.5,h*.5)
        var box:=Rect2(at-Vector2(258,58),Vector2(516,116))
        cut_panel(box,DUSK,Color(ally,.69),22.,1.6)
        var pos:=at-Vector2(196.,0.)
        for i in 6:
            var r:=float(i)*TAU/6.
            var gain:=1.-.67*(.5+.5*cos(t*6.4-r))
            chip(pos+Vector2.from_angle(r)*22.,7.,Color(ally,gain))
        txt(lang("正在载入","Loading")+"   "+title_for(game.opening),at.x+37.,at.y,25,LIGHT,1,true,377)
        return
    if game.info_until>t and not game.info.is_empty() and game.phase!="survey":
        var msg:String=game.info
        var breadth:=maxf(170.,minf(w*.61,fontwidth(msg,22)+64.))
        # Keep the world-space emblem and the rally point unobstructed.
        var bar:=h*.214
        var playing:bool=game.phase=="play"
        if playing and not game.urgent:
            bar=69. if d[24]==0 else 146.
        var r:=Rect2(w*.5-breadth*.5,bar,breadth,39. if playing else 50.)
        panel(r,Color("0217298f" if playing else "021729e7"),Color(SUNSET if game.urgent else SOFT,.33),20)
        label(msg,r.get_center(),19 if playing else 22,SUNSET if game.urgent else LIGHT,breadth-28.)

func title_for(k:int)->String:
    return Roster.ARENAS[k].title if game.en else Roster.ARENAS[k].name

func time_label(sec:int)->String:
    if sec<0 or sec>9999:return lang("无限","Open")
    if not time_cache.has(sec):time_cache[sec]="%02d:%02d"%[int(sec/60),sec%60]
    return time_cache[sec]

func chip(p:Vector2,r:float,tone:Color,outline:=Color.TRANSPARENT,thickness:=1.2)->void:
    var pts:=PackedVector2Array()
    for j in 6:pts.append(p+r*Vector2.from_angle(j*PI/3.))
    draw_colored_polygon(pts,tone)
    if outline.a>.01:
        pts.append(pts[0])
        draw_polyline(pts,outline,thickness,true)

func badge(p:Vector2,n:int,r:float)->void:
    var c:Color=game.water.tint[n]
    chip(p,r*1.12,c.darkened(.61),Color(c,.59),r*.15)
    chip(p,r*.883,c.darkened(.287),c.lightened(.39),r*.137)
    chip(p,r*.466,c.lightened(.52))

func cut_panel(rect:Rect2,fill:Color,line:Color,k:=12.,width:=1.6)->void:
    var a:=rect.position
    var b:=rect.end
    var contour:=PackedVector2Array([a+Vector2(k,0.),Vector2(b.x,a.y),b-Vector2(0.,k),b-Vector2(k,0.),Vector2(a.x,b.y),a+Vector2(0.,k)])
    draw_colored_polygon(contour,fill)
    contour.append(contour[0])
    draw_polyline(contour,line,width,true)

func bolt(p:Vector2,r:float,tone:Color)->void:
    var q:=PackedVector2Array()
    for point in [Vector2(.13,-.91),Vector2(-.65,.12),Vector2(-.09,.12),Vector2(-.35,.95),Vector2(.74,-.16),Vector2(.16,-.16),Vector2(.52,-.91)]:
        q.append(p+point*r)
    draw_colored_polygon(q,tone)

func lobby()->void:
    draw_texture_rect(shade,Rect2(0,0,w*.752,h),false)
    draw_texture_rect(bottom,Rect2(0,h-146,w,146),false)
    var y:=crop
    var x:=w*.058
    var tint:=Color("7cdeff")
    var logo:=Vector2(x+18,y+61)
    for j in 3:
        var p:=logo+Vector2.from_angle(PI*.5+j*TAU/3+.064*sin(t*.91)*float(not game.quiet))*12.
        badge(p,[1,0,2][j],10.5)
    txt("LIQUID  WARS",x+58,y+61,23,tint)
    var size_title:=76 if game.en else 87
    txt(lang("液态战争","Liquid Wars"),x-3,y+150,size_title,Color("124995"),0,true,430.)
    txt(lang("液态战争","Liquid Wars"),x-3,y+144,size_title,LIGHT,0,true,430.)
    var x_tag:=x+minf(430.,fontwidth(lang("液态战争","Liquid Wars"),size_title))+21.
    txt("3D",x_tag,y+117,38,GOLD)
    txt(lang("吞下道具，放出超能力，活到最后。","Eat power-ups. Unleash powers. Be the last colour."),x+3,y+219,24,SOFT,0,false,560.)
    var btnx:=x+2
    var span:=487.
    var mapbox:=Rect2(btnx,y+262,span,68.)
    cut_panel(mapbox,Color("0b203cde"),Color("658cbacc"),14.)
    round_icon("flag",Vector2(btnx+32,mapbox.get_center().y),17.,GOLD)
    txt(title_for(game.chosen),btnx+64,mapbox.get_center().y,25,LIGHT,0,true,260)
    txt(lang("选地图","Maps"),btnx+430,mapbox.get_center().y,20,SOFT,2,false)
    round_icon("forward",Vector2(btnx+453,mapbox.get_center().y),13.,SOFT)
    region(mapbox,"select")
    txt(lang("阵营","Teams"),btnx,y+381,21,SOFT)
    for j in 5:
        var side:=j+2
        var r:=Rect2(btnx+86+j*82,y+351,73.,60.)
        var pick:bool=game.sides==side
        if pick:
            cut_panel(r,Color("143e79"),tint,12.,2.)
            txt(str(side),r.get_center().x,r.get_center().y,27,tint,1)
        else:
            cut_panel(r,Color("0e223ee6"),Color("536e91a2"),12.)
            txt(str(side),r.get_center().x,r.get_center().y,26,LIGHT,1)
        region(r.grow(3.),"sides/%d"%side)
    var button_rect:=Rect2(btnx,y+432,span,81)
    cut_panel(Rect2(button_rect.position+Vector2(0,6),button_rect.size),Color("2254a9"),Color("267bd4"),18.)
    cut_panel(button_rect,Color("52d5ff") if not "play" in game.touch_buttons.values() else Color("33a3e3"),Color("beffff"),18.)
    var center:=button_rect.get_center()
    round_icon("play",center-Vector2(98 if not game.en else 117,0),18.,NAVY)
    txt(lang("开始混战","Start battle"),center.x+14.,center.y,32,NAVY,1)
    region(button_rect,"play")
    if not game.desktop or game.desktop_test:
        # These launch the original Android modes, independent of the selected atlas map.
        for j in 2:
            var mode:=Rect2(btnx+253.*j,y+537.,234.,64.)
            var key:String=["expedition","conquest"][j]
            var accent:Color=JADE if j==0 else HONEY
            var pressed:bool=key in game.touch_buttons.values()
            cut_panel(mode,Color("143f5bf6") if pressed else Color("0a2038eb"),Color(accent,.80 if pressed else .51),11.,1.5)
            var point:=mode.get_center()
            var title:String=lang("3D 远征","3D Expedition") if j==0 else lang("据点争夺","Conquest")
            round_icon("anchor" if j==0 else "flag",Vector2(mode.position.x+35,point.y),17.5,accent)
            txt(title,point.x+17.,point.y,23,LIGHT,1,true,154.)
            region(mode,key)
    for j in 2:
        var box:=Rect2(btnx+253.*j,y+621.,234.,58.)
        var middle:=box.get_center()
        if j==0:emblem(20,Vector2(middle.x-61.,middle.y),47.)
        else:round_icon("manual",Vector2(middle.x-61.,middle.y),17.,HONEY)
        txt([lang("道具图鉴","Powers"),lang("经典 2D","Retro 2D")][j],middle.x+15.,middle.y,22,LIGHT,1,true,130.)
        region(box.grow(5.),["item/20","classic"][j])
    rule(btnx+241.,y+648,2.,EDGE)
    icon_button("options",Vector2(w-62.,58.),"gear")
    icon_button("sound",Vector2(w-138.,58.),"mute" if game.muted else "sound")
    if not game.desktop or game.desktop_test:
        var gap:=clampf((w-196.-x-234.)/3.,109.,185.)
        var links:=[lang("经典大厅","Classic hall"),lang("局域网联机","LAN play"),lang("蓝牙联机","Bluetooth")]
        for j in 3:
            var box:=Rect2(w-184.-gap*(3-j),29.,gap-12.,58.)
            var route:String=["more","wifi","bluetooth"][j]
            var glint:Color=[HONEY,JADE,SKY][j]
            cut_panel(box,Color("174768f5") if route in game.touch_buttons.values() else Color("06192ff1"),Color(glint,.68),12.,1.6)
            round_icon("hall" if j==0 else route,Vector2(box.position.x+26.,58.),15.8,glint)
            txt(links[j],box.get_center().x+17.,58.,21,LIGHT,1,true,box.size.x-53.)
            region(box.grow(3.),route)
    var off:=w-73.
    var scene:Dictionary=game.chart.row
    if game.scenery:
        var names:String=(scene.tool if game.en else scene.kit)+"    /    "+(scene.danger if game.en else scene.trap)
        var width:=minf(419.,fontwidth(names,24))
        local_charm(game.chosen,Vector2(off-width-47.,h-85.),62.)
        txt(names,off,h-85.,24,LIGHT,2,true,419.)
    else:txt(lang("地图机关已关","Local traps off"),off,h-82,24,LIGHT,2)
    txt(lang("轻点查看地形、交锋和大招","Tap for terrain, battles and powers"),off,h-42,18,SOFT,2,false)
    region(Rect2(w*.51,111.,w*.49,h-111.),"survey/%d"%game.chosen)

func darken(alpha:=.85)->void:
    draw_rect(Rect2(0,0,w,h),Color(DUSK,alpha))

func header(zh:String,en:String)->void:
    icon_button("back",Vector2(65,54),"back")
    txt(lang(zh,en),119,53,32,LIGHT)
func catalogue()->void:
    darken(.96)
    var k:int=game.highlight
    var c:=Color(Vault.TONES[k])
    var j:=Vault.BOOK.find(k)
    header("道具图鉴","Powers")
    var v:=Vector2(w*.295,crop+328.)
    var radius:=204.
    var glyph:=game.cabinet.get_texture() as Texture2D
    for m in range(9,0,-1):
        disc(v,radius*(.78+.062*m),Color(c,.009))
    ring(v,205.,Color(c,.159),1.6)
    for a in 12:
        var radial:=Vector2.from_angle(a*PI/6.)
        draw_line(v+radial*209.,v+radial*(222 if a%3==0 else 214),Color(c,.6),1.45,true)
    if glyph:draw_texture_rect(glyph,Rect2(v-Vector2.ONE*196,Vector2.ONE*392),false)
    region(Rect2(v-Vector2.ONE*226,Vector2.ONE*452),"inspect")
    icon_button("nextitem/-1",v-Vector2(274,0),"back")
    icon_button("nextitem/1",v+Vector2(274,0),"forward")
    txt(lang("拖动旋转  ·  双指缩放  ·  轻点复位","Drag to rotate   /   Pinch to zoom   /   Tap to reset"),v.x,v.y+254,18,SOFT,1,false,512.)
    var x:=w*.538
    var span:=w-x-110.
    txt("%02d    /    23"%[j+1],w-288.,54.,21,SOFT,2)
    button("cabinet",Rect2(w-243.,25.,199.,60.),lang("全部道具","All items"),false,"manual",21)
    var type_label:=Guide.kind(k,game.en)
    var extent:=fontwidth(type_label,19)+37.
    panel(Rect2(x,crop+125.,extent,39.),Color(c,.136),Color(c,.51),18)
    txt(type_label,x+18,crop+144.,19,c)
    txt(Guide.title(k,game.en),x,crop+223,54,LIGHT,0,true,span)
    var pair:Array=Guide.USES[k]
    var offset:=2 if game.en else 0
    var y:=lines(pair[offset],Vector2(x,crop+304),span,25,LIGHT,2)
    rule(x,y+7,span,Color(SOFT,.22))
    lines(pair[offset+1],Vector2(x,y+46),span,21,SOFT,2)
    var ok:bool=game.return_gallery==game.LOBBY or game.lab
    if ok:button("try",Rect2(x,crop+497,293,72),lang("进场试用","Try in battle"),true,"play",24)
    else:button("back",Rect2(x,crop+497,272,72),lang("返回对局","Back to battle"),true,"back",23)
    if game.return_gallery==game.LOBBY and k in Guide.SLOTS:
        button("glimpse",Rect2(x+313,crop+497,minf(230.,span-313.),72),lang("慢放特写","Slow motion"),false,"",22)
    var bottom_y:=h-62.
    var width:=minf(77.,(w-108.)/18.)
    # A movable window keeps every touch target at least 65 points wide.
    var start:=clampi(j-8,0,5)
    var left:=(w-width*18.)*.5
    for index in 18:
        var id:int=Vault.BOOK[index+start]
        var p:=Vector2(left+(index+.5)*width,bottom_y)
        if id==k:
            disc(p,width*.48,Color(c,.16))
            ring(p,width*.476,c)
        emblem(id,p,width*.84 if id==k else width*.747,1. if id==k else .89)
        region(Rect2(p-Vector2(width*.5,38.),Vector2(width,76.)),"item/%d"%id)

func atlas()->void:
    # Keep texture objects alive through the renderer's deferred draw.
    if sheet_id!=game.tab:
        sheet_cache.clear()
        token_cache.clear()
        sheet_id=game.tab
        for j in 10:
            var card:int=1+sheet_id*10+j
            var resource:="res://shoals/cards/%02d.webp"%card
            if ResourceLoader.exists(resource):sheet_cache[card]=load(resource)
    darken(.97)
    header("选择地图","Choose a map")
    var flip:bool=game.field_notes
    option("notes/0",Rect2(w-518.,24.,184.,62.),lang("地形","Terrain"),not flip)
    option("notes/1",Rect2(w-316.,24.,230.,62.),lang("道具与陷阱","Gear and traps"),flip)
    if flip and token_cache.is_empty():
        for j in 10:
            var n:int=1+sheet_id*10+j
            token_cache[n]=load("res://shoals/tools/%02d.png"%n)
    var m:=w*.051
    var width:=(w-2*m-64)/5.
    var y:=crop+123.
    for i in 10:
        var n:int=game.tab*10+i+1
        if Roster.ARENAS[n].is_empty():continue
        var r:=Rect2(m+(width+16.)*(i%5),y+int(i/5)*224.,width,207.)
        var c:=ally if game.chosen==n else Color(SOFT,.36)
        panel(r,Color("10344a"),c,18,2)
        var tex:Texture2D=sheet_cache.get(n)
        var image:=Rect2(r.position+Vector2(6.,6.),Vector2(width-12.,115.))
        if tex:draw_texture_rect(tex,image,false)
        if flip:
            var row:Dictionary=Roster.ARENAS[n]
            draw_rect(image,Color("021326cf"))
            draw_texture_rect(token_cache[n],Rect2(r.position+Vector2(12.,11.),Vector2(79.,79.)),false)
            var text_x:=r.position.x+101.
            txt(row.tool if game.en else row.kit,text_x,r.position.y+32.,22,GOLD,0,true,width-111.)
            txt(row.danger if game.en else row.trap,text_x,r.position.y+66.,20,SKY,0,true,width-111.)
            txt(Notes.USES[n][int(game.en)],r.get_center().x,r.position.y+102.,18,LIGHT,1,false,width-27.)
        txt("%02d"%n,r.position.x+17.,r.position.y+140.,18,SOFT)
        txt(title_for(n),r.position.x+53,r.position.y+140,23,LIGHT,0,true,width-65.)
        txt(lang("推荐 %d 方","%d teams")%Roster.ARENAS[n].sides,r.position.x+17.,r.position.y+179.,17,SKY)
        txt(lang("全景","View"),r.end.x-20.,r.position.y+179.,18,ally,2)
        region(Rect2(r.position,Vector2(width,158.)),"selectmap/%d"%n)
        region(Rect2(r.position.x,r.position.y+158.,width,51.),"survey/%d"%n)
    icon_button("tab/-1",Vector2(w*.5-171,h-69),"back")
    icon_button("tab/1",Vector2(w*.5+171,h-69),"forward")
    txt("%d  /  5"%(game.tab+1),w*.5,h-69,23,LIGHT,1)

func options()->void:
    darken(.951)
    header("对战设置","Settings")
    var x:=w*.087
    var y:=crop+143.
    var wide:=w*.39
    var btn_width:=(wide-28.)/3.
    var sec:int=game.LIMITS[game.seconds]
    txt(lang("对手强度","Rival skill"),x,y,21,SOFT)
    for j in 3:
        option("level/%d"%j,Rect2(x+(btn_width+14)*j,y+34.,btn_width,56.),[lang("轻松","Gentle"),lang("标准","Normal"),lang("强敌","Hard")][j],game.level==j)
    txt(lang("我的颜色","My colour"),x,y+139.,21,SOFT)
    for j in 6:
        var p:=Vector2(x+wide*(j+.5)/6.,y+209.)
        var tone:=Color((game.water.PALETTE1 if game.contrast else game.water.PALETTE0)[j])
        disc(p,28.,tone.darkened(.25))
        disc(p-Vector2(1.,3.),24.,tone)
        if game.color==j:
            ring(p,33.,LIGHT)
            round_icon("check",p,15.,NAVY)
        region(Rect2(p-Vector2(38.,36.),Vector2(76.,72.)),"color/%d"%j)
    var data:=[lang("声音","Audio"),lang("减弱动效","Gentle FX"),lang("高对比","Contrast")]
    for j in 3:
        option(["sound","calm","contrast"][j],Rect2(x+(btn_width+14)*j,y+284,btn_width,60.),data[j],[not game.muted,game.quiet,game.contrast][j])
    var labels:=[lang("每队粒子","Drops per team"),lang("对局时间","Time"),lang("经典道具","Classic power-ups"),lang("地图机关与道具","Traps and local gear"),lang("出生位置","Starting seat")]
    var on:=lang("开","On")
    var off:=lang("关","Off")
    var values:=[str(game.TOTALS[game.number]),time_label(sec if sec>0 else -1),on if game.classic_items else off,on if game.scenery else off,"%d / %d"%[game.starting+1,game.sides]]
    for j in 5:
        var r:=Rect2(w-x-wide,y-18+j*78.,wide,64.)
        panel(r,SKYLINE,SOFT_EDGE,15)
        txt(labels[j],r.position.x+24,r.get_center().y,21,LIGHT)
        txt(values[j],r.end.x-58,r.get_center().y,23,ally,2)
        round_icon("forward",Vector2(r.end.x-33,r.get_center().y),13.,SOFT)
        region(r.grow(3.),"rules/%d"%j)
    rule(x,y+405,w-2*x,SOFT_EDGE)
    button("back",Rect2(w-x-252.,y+442,252.,69.),lang("完成","Done"),true,"check")
    if game.previous==game.LOBBY:
        button("training",Rect2(x,y+442,265.,69.),lang("练习场","Practice"),false,"target")
        if game.official:
            button("about",Rect2(x+294,y+442,276,69.),lang("关于与更新","About & updates"))
        elif not game.thin and not game.desktop:
            button("more",Rect2(x+294,y+442,276,69.),lang("更多经典玩法","More classics"))
    else:txt(lang("兵力、时间和对手设置从下局生效","Rule changes apply to the next match."),x,y+474,20,SOFT)
func confirm()->void:
    darken(.89)
    txt(lang("退出液态战争？","Exit Liquid Wars?"),w*.5,h*.5-75,42,LIGHT,1)
    button("back",Rect2(w*.5-261,h*.5+23,243,72),lang("继续","Stay"),true)
    button("exit",Rect2(w*.5+18,h*.5+23,243,72),lang("退出","Exit"))

func pause_panel()->void:
    darken(.64)
    var x:=w*.12
    var y:=crop+112
    var wide:=w*.43
    var q:Dictionary=game.chart.row
    txt(lang("联机进行中","Match in progress") if game.online else lang("对战暂停","Paused"),x,y,39 if game.online else 47,LIGHT,0,true,wide)
    txt("%02d    %s     /     "%[d[3],title_for(d[3])]+lang("%d 方混战","%d teams")%d[2],x,y+76,26,ally)
    var desc:=lang("吞掉所有对手，成为最后一队。","Win by swallowing every rival.")
    if d[39]<1000000:desc=lang("吞掉所有对手，或在时间到时兵力领先。","Win by elimination or lead when time runs out.")
    txt(desc,x,y+141.,22,LIGHT,0,true,wide)
    txt(lang("电弧沿相邻粒子传递，拉开距离就能断开。","Arcs jump between neighbours. Open a gap to break the chain."),x,y+180.,21,SOFT,0,false,wide)
    txt(lang("快速操作","Quick controls"),x,y+244,22,GOLD)
    txt(lang("点敌方兵力追击，点小地图移动，双指缩放。","Tap a rival’s score to chase. Tap the radar to move. Pinch to zoom."),x,y+281,21,SOFT,0,false,wide)
    if d[5]:
        txt(lang("吞下主动道具，再点右下角亮起的图标释放。","Eat a power-up, then tap its glowing icon to cast."),x,y+316,21,SOFT,0,false,wide)
    else:
        txt(lang("本局已关闭经典道具。","Classic power-ups are off for this match."),x,y+316,21,SOFT,0,false,wide)
    if d[4]:
        local_charm(d[3],Vector2(x+25.,y+403.),52.)
        txt((q.tool if game.en else q.kit)+"    /    "+(q.danger if game.en else q.trap),x+64.,y+403,23,GOLD,0,true,wide-64.)
        lines(q.tip[int(game.en)],Vector2(x,y+449),wide,21,SOFT,4)
    var r:=Rect2(w-x-300,y+21.,300,71)
    if game.online:
        button("resume",r,lang("继续对战","Resume"),true,"play",24)
        r.position.y+=91.
        button("sound",r,lang("开启声音","Sound on") if game.muted else lang("关闭声音","Sound off"),false,"sound",23)
        r.position.y+=91.
        button("home",r,lang("关闭房间","Close room") if game.my_side==0 else lang("退出联机","Leave match"),false,"back",23)
        lines(lang("退出会结束所有人的对局。","Closing the room ends the match for everyone.") if game.my_side==0 else lang("退出后电脑将接手你的队伍。","The computer takes your seat if you leave."),Vector2(r.position.x,r.end.y+32.),290.,18,SOFT,3)
        return
    var labels:=[lang("继续对战","Resume"),lang("道具图鉴","Powers"),lang("设置","Settings"),lang("重新开始","Restart"),lang("回到首页","Home")]
    for j in 5:
        button(["resume","item/20","options","again","home"][j],r,labels[j],j==0,["play","manual","gear","","back"][j],24)
        r.position.y+=91.
func result()->void:
    darken(.81)
    var winner:int=d[1]
    var x:=w*.11
    var y:=crop+152.
    var tone:Color=game.water.tint[winner] if winner>=0 else LIGHT
    var title:=lang("你赢了","Victory") if winner==game.my_side else lang("平局","Draw") if winner<0 else lang("第 %d 方获胜","Team %d wins")%[winner+1]
    txt(title,x,y,62,tone)
    txt(title_for(d[3])+"    /    "+time_label(int(d[0]/1000)),x,y+94,27,LIGHT,0,true,w*.36)
    txt(lang("最高兵力   %d","Peak strength   %d")%d[41],x,y+185,24,LIGHT)
    txt(lang("吞下道具   %d","Items eaten   %d")%d[72+game.row_offset],x,y+234,23,LIGHT)
    txt(lang("转化敌人   %d","Converted   %d")%d[73+game.row_offset],x,y+283,23,LIGHT)
    var arc_text:=lang("电弧夺取   %d    ·    最长连锁   %d 跳","Arc captures   %d    ·    Best chain   %d hops")%[d[143+game.row_offset],d[131+game.row_offset]]
    bolt(Vector2(x+10.,y+338.),14.,GOLD)
    txt(arc_text,x+35.,y+338.,22,game.water.tint[game.my_side].lightened(.39),0,true,w*.365-35.)
    var high:=1
    var ranking:=[]
    for i in d[2]:
        ranking.append(i)
        high=maxi(high,d[64+i*80])
    ranking.sort_custom(func(a,b):return d[64+a*80]>d[64+b*80] if d[64+a*80]!=d[64+b*80] else d[70+a*80]>d[70+b*80])
    var xx:=w*.538
    for j in ranking.size():
        var i:int=ranking[j]
        var total:int=d[64+i*80]
        var c:Color=game.water.tint[i]
        var p:=Vector2(xx,crop+138.+j*66.)
        badge(p,i,17.)
        txt(lang("你","You") if i==game.my_side else lang("第 %d 方","Team %d")%[i+1],p.x+35,p.y,21,LIGHT)
        var region_w:=w*.189
        draw_line(p+Vector2(124,0),p+Vector2(124+region_w,0),Color(SOFT,.25),9.)
        if total:draw_line(p+Vector2(124,0),p+Vector2(124+region_w*total/high,0),c,9.)
        txt(str(total),w-x,p.y,22,c,2)
    if game.online:
        button("home",Rect2(w*.5-167.,h-148,334.,76),lang("回到首页","Home"),true,"back",25)
        return
    var bw:=(w*.78-48.)/3.
    for j in 3:
        button(["home","again","roll"][j],Rect2(x+j*(bw+24),h-148,bw,76),[lang("回到首页","Home"),lang("相同开局","Same seed"),lang("再战一局","New round")][j],j==2,"",25)

var coast:Texture2D
var coast_id:=-1
func map_dot(p:Vector2)->Vector2:return radar.position+p*radar.size/Vector2(1200.,720.)
func map_pos(p:Vector2)->Vector2:return ((p-radar.position)/radar.size*Vector2(1200.,720.)).clamp(Vector2.ZERO,Vector2(1199.,719.))

func small_map()->void:
    radar=Rect2(22,h-124,170.,102.)
    var f:=radar.grow(4.)
    panel(f,Color("03152282"),Color("76b6cf79"),10)
    if coast_id!=d[3]:
        coast_id=d[3]
        coast=load("res://shoals/radar/%02d.png"%coast_id)
    draw_texture_rect(coast,radar,false,Color("375a7caa"))
    if d[4]:
        for j in 2:
            var k:=664+j*14
            var point:=map_dot(Vector2(d[k],d[k+1]))
            var col:=Color("ffe6ae67") if d[k+2]==0 else Color("feb864c1")
            ring(point,game.chart.row.radius*radar.size.x/1200.,col,1.4)
            if d[636+j*10]:diamond(map_dot(game.chart.pt(5+j)),4.,GOLD)
    for i in 6:
        var k:=696+10*i
        if d[k]>=0:diamond(map_dot(Vector2(d[k+1],d[k+2])),4.1,LIGHT)
    if d[29]>0:
        var core:=map_dot(Vector2(d[598],d[599]))
        disc(core,7.5,Color("120627"))
        ring(core,7.5,Color("cfb3ff"),1.8)
    for i in d[2]:
        var k:=64+i*80
        if d[k+2] or not d[k]:continue
        for j in d[k+3]:
            var u:=k+40+j*9
            if d[u]:
                var p:=map_dot(game.squad_pin(i,j))
                disc(p,6.,DUSK)
                disc(p,4.9,game.water.tint[i])
                if i==game.my_side and j==game.group:ring(p,7.,LIGHT,1.4)
    if not game.see_all:
        var q:=map_dot(game.location(Vector2.ZERO))
        var z:=map_dot(game.location(size))
        if z.y>q.y and z.x>q.x:draw_rect(Rect2(q,z-q),Color("e1fffb9d"),false,1.6)
    region(f,"radar")

func field_labels()->void:
    if game.chooser:
        draw_rect(Rect2(0,0,w,h),Color("02152759"))
        for j in 2:
            var p:Vector2=game.chart_to_screen(game.chart.pt(3+j),3.)
            var position:=p+Vector2(0.,56. if p.y<h*.5 else -56.)
            position.x=clampf(position.x,99.,w-99.)
            position.y=clampf(position.y,204.,h-137.)
            var busy:int=game.record[664+j*14+7]
            var tag:=("A" if not j else "B")
            var hint:=(lang("发动","Trigger")+"  "+tag) if busy<=0 else (tag+"   %d s"%ceili(busy*.001))
            draw_line(p,position,GOLD,2.7,true)
            disc(p,9.,GOLD)
            button("trig/%d"%j,Rect2(position-Vector2(83,31),Vector2(166,62)),hint,busy<=0)
    for i in 8:
        var k:=634+(i-6)*10 if i>=6 else 696+i*10
        if game.loot.active[i]<0:continue
        var q:Vector3=game.loot.centers[i]
        var p:Vector2=game.chart_to_screen(Vector2(q.x,q.z),0.)
        var eaten:=1.-d[k+3]/1200.
        var eater:=d[k+4]
        if eaten>.02:
            var c:Color=game.water.tint[eater] if eater in range(d[2]) else GOLD
            var r:=clampf(5150./game.extent+17.,23.,48.)
            ring(p,r,Color("06152a9f"),5.5)
            arc(p,r,eaten,c,4.)
    if game.trail.size()>3 and not game.chooser and game.record[64+game.row_offset] and (game.presentation-game.aim_stamp<1.61 or game.active_drag>=0):
        var last:Vector2=game.chart_to_screen(Vector2(game.trail[0],game.trail[1]),1.)
        var offset:=fmod(t*39.,16.)
        for edge in range(2,game.trail.size(),2):
            var end:Vector2=game.chart_to_screen(Vector2(game.trail[edge],game.trail[edge+1]),1.)
            var length:=last.distance_to(end)
            while offset<length:
                var p:=last.lerp(end,offset/length)
                disc(p,2.44,Color(LIGHT,.91))
                offset+=16.
            offset-=length
            last=end
    if t-game.aim_stamp<1.81:
        var u:float=clampf((t-game.aim_stamp)*1.6,0.,1.)
        var p:Vector2=game.chart_to_screen(game.aim_at,2.1)
        ring(p,12.,ally)
        disc(p,4.,LIGHT)
        ring(p,14.+u*26.,Color(LIGHT,1.-u),2.8)
    tag_centres.clear()
    var bodies:=d[67+game.row_offset]
    for j in bodies:
        var u:int=104+game.row_offset+j*9
        if d[u]==0:continue
        var at:Vector2=game.chart_to_screen(game.squad_pin(game.my_side,j),21)
        var radius:=sqrt(float(d[u])*.31831)*1200./d[16]
        var rise:=clampf(radius*h/game.extent+24.,38.,h*.291)
        var me:=at-Vector2(0.,rise)
        if me.y<112. or (absf(me.x-w*.5)<181. and me.y<166.):
            # A marker on the flank keeps a crowded top edge and the timer clear.
            me=at+Vector2((1. if at.x<w*.5 else -1.)*rise,-23.)
        me=next_marker(me)
        tag_centres.append(me)
        var txt_me:String=lang("我","ME") if bodies==1 else ["A","B","C"][j]
        var active:bool=j==game.group
        var label_box:=Rect2(me-Vector2(23.,22.),Vector2(46.,32.))
        panel(label_box,Color("05243cb0" if active else "04162979"),ally if active else Color(SOFT,.63),12,2 if active else 1)
        label(txt_me,me-Vector2(0.,6.),17,ally if active else SOFT)
        var arrow:=(at-me).normalized()
        if arrow.length_squared()<.25:arrow=Vector2.DOWN
        var left:=arrow.orthogonal()*6.
        var base:=me-Vector2(0.,6.)+arrow*(15.+absf(arrow.x)*8.)
        draw_colored_polygon(PackedVector2Array([base+left,base-left,base+arrow*9.]),ally if active else SOFT)
    if game.guide_hand>t and not d[34] and not game.lab and game.aim_stamp<0. and not game.see_all:
        label(lang("拖动指挥   ·   围住对手，吞下道具","Drag to steer. Surround rivals and eat power-ups."),Vector2(w*.5,h*.726),22,LIGHT,w*.52)

func charge_ring(p:Vector2,r:float,c:Color,slot:int)->void:
    var take:int=game.bursts.feeds[slot]
    var release:int=game.bursts.previous_cast[slot]
    var giving:=release>=take
    var age:=d[0]-maxi(take,release)
    var duration:=690. if giving else 1090.
    if age<0 or age>=duration:return
    if game.quiet:
        ring(p,r+5.,Color(c,.92),3.)
        return
    var u:=clampf(age/duration,0.,1.)
    var fade:=1.-smoothstep(.47,.991,u)
    if fade<.015:return
    var pos:=1.-pow(1.-u,3.)
    var dist:=r+3.+(17.*pos if giving else 11.*(1.-pos))
    var n:=6 if giving else 3
    ring(p,dist,Color(c,fade*.42),2.1)
    for i in n:
        var a:=TAU*(i/float(n)+pos*(.137 if giving else -.49))
        var span:=.47/n
        var edge:=p+Vector2.from_angle(a-PI*.5)*dist
        arc(p,dist,span,Color(c,fade),3.2,a-span*TAU)
        diamond(edge,3.6*fade,c.lerp(LIGHT,.48))
        if giving:
            var unit:=(edge-p).normalized()
            draw_line(edge+unit*4.,edge+unit*(4.+6.*fade),Color(LIGHT,fade),1.54,true)

func item_caption()->void:
    var bursts=game.bursts
    var k:int=bursts.item_id
    var dt:int=d[0]-bursts.item_at
    if k<0 or dt<0 or dt>1770 or d[24] or game.chooser or game.lab:return
    var slot:=Guide.SLOTS.find(k)
    if slot>=0 and bursts.previous_cast[slot]>=bursts.item_at:return
    var c:=Color(Vault.TONES[k])
    var name_tag:String=Guide.title(k,game.en)
    if slot>=0:name_tag+=("   ×%d"%d[48+slot])
    elif k==0 and bursts.item_delta>0:name_tag+=("   +%d"%bursts.item_delta)
    elif bursts.item_delta<0 or (k==0 and bursts.item_delta==0):
        name_tag+=lang("  已拦截","  Blocked")
        c=SUNSET
    var width:=minf(278.,85.+fontwidth(name_tag,20))
    var x:=w*.5
    # Keep it between the squad chips and the power bank. A short screen
    # uses the row above them when the middle has no room for a full label.
    var bar_h:=h-66.
    var lo:=624. if not game.see_all else 396.
    var hi:=w-431.
    if hi-lo<width+24.:bar_h=h-157.
    else:x=(lo+hi)*.5
    if not game.quiet:bar_h+=8.*(1.-smoothstep(.0,210.,float(dt)))
    var box:=Rect2(x-width*.5,bar_h-24.,width,48.)
    panel(box,DUSK,Color(c,.744),24)
    emblem(k,Vector2(box.position.x+27.,bar_h),40.)
    txt(name_tag,x+19.,bar_h,20,LIGHT,1,true,width-60.)

func guarded_touch()->void:
    for id in game.guarded:
        if not game.held_at.has(id):continue
        var p:Vector2=game.held_at[id][0]
        var elapsed:float=game.held_time(id)
        var amount:=clampf(elapsed/game.GUARD_TIME,.0,1.)
        var hue:=JADE if amount>=1. else GOLD
        ring(p,35.,Color("03122490"),4.)
        arc(p,35.,amount,hue,3.)
        var where:=Vector2(clampf(p.x,58.,w-58.),p.y+(54. if p.y<h*.5 else -54.))
        label((lang("松手","Release") if amount>=1. else lang("按住","Hold")),where,16,hue)

func well_sight()->void:
    # Leave the map clear. The reticle follows the exact touch, with no
    # parallel steering and without covering either the army or the landing.
    var held:bool=game.hole_pointer>=0
    var centre:Vector2=game.hole_at if held else size*.5
    var valid:bool=game.hole_clear
    var c:=Color("e0bbff") if not held else Color("7bffed") if valid else Color("ff7869")
    var r:=36. if held else 27.
    var turn:=0. if game.quiet else t*1.16
    if held:
        ring(centre,r+1.,Color("090725a6"),4.)
        ring(centre,r,c,1.2)
        disc(centre,4.,c)
        if valid:
            for i in 3:
                var a:=turn+TAU*i/3.
                draw_arc(centre,r+10.,a,a+1.11,15,c,3.,true)
                var end:=centre+Vector2.from_angle(a+1.11)*(r+10.)
                disc(end,3.4,LIGHT)
            for i in 4:
                var axis:=Vector2.from_angle(TAU*i/4.)
                draw_line(centre+axis*12.,centre+axis*28.,Color(c,.84),2.,true)
        else:
            for i in 2:
                var v:=Vector2(13.,13. if not i else -13.)
                draw_line(centre+v,centre-v,c,3.,true)
    var hint:=lang("黑洞  ·  点选或拖动，松手释放","Vortex  ·  Tap or drag and release")
    if held:hint=lang("松手释放  ·  5 秒","Release to cast  ·  5s") if valid else lang("不可放置  ·  次数保留","Blocked  ·  Charge kept")
    var bw:=fontwidth(hint,19)+70.
    var panel_at:=Vector2(w*.5,38. if not held or centre.y>116. else h-37.)
    var bar:=Rect2(panel_at-Vector2(bw*.5,20.),Vector2(bw,40.))
    panel(bar,Color("0b122aa3"),Color(c,.56),18)
    emblem(22,Vector2(bar.position.x+25.,panel_at.y),36.)
    label(hint,panel_at+Vector2(16.,0.),19,c)
    compact_button("cancel_hole",Rect2(18.,16.,87.,44.),lang("取消","Cancel"),false,18)

func compact_button(key:String,r:Rect2,word:String,on:=false,px:=17)->void:
    var down:bool=key in game.touch_buttons.values()
    var highlight:=on or down
    var front:=ally if on else LIGHT
    var fill:=Color("11283f70")
    if down:fill=Color("143647ca")
    elif on:fill=Color(ally,.23)
    panel(r,fill,Color(ally,.87) if highlight else Color("8bc0d554"),11,2 if highlight else 1)
    label(word,r.get_center(),px,front,r.size.x-10.)
    var extra:=maxf(2.,(46.-r.size.y)*.5)
    region(r.grow_individual(2.,extra,2.,extra),key)

func compact_icon(key:String,point:Vector2,icon:String)->void:
    var pressed:bool=key in game.touch_buttons.values()
    disc(point,22.,Color("16344ab8") if pressed else Color("04182d75"))
    ring(point,22.,Color("9ac8de79"),1.2)
    round_icon(icon,point,14.,LIGHT)
    region(Rect2(point-Vector2.ONE*27.,Vector2.ONE*54.),key)

func skill(p:Vector2,slot:int)->void:
    var id:int=Guide.SLOTS[slot]
    var owned:=d[48+slot]
    var ms:=d[52+slot]
    # A vortex is exclusive for the whole battlefield. Chilled units can
    # still dispel it and thaw. Do not advertise blocked casts as ready.
    if slot==2:ms=maxi(ms,d[29])
    var locked:bool=d[86+game.row_offset]>0 and slot!=1
    var c:=Color(Vault.TONES[id])
    var ready:bool=owned>0 and ms<=0 and not locked
    var hit:bool=("power/%d"%slot) in game.touch_buttons.values()
    var r:=31. if not hit else 28.
    charge_ring(p,r,c,slot)
    var b:=Color("05162774" if owned or ms>0 else "05162749")
    if ready:
        ring(p,r+3.,Color(c,.26),4.)
        b=Color("05132682").lerp(c,.13)
    disc(p,r,b)
    ring(p,r,c if ready else Color("a2d9f25c"),2.1 if ready else 1.25)
    emblem(id,p,r*1.77,1. if ready else .41 if ms<=0 else .23)
    if ms>0:
        var seconds:=ceili(ms*.001)
        var length:int=maxi(1,d[0]-d[58]+d[29]) if slot==2 else [30000,8000,0,45000][slot]
        arc(p,r-2.,1.-float(ms)/length,c,3.8)
        label(str(seconds),p,23,LIGHT)
    if locked and owned>0 and ms<=0:
        emblem(20,p+Vector2(-21.,18.),24.,.9)
    if owned:
        var pos:=p+Vector2(23.,-23.)
        disc(pos,11.,c)
        ring(pos,11.,DUSK,1.3)
        txt(str(owned),pos.x,pos.y,14,DUSK,1)
    region(Rect2(p-Vector2.ONE*34,Vector2.ONE*68),"power/%d"%slot)

func console()->void:
    draw_texture_rect(top,Rect2(0.,0.,w,90.),false,Color(1.,1.,1.,.47))
    draw_texture_rect(bottom,Rect2(0,h-108,w,108),false,Color(1.,1.,1.,.36))
    compact_icon("pause",Vector2(41.,39.),"pause")
    var seconds:=ceili((d[39]-d[0])*.001) if d[39]<1000000 else -1
    label(time_label(seconds),Vector2(119.,39.),23,LIGHT)
    var since:int=d[0]-game.relay_stamp
    if game.relay_best>=2 and since>=0 and since<1232 and not game.lab and not d[24] and not game.chooser and d[64+game.row_offset]:
        var fade:=1.-smoothstep(920.,1232.,since)
        var tick:=0. if game.quiet else (1.-smoothstep(.0,229.,since))
        var bar:=Rect2(20.,76.,145.,34.)
        cut_panel(bar,Color(.018,.05,.122,.55*fade),Color(ally,.54*fade),8.)
        bolt(Vector2(39.,93.),10.+3.*tick,Color(GOLD,fade))
        txt(lang("连锁   %d 跳","Chain   %d hops")%game.relay_best,105.,93.,17,Color(ally.lightened(.49),fade),1,true,102.)
    var span:=minf(116.,(w-365.)/d[2])
    var start:=w*.5-span*d[2]*.5
    for i in d[2]:
        var k:=64+i*80
        var c:Color=game.water.tint[i]
        var box:=Rect2(start+i*span+2.,19.,span-5.,40.)
        var p:=box.get_center()
        var outline:=Color(c,.85) if (i==game.my_side or d[109+game.row_offset+9*game.group]==i) else Color(c,.41)
        cut_panel(box,Color("04162977"),outline,8.,1.63 if i==game.my_side else 1.15)
        var point:=Vector2(box.position.x+19.,p.y)
        if i==game.my_side and game.online:
            draw_line(Vector2(box.position.x+11.,box.end.y+3.),Vector2(box.end.x-11.,box.end.y+3.),ally,2.6,true)
        if d[k+2]:round_icon("defend",point,10.,SOFT)
        else:badge(point,i,10.)
        var numerals:=Color("d3e5f3") if (i!=game.my_side and d[109+game.row_offset+9*game.group]!=i) else LIGHT
        label(str(d[k]),p+Vector2(10.,0.),19,numerals if d[k]>0 else SOFT,box.size.x-33.)
        if d[k+22]>0:emblem(2,box.end-Vector2(6.,4.),21.)
        elif d[k+26]>0:emblem(6,box.end-Vector2(6.,4.),21.)
        region(box.grow_individual(1.5,3.,1.5,3.),"lock/%d"%i)
    compact_icon("all",Vector2(w-41.,39.),"in" if game.see_all else "out")
    if game.online:
        var code:=lang("蓝牙","BT") if game.via_bluetooth else lang("局域网","LAN")
        label(code+" · %d"%(int(game.my_side)+1),Vector2(w-120.,39.),17,ally,90.)
        if game.waiting:
            var flag:=Rect2(w*.5-185.,h*.43,370.,59.)
            cut_panel(flag,Color("06192ff5"),Color(ally,.72),12.)
            label(lang("正在等待其他玩家载入","Waiting for other players"),flag.get_center(),22,LIGHT,345.)
    else:compact_button("speed",Rect2(w-157.,19.,75.,40.),("%.1f"%game.pace)+"x",false,17)
    if d[4] and d[64+game.row_offset]>0:
        var gear:=Vector2(w-49.,h-136.)
        var left:=d[59]/float(game.chart.row.span)
        var pulse:=0. if game.quiet else 1.-smoothstep(0.,1.25,t-game.tool_at)
        var bright:=d[36]>0 or d[59]>0
        disc(gear,28.,Color("071c2f8c" if bright else "071c2f61"))
        ring(gear,28.,Color(GOLD,.76) if bright else SOFT_EDGE)
        if left>.001:
            draw_arc(gear,29.,-PI*.5,-PI*.5+TAU*left,48,ally,3.,true)
        if pulse>.0:
            ring(gear,28.+12.*(1.-pulse),Color(GOLD,pulse*.86),2.1)
        local_charm(d[3],gear,51.+6.*pulse,bright)
        if d[36]>0:
            disc(gear+Vector2(20.,-20.),11.,GOLD)
            txt(str(d[36]),gear.x+20.,gear.y-20.,14,NAVY,1)
        if bright:
            var tag:String=game.chart.row.tool if game.en else game.chart.row.kit
            var label_x:=gear.x-36.
            var bread:=minf(178.,fontwidth(tag,16)+24.)
            panel(Rect2(label_x-bread,gear.y-15.,bread,30.),Color("071c2f79"),SOFT_EDGE,12)
            label(tag,Vector2(label_x-bread*.5,gear.y),16,GOLD,bread-16.)
        region(Rect2(gear-Vector2.ONE*31.,Vector2.ONE*62.),"gear")
    if not game.see_all:small_map()
    else:radar=Rect2()
    if d[64+game.row_offset]>0:
        if d[5]:
            item_caption()
            for j in 4:skill(Vector2(w-280.+77.*j,h-54.),j)
        var start_x:=22. if game.see_all else 212.
        var controls:=[lang("分队","Split") if d[35]<3 else lang("合队","Merge"),lang("停驻","Hold"),lang("寻宝","Eat"),lang("托管","Auto")]
        for j in 4:
            var r:=Rect2(start_x+j*73.,h-73.,64.,46.)
            compact_button(["split","stop","food","auto"][j],r,controls[j],j==3 and d[34]!=0)
        if d[35]>1:
            for i in d[35]:
                compact_button("group/%d"%i,Rect2(start_x+i*65.,h-125,56.,42.),["A","B","C"][i],game.group==i)
            if d[35]==2:compact_button("split/1",Rect2(start_x+130.,h-125,76,42),lang("合队","Merge"))
        if game.lab:
            compact_button("item/%d"%game.highlight,Rect2(19.,88.,99.,44.),lang("试道具","Items"),true,17)
            compact_button("restock",Rect2(19.,141.,99.,44.),lang("补满","Refill"))
            compact_button("robots",Rect2(19.,194.,99.,44.),lang("对手行动","Rivals"),d[37]!=0,16)
    else:
        label(lang("已出局   ·   点上方队伍观战","Eliminated · Tap a team to observe"),Vector2(w*.5,h-51.),19,LIGHT)
        if game.online:
            compact_button("pause",Rect2(w-185,h-79,160.,51.),lang("联机菜单","Match menu"),true)
        else:
            compact_button("roll",Rect2(w-185,h-79,160.,51.),lang("再战一局","Play again"),true)
    if d[24] or game.chooser:
        var msg:=lang("点空地传送","Tap a landing") if d[24]==3 else lang("点队伍停战","Tap rival to truce") if d[24] else lang("选一个机关","Choose a trap")
        compact_button("skip",Rect2(w*.5-136.,76.,272.,47.),msg+"   ×")
    if d[10]>0:
        label(lang("集结  %d","Regroup  %d")%ceili(d[10]*.001),size*.5,39,ally)

func cabinet_view()->void:
    var bay=game.drawer
    if not bay:return
    darken(1.)
    var z:=minf(w/320.,h/144.)
    var frame:=Rect2(size*.5-game.Drawer.SIZE*z*.5,game.Drawer.SIZE*z)
    draw_texture_rect(game.Drawer.CLOTH,frame,false)
    draw_texture_rect(bay.get_texture(),frame,false)
    for i in 23:
        var center:Vector3=game.Drawer.spot(i)
        var a:=size*.5+Vector2(center.x,-center.y)*z
        region(Rect2(a-Vector2(21.,16.4)*z,Vector2(42.,32.8)*z),"case/%d"%i)
    if t-game.case_time<1.69:
        var width:=minf(620.,w*.53)
        var p:=Vector2(w*.5,h-38.)
        panel(Rect2(p-Vector2(width*.5,24.),Vector2(width,48.)),GLASS,SOFT_EDGE,22)
        txt(lang("拖动旋转全部   ·   轻点细看   ·   点空白返回","Drag to rotate all. Tap one to inspect. Tap outside to return."),p.x,p.y,18,SOFT,1,false,width-40.)

func scrub_frame(x:float)->int:
    var u:=clampf((x-263.)/maxf(1.,w-596.),0.,1.)
    return roundi(u*game.reel.END)

func view_spell()->void:
    var reel=game.reel
    if reel.clean:return
    var k:int=game.highlight
    var c:=Color(Vault.TONES[k]).lightened(.24)
    draw_texture_rect(top,Rect2(0,0,w,137.),false)
    draw_texture_rect(bottom,Rect2(0,h-192.,w,192.),false)
    icon_button("back",Vector2(65,53),"back")
    emblem(k,Vector2(152.,53.),73.)
    txt(Guide.title(k,game.en),206.,52.,30,LIGHT,0,true,285.)
    icon_button("glimpse/-1",Vector2(w*.5-119.,53.),"back")
    icon_button("glimpse/1",Vector2(w*.5+119.,53.),"forward")
    txt("%02d    /    04"%(Guide.SLOTS.find(k)+1),w*.5,53.,20,SOFT,1)
    var labels:=[lang("施放","Cast"),lang("中心","Core") if k==22 else lang("对手","Rival"),lang("全景","Arena")]
    for j in 3:
        option("glass/%d"%j,Rect2(w-423+128*j,25,116,54),labels[j],reel.angle==j)
    var y:=h-60.
    var left:=263.
    var right:=w-333.
    var line_tint:=Color("8296ad86")
    var fraction:float=clampf(reel.frame/float(reel.END),0.,1.)
    var x:=lerpf(left,right,fraction)
    var on:bool=reel.running
    var hint:=lang("轻点画面隐藏或显示控件","Tap the field to hide or show controls")
    txt(hint,53,y-68.,17,SOFT,0,false,380.)
    button("slow",Rect2(48.,y-33.,177.,66.),lang("暂停","Pause") if on else lang("慢放","Play"),true,"pause" if on else "play",22)
    draw_line(Vector2(left,y),Vector2(right,y),line_tint,4.,true)
    for j in 21:
        var here:=lerpf(left,right,j*.05)
        var tick:=12. if j%5==0 else 6.
        draw_line(Vector2(here,y-tick),Vector2(here,y+tick),line_tint,1.7,true)
    var stamp:=lerpf(left,right,reel.PEAK/float(reel.END))
    diamond(Vector2(stamp,y-17.),5.,c)
    if x>left+.5:draw_line(Vector2(left,y),Vector2(x,y),c,4.,true)
    disc(Vector2(x,y),15.,Color(c,.29))
    disc(Vector2(x,y),8.8,LIGHT)
    region(Rect2(left-21.,y-43.,right-left+42.,86.),"scan")
    txt("%.2f s"%(d[0]*.001),w-243.,y,22,LIGHT,1)
    button("peak",Rect2(w-167.,y-29.,122.,58.),lang("定格","Peak"),false,"",20)
