# SPDX-License-Identifier: GPL-3.0-or-later
extends Control
const BOLD=preload("res://fonts/FjordSC740.ttf")
const TEXT=preload("res://fonts/FjordSC450.ttf")
const LIGHT:=Color("f6fbff")
const SOFT:=Color("b8d1df")
const SKY:=Color("7cdbff")
const JADE:=Color("65f2c1")
const BLUE:=Color("55d6ff")
const FLAME:=Color("ff8a68")
const HONEY:=Color("ffd082")
const NAVY:=Color("062333")
const BLACK:=Color("041726")
const EDGE:=Color("3e6279")
const DANGER:=Color("ffa263")
var game
var boxes:Array=[]

var ally:=JADE
var panels:={}
var ui_matrix:=Transform2D.IDENTITY
var w:=1600.
var h:=720.
var shade:GradientTexture2D
var top:GradientTexture2D
var bottom:GradientTexture2D

func gradient(horizontal:bool,reverse:bool,colors:PackedColorArray,stops:PackedFloat32Array)->GradientTexture2D:
    var tex:=GradientTexture2D.new()
    var g:=Gradient.new()
    g.colors=colors
    g.offsets=stops
    tex.gradient=g
    tex.width=768 if horizontal else 8
    tex.height=8 if horizontal else 256
    tex.fill_from=Vector2.ZERO if not reverse else Vector2.ONE
    tex.fill_to=Vector2.RIGHT if horizontal else Vector2.DOWN
    if reverse:tex.fill_to=Vector2.DOWN if horizontal else Vector2.RIGHT
    return tex


func under(q:Vector2)->String:
    for i in range(boxes.size()-1,-1,-1):
        var r:Rect2=boxes[i][0]
        if not r.has_point(q):continue
        var key:String=boxes[i][1]
        if game.phase=="play" and (key.begins_with("power/") or key in ["gear","pause","all"]):
            if q.distance_squared_to(r.get_center())>r.size.x*r.size.x*.25:continue
        return key
    return ""

func region(r:Rect2,k:String)->void:
    boxes.append([ui_matrix*r,k])

func scale_controls(origin:Vector2,by:float)->void:
    ui_matrix=Transform2D(0.,Vector2.ONE*by,0.,origin*(1.-by))
    draw_set_transform_matrix(ui_matrix)


func panel(r:Rect2,bg:Color,stroke:Color=Color.TRANSPARENT,radius:int=14,border:int=1)->void:
    # Cache immutable StyleBox resources. Opacity animation uses modulation instead.
    var key:=Vector4i(bg.to_rgba32()>>1,stroke.to_rgba32()>>1,radius,border)
    if panels.size()>=128:panels.clear()
    if not panels.has(key):
        var style:=StyleBoxFlat.new()
        style.bg_color=bg
        style.corner_detail=8
        style.set_corner_radius_all(radius)
        style.border_color=stroke
        if stroke.a>.001:style.set_border_width_all(border)
        panels[key]=style
    draw_style_box(panels[key],r)

func fontwidth(text:String,px:int,bold:bool=true)->float:
    var f:Font=BOLD if bold else TEXT
    return f.get_string_size(text,HORIZONTAL_ALIGNMENT_LEFT,-1,px).x

func txt(text:String,x:float,y:float,px:int,color:Color=LIGHT,align:=0,bold:=true,width:float=0.)->void:
    if text.is_empty():return
    var f:Font=BOLD if bold else TEXT
    var length:=fontwidth(text,px,bold)
    if width>0. and length>width:
        px=maxi(12,floori(px*width/length))
        length=fontwidth(text,px,bold)
    var xx:=x
    if align==1:xx-=length*.5
    elif align==2:xx-=length
    var baseline:=y+(f.get_ascent(px)-f.get_descent(px))*.5
    draw_string(f,Vector2(roundf(xx),roundf(baseline)),text,HORIZONTAL_ALIGNMENT_LEFT,-1,px,color)

func wire(pts:Array,c:Color,width:float=2.4)->void:
    draw_polyline(PackedVector2Array(pts),c,width,true)

func diamond(p:Vector2,r:float,c:Color)->void:
    # The cast timer reaches zero size before its next animation tick.
    # Skip subpixel marks instead of asking Canvas to triangulate a point.
    if r<.39 or c.a<.008:return
    draw_colored_polygon(PackedVector2Array([p+Vector2(0,-r),p+Vector2(r,0),p+Vector2(0,r),p-Vector2(r,0)]),c)

func round_icon(key:String,p:Vector2,r:float,color:Color)->void:
    var q:=r/16.
    var b:=maxf(1.7,q*2.4)
    var x:=Vector2(q,0)
    var y:=Vector2(0,q)
    match key:
        "wifi":
            for j in [6.,12.,18.]:
                draw_arc(p+y*9,j*q,-PI*.775,-PI*.225,18,color,b,true)
            disc(p+y*9,2.1*q,color)
        "bluetooth":
            wire([p-x*8-y*7,p+x*8+y*7,p+y*13,p-y*13,p+x*8-y*7,p-x*8+y*7],color,b)
        "hall":
            for i in [-1,1]:
                for j in [-1,1]:
                    draw_rect(Rect2(p+x*6*i+y*6*j-Vector2.ONE*4*q,Vector2.ONE*8*q),color,false,b,true)
        "gear":
            draw_circle(p,10.3*q,color,false,b,true)
            draw_circle(p,4.*q,color,false,1.7*q,true)
            for a in 8:
                var axis:=Vector2.from_angle(a*PI*.25)*q
                draw_line(p+axis*10.,p+axis*14.,color,4.*q,true)
        "back":wire([p+x*5-y*11,p-x*6,p+x*5+y*11],color,b)
        "pause":
            for signum in [-1.,1.]:draw_line(p+x*signum*5-y*11,p+x*signum*5+y*11,color,q*5,true)
        "play":draw_colored_polygon(PackedVector2Array([p-x*7-y*11,p+x*10,p-x*7+y*11]),color)
        "forward":
            draw_line(p-x*12,p+x*11,color,b,true)
            wire([p+x*2-y*9,p+x*11,p+x*2+y*9],color,b)
        "attack":
            var path:=[p-x*6+y*3,p+x*6-y*11,p+x*13-y*13,p+x*11-y*6,p-x*3+y*6]
            wire(path,color,b)
            draw_line(p+x*1+y*10,p-x*10-y,color,b,true)
            draw_line(p-x*5+y*5,p-x*13+y*13,color,b*1.4,true)
        "defend":
            wire([p-y*14,p+x*12-y*9,p+x*11+y*3,p+x*6+y*10,p+y*14,p-x*6+y*10,p-x*11+y*3,p-x*12-y*9,p-y*14],color,b)
            diamond(p,5*q,color)
        "sound","mute":
            var k:=p-x*4
            wire([k-x*9-y*4,k-x*4-y*4,k+x*3-y*10,k+x*3+y*10,k-x*4+y*4,k-x*9+y*4,k-x*9-y*4],color,b)
            if key=="sound":
                for u in [8,14]:draw_arc(p-x*2,u*q,-.75,.75,14,color,b,true)
            else:
                draw_line(p+x*4-y*5,p+x*14+y*5,color,b,true)
                draw_line(p+x*4+y*5,p+x*14-y*5,color,b,true)
        "manual":
            for j in [-1,1]:
                wire([p-y*8,p+x*5*j-y*10,p+x*14*j-y*10,p+x*14*j+y*9,p+x*6*j+y*9,p+y*12,p-y*8],color,b)
        "out","in":
            for i in [-1,1]:
                for j in [-1,1]:
                    var a:Vector2=p+x*12*i+y*12*j
                    var c:Vector2=p+x*4*i+y*4*j
                    wire([a-x*8*i,c if key=="out" else a,a-y*8*j],color,b)
        "anchor":
            draw_circle(p-y*9,4.*q,color,false,b,true)
            draw_line(p-y*5,p+y*13,color,b,true)
            draw_line(p-x*7-y*2,p+x*7-y*2,color,b,true)
            wire([p-x*12+y*2,p-x*12+y*6,p-x*8+y*10,p+y*13,p+x*8+y*10,p+x*12+y*6,p+x*12+y*2],color,b)
            for signum in [-1.,1.]:draw_line(p+x*12*signum+y*2,p+x*8*signum+y*5,color,b,true)
        "surge":
            for i in [-1.,1.]:
                var k:Vector2=p+y*5*i
                wire([k-x*12+y*4,k-y*4,k+x*12+y*4],color,b*1.7)
        "merge","split":
            for j in [-1.,1.]:
                var a:=p-x*6
                var z:Vector2=p+x*10+y*10*j
                wire([p-x*13,a,p+x*2+y*10*j,z],color,b)
                if key=="split":wire([z-x*4-y*4,z+x,z-x*4+y*4],color,b)
                else:wire([p-x*8-y*5,p-x*14,p-x*8+y*5],color,b)
        "target":
            draw_circle(p,r*.69,color,false,b,true)
            for j in [-1.,1.]:
                draw_line(p+x*6*j,p+x*15*j,color,b,true)
                draw_line(p+y*6*j,p+y*15*j,color,b,true)
            draw_circle(p,2.4*q,color,true,-1,true)
        "drop":
            draw_colored_polygon(PackedVector2Array([p-y*15,p-x*9+y,p+x*9+y]),color)
            draw_circle(p+y*4,9.4*q,color,true,-1,true)
            draw_arc(p+y*3.4,5.2*q,2.1,3.33,10,Color(BLACK,.55),2*q,true)
        "check":wire([p-x*10,p-x*2+y*8,p+x*11-y*8],color,b*1.45)
        "flag":
            draw_line(p-x*8-y*13,p-x*8+y*14,color,b,true)
            wire([p-x*8-y*11,p+x*12-y*11,p+x*7-y*4,p+x*12+y*2,p-x*8+y*2],color,b)
        "cyclone":
            var line:=[]
            for j in 51:
                var a:=float(j)*.343
                line.append(p+Vector2(sin(a),cos(a))*r*(.06+.018*j))
            wire(line,color,b*.82)
        "cross":
            draw_line(p-x*9-y*9,p+x*9+y*9,color,b,true)
            draw_line(p-x*9+y*9,p+x*9-y*9,color,b,true)
        _:diamond(p,r*.62,color)

func icon_button(key:String,pos:Vector2,icon:String)->void:
    var down:bool=key in game.touch_buttons.values()
    draw_circle(pos,29.,Color("203e53e8") if down else Color("061b2ddd"),true,-1,true)
    draw_circle(pos,29.,Color("749cb898"),false,1.4,true)
    round_icon(icon,pos,18.,LIGHT if icon!="mute" else SOFT)
    region(Rect2(pos-Vector2.ONE*36,Vector2.ONE*72),key)

func button(k:String,r:Rect2,label:String,primary:=false,icon:="",px:=22)->void:
    var down:bool=k in game.touch_buttons.values()
    var fg:=NAVY if primary else LIGHT
    var base:=Color("49d8b1") if down else ally
    if not primary:base=Color("21495b") if down else Color("102e42e5")
    panel(r,base,Color("adfbe4") if primary else Color("577a90"),15)
    var p:=r.get_center()
    var is_next:=icon=="forward"
    var side:=0.
    if not icon.is_empty():
        side=40.
        var x:=minf(r.size.x*.5-30,fontwidth(label,px)*.5+18.)
        round_icon(icon,p+Vector2(x if is_next else -x,0),17.,fg)
    txt(label,p.x+(-.5 if is_next else .5)*side,p.y,px,fg,1,true,r.size.x-side-20.)
    region(r.grow(3.),k)

func option(k:String,r:Rect2,label:String,on:bool,icon:="",px:=21)->void:
    var p:=r.get_center()
    var c:=ally if on else SOFT
    var pressed:bool=k in game.touch_buttons.values()
    panel(r,Color(ally,.168) if on or pressed else Color("102a3de0"),ally if on else Color("476277"),12,2 if on else 1)
    if not icon.is_empty():
        var delta:=minf(r.size.x*.5-26.,fontwidth(label,px)*.5+12.)
        round_icon(icon,p-Vector2(delta,0),17.,c)
        p.x+=18.
    txt(label,p.x,p.y,px,c,1,true,r.size.x-18. if icon.is_empty() else r.size.x-44.)
    region(r.grow(4.),k)

func rule(x:float,y:float,length:float,c:Color)->void:
    draw_line(Vector2(x,y),Vector2(x+length,y),c,1.,true)


func setup(controller:Node)->void:
    game=controller
    mouse_filter=Control.MOUSE_FILTER_IGNORE
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    shade=gradient(true,false,[Color("030b1aff"),Color("07122cf7"),Color("091932a2"),Color("03112b00")],[0.,.44,.67,1.])
    var colors:PackedColorArray=[Color("041427ea"),Color("06182a8b"),Color("09162800")]
    top=gradient(false,false,colors,[0.,.45,1.])
    bottom=gradient(false,true,colors,[0.,.45,1.])
func lang(zh:String,en:String)->String:
    return en if game.en else zh

func initialise()->void:
    boxes.clear()
    ui_matrix=Transform2D.IDENTITY
    w=size.x
    h=size.y
    ally=game.water.tint[game.my_side].lightened(.3)

func label(text:String,p:Vector2,px:int,c:Color=LIGHT,limit:=0.)->void:
    txt(text,p.x+1.,p.y+2.,px,Color("031220eb"),1,true,limit)
    txt(text,p.x,p.y,px,c,1,true,limit)

func disc(p:Vector2,r:float,c:Color)->void:
    if r>0:draw_circle(p,r,c,true,-1,true)

func ring(p:Vector2,r:float,c:Color,thick:=2.)->void:
    draw_circle(p,r,c,false,thick,true)

func arc(p:Vector2,r:float,value:float,c:Color,thick:=2.,offset:float=0.)->void:
    if value>.0002:draw_arc(p,r,-PI*.5+offset,-PI*.5+offset+TAU*minf(value,1.),maxi(4,int(value*r*1.51)),c,thick,true)

func emblem(k:int,p:Vector2,d:float,fade:=1.)->void:
    if k==23:k=7
    if k<0 or k>=23:return
    draw_texture_rect(game.book.art[k],Rect2(p-Vector2.ONE*d*.5,Vector2.ONE*d),false,Color(1.,1.,1.,fade))

func lines(text:String,origin:Vector2,span:float,px:int,c:Color=SOFT,max_rows:int=4,bold:=false)->float:
    var words:=text.split(" " if game.en else "",false)
    var part:=""
    var y:=origin.y
    var spacing:=" " if game.en else ""
    var used:=0
    for word in words:
        var joined:=word if part.is_empty() else part+spacing+word
        if fontwidth(joined,px,bold)>span and not part.is_empty() and used<max_rows-1:
            txt(part,origin.x,y,px,c,0,bold,span)
            y+=px*1.51
            part=word
            used+=1
        else:part=joined
    if not part.is_empty():
        txt(part,origin.x,y,px,c,0,bold,span)
        y+=px*1.51
    return y
