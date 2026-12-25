# SPDX-License-Identifier: GPL-3.0-or-later
## How high the ground stands. One small map shared by the drops, the effects,
## the markers and the finger, so all of them agree on where a ramp is.
extends RefCounted
const SE:=.88294759
const CE:=.46947156
const LEAN:=CE/SE
const AWAY:=2600.
static var span:=Vector2(1200.,720.)
static var cells:=PackedByteArray()
static var cols:=0
static var rows:=0
static var top:=0.
static var texture:ImageTexture

static func install(size:Vector2,sheet:Image)->void:
    span=size
    cols=sheet.get_width()
    rows=sheet.get_height()
    sheet.convert(Image.FORMAT_R8)
    cells=sheet.get_data()
    texture=ImageTexture.create_from_image(sheet)
    var highest:=0
    for i in range(0,cells.size(),7):highest=maxi(highest,cells[i])
    top=highest*.5

static func at(x:float,z:float)->float:
    if cols<2 or top<=0.:return 0.
    var u:=clampf(x/span.x*cols-.5,0.,cols-1.001)
    var v:=clampf(z/span.y*rows-.5,0.,rows-1.001)
    var i:=int(u)
    var j:=int(v)
    var a:=u-i
    var b:=v-j
    var k:=j*cols+i
    var n:=k+cols
    return ((cells[k]*(1.-a)+cells[k+1]*a)*(1.-b)+(cells[n]*(1.-a)+cells[n+1]*a)*b)*.5

# The first ground a ray meets, coming down from the camera. `z` is where
# the ray would cross the lowest floor.
static func meet(x:float,z:float)->Vector2:
    var y:=top+1.
    while y>0.:
        if at(x,z+y*LEAN)>=y:
            for step in 4:
                var next:=at(x,z+y*LEAN)
                y=lerpf(y,next,.6)
            return Vector2(x,z+maxf(0.,y)*LEAN)
        y-=3.
    return Vector2(x,z)

# A flat mark laid on the slope under it.
static func lie(x:float,z:float,reach:=9.)->Basis:
    if top<=0.:return Basis.IDENTITY
    var gx:=(at(x+reach,z)-at(x-reach,z))/(2.*reach)
    var gz:=(at(x,z+reach)-at(x,z-reach))/(2.*reach)
    if absf(gx)+absf(gz)<.02 or absf(gx)+absf(gz)>1.1:return Basis.IDENTITY
    return Basis(Vector3(1.,gx,0.),Vector3.UP,Vector3(0.,gz,1.))
