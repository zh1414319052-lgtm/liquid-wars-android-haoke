// SPDX-License-Identifier: GPL-3.0-or-later
// Impact decals. Different polar glyphs and falloff for ice, thaw, a boiling
// surface, the collecting whirl, defensive seal and the rim of a teleport.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
varying vec2 at;
varying vec4 tint;
varying vec4 life;
uniform sampler2D grain:filter_linear_mipmap,repeat_enable;
uniform float clock;
uniform float calm;
void vertex(){
    at=VERTEX.xy;
    tint=COLOR;
    life=INSTANCE_CUSTOM;
}
float line(float d,float w){return 1.-smoothstep(w*.1,w+fwidth(d)*.52,abs(d));}
float thick(float d,float lo,float hi){return smoothstep(lo-.021,lo,d)*(1.-smoothstep(hi,hi+.025,d));}
float hexagon(vec2 q){
    q=abs(q);
    return max(q.x,.5*q.x+.8660254*q.y);
}
float fold(float a,float n){return fract(a*n*.15915494+.5)-.5;}
// Piecewise linear radial variation. Shared endpoints at the wrap keep a
// turning ripple continuous while it grows from a point to a full ring.
float strand(float turns,float points,float phase){
    float x=fract(turns)*points;
    float k=floor(x);
    vec2 ends=vec2(k,mod(k+1.,points));
    vec2 delta=fract(ends*vec2(.1031)+phase);
    delta*=delta+33.33;
    delta=fract(delta*(delta+.171));
    return mix(delta.x,delta.y,fract(x))-.5;
}
void fragment(){
    vec2 p=at;
    float rad=length(p);
    if(rad>1.)discard;
    float t=clock*(1.-.816*calm);
    float stage=life.x;
    float age=life.y;
    float phase=life.z;
    float wing=life.w;
    float a=atan(p.y,p.x+.000021)+phase;
    float r=rad;
    float shine=0.;
    float alpha=0.;
    float light=0.;
    float ember_tips=0.;
    vec3 color=tint.rgb;
    float key=.83;
    float rim=line(r-.831,.022);
    float soft=line(r-.81,.141);
    // Scatter light in the body of the charged sigil. Only casters
    // receive the full flash. Wards and passive rings share the same
    // shapes with this response disabled.
    float body=wing*(1.-smoothstep(.28,.52,age));
    if(stage<.5){
        float pause=1.-smoothstep(.25,.95,age);
        float side=abs(fold(a,6.));
        float axis=r*sin(side*1.04719755);
        float along=r*cos(side*1.04719755);
        // The main stem and two pairs of short crystal branches.
        float lace=(line(axis,.015)+.42*line(axis,.046))*(1.-smoothstep(.83,.956,along));
        float tooth=line(along-.47-axis*.8,.018)+line(along-.649-axis*.8,.018);
        tooth*=1.-smoothstep(.112,.19,axis);
        float spike=line(r-.82+side*.49,.018)*thick(r,.644,.97);
        float border=line(hexagon(p)-.523,.017)*.7+line(hexagon(p)-.583,.007);
        float frost=texture(grain,p*.67+vec2(.06,.02)*t).y;
        alpha=rim*.33+soft*.4+border*.61+spike*.76+tooth*.93+lace+frost*pause*(1.-r);
        shine=tooth*.91+lace*.6+border*.58+rim*.48;
        light=spike*.55+soft*.29;
        color=mix(tint.rgb*.24+vec3(.03,.08,.28),color,clamp(side+.5*frost+lace,.0,1.));
        float plane=smoothstep(.03,.2,side)*(1.-smoothstep(.26,.53,side));
        float grain_glow=smoothstep(.42,.81,frost+.14*plane);
        float ice_blur=body*(1.-smoothstep(.703,.944,r));
        float cut=clamp(lace+.941*tooth+.616*spike,.0,1.);
        // Translucent blue facets with narrow milk-white ridges. Carve
        // out a darker lip so the rays read on the bright half of a troop.
        float groove=line(axis-.029,.021)+line(along-.443-axis*.8,.027)*(1.-smoothstep(.117,.188,axis));
        vec3 crystal=vec3(.748,.887,1.)+vec3(.067,.046,.0)*grain_glow;
        crystal-=vec3(.211,.119,.016)*min(1.,groove)*(1.-cut);
        color=mix(color,crystal,ice_blur*.951);
        color=mix(color,vec3(.996,.986,1.),cut*body*.92);
        alpha+=ice_blur*(.547+.119*grain_glow+.071*plane);
        alpha+=body*line(r-.903,.017)*.357;
        shine+=ice_blur*.25*grain_glow;
    }else if(stage<1.5){
        // Thaw opens like a turning water lily.
        float k=abs(fold(a-age*1.1,8.));
        float m=abs(fold(a+age*.43+.33,8.));
        float outer=.861-.29*k-.39*k*k;
        float inner=.53-.264*m-.42*m*m;
        float leaf=line(r-outer,.032)+line(r-inner,.022);
        float track=line(r-outer+.091,.113)+line(r-inner+.08,.081);
        float sun=line(r-.69,.014)+line(r-.904,.018);
        float dots=line(r-.796,.061)*smoothstep(.955,.999,cos(a*24.+age*3.));
        float flame=line(k,.201)*thick(r,.1,.74);
        alpha=leaf*.914+.52*track+.6*sun+dots+.331*flame;
        shine=leaf*.8+.93*dots+sun*.57;
        light=track*.073+.125*flame;
        color=mix(vec3(1.,.632,.106),color,smoothstep(.17,.74,r));
        float petal=1.-smoothstep(outer-.017,outer+.039,r);
        float glaze=(1.-smoothstep(.74,.961,r))*body;
        vec3 enamel=mix(vec3(.641,.899,.907),vec3(.74,.959,.903),flame);
        color=mix(color,enamel,glaze*(.54+.32*petal));
        alpha+=glaze*(.39+.239*petal);
        shine+=leaf*.127*body;
        color=mix(color,vec3(1.,.953,.757),min(1.,leaf)*body*.78);
    }else if(stage<2.5){
        float chop=texture(grain,p*.74+t*vec2(.12,-.041)).x-.5;
        float flare=cos(9.*a+1.5*chop+r*3.5-age*2.);
        float ash=sin(17.*a+4.*chop-age*4.);
        float peak=.73+chop*.184+.067*flare+.027*ash;
        float lead=line(r-peak,.035);
        float bloom=line(r-peak+.072,.169);
        float wave=line(r-peak*.61,.064);
        float spark=line(r-.898,.015)*smoothstep(-.39,.112,ash);
        alpha=.84*lead+.48*bloom+.87*wave+spark+.247*(1.-r)*(.86+chop);
        // A copper edge, red trough and narrow hot filament leave the
        // evaporating cells visible through the radial wave.
        light=bloom*.38+wave*.127;
        shine=lead*.19+wave*.26+spark*.91;
        vec3 flames=mix(vec3(.813,.046,.023),vec3(1.,.494,.066),lead+.68*wave);
        color=mix(flames,tint.rgb,.09+.21*r);
        float corona=(1.-smoothstep(.68,.935,r))*body;
        float thread=line(r-peak+.008,.012)+.77*line(r-peak*.61+.021,.018);
        float air=smoothstep(.04,.851,.39+chop+.119*ash+.082*flare);
        vec3 copper=mix(vec3(.997,.552,.501),vec3(1.,.786,.687),air);
        color=mix(color,copper,(.79+.207*air)*corona);
        alpha+=corona*(.56+.243*air)+body*thread;
        shine+=body*(.642*thread+.188*air);
        // Two broken, nine-lobed crowns. Let the army show through the
        // negative space between the hot ribs and the copper wave.
        if(body>.18){
            float detail=smoothstep(.18,.74,body);
            float f=a*.15915494;
            float corner=.73+.067*cos(9.*a+2.7-2.*age)+.027*sin(17.*a-4.*age);
            corner+=.081*strand(f-.046*age,147.,.37);
            float d=min(abs(r-corner),abs(r-.61*corner));
            float rim_fire=line(d,.072);
            float stem=line(d,.016);
            float rib=line(fold(a-.31+.933*age,9.),.056)*thick(r,.241,.753);
            float veil=.83*(1.-smoothstep(corner-.109,corner+.03,r));
            float layer=max(veil,.356*thick(r,.57,.807))+rim_fire*.794+.352*rib;
            vec3 surface=mix(vec3(1.,.551,.519),vec3(1.,.811,.742),.095+.29*rim_fire+.224*air+.22*rib);
            color=mix(color,surface,detail*.84);
            light=mix(light,.061*veil+rim_fire*.157+.073*rib,detail*.88);
            shine=mix(shine,.216*rim_fire+.21*stem+.18*rib,detail*.91);
            alpha=mix(alpha,layer,detail*.853);
            ember_tips=(.714*stem+.33*rib)*detail;
        }
    }else if(stage<3.5){
        float angle=a+2.*age+4.*r;
        float swallow=pow(.5+.5*cos(angle*3.),5.);
        float sparks=line(fold(a-age*1.42,12.),.056)*thick(r,.78,.911);
        float arc=line(r-.64,.033)*smoothstep(.03,.79,cos(angle*3.+.7));
        float flash=line(r-.577,.013);
        alpha=arc+.78*rim+.44*soft+sparks+flash*.43+swallow*thick(r,.17,.798)*.45;
        shine=arc+sparks*.88+rim*.57;
        light=.16*soft;
        float haze=body*(1.-smoothstep(.816,.985,r));
        alpha+=haze*(.673+.128*swallow);
        color=mix(color,mix(vec3(.766,.811,1.),vec3(.678,.948,1.),swallow),haze);
        shine+=haze*(.18*swallow+.16*flash);
        // Three long-arm spirals converge at the caster. The central
        // light is brightest only at the start of the pull.
        float path=abs(fold(angle-.5,3.))*r;
        float core=line(path,.009)*thick(r,.164,.84);
        float beam=line(r-.84,.012)+core+.84*flash;
        alpha+=haze*beam;
        color=mix(color,vec3(.956,.871,1.),min(1.,beam*haze));
    }else if(stage<4.5){
        float h=hexagon(p);
        float ring=line(h-.796,.02);
        float secondary=line(h-.73,.012);
        float markers=thick(r,.61,.92)*line(fold(a,6.),.044);
        alpha=ring+secondary*.81+markers+.26*line(h-.734,.173);
        shine=ring*.61+markers;
    }else if(stage<5.5){
        float tick=line(r-.86,.067)*line(fold(a,48.),.086);
        float solid=line(r-.73,.036);
        float dials=line(r-.623,.013)+line(r-.929,.016);
        float chase=smoothstep(.31,.99,cos(2.*a+age*6.91));
        alpha=tick+solid+.78*dials+.59*chase*soft;
        shine=solid*.63+tick*.77;
        color=mix(tint.rgb,vec3(1.,.905,.5),chase*.79);
    }else if(stage<6.5){
        // A broken shell, with a sharp cross through it on a rejected hit.
        vec2 cross_xy=abs(p);
        float x=line(cross_xy.x-cross_xy.y,.063)*(1.-smoothstep(.4,.75,r));
        float clamp_jaw=line(r-.776,.046)*smoothstep(-.2,.41,cos(4.*a));
        alpha=x+clamp_jaw+.36*soft;
        shine=x*.82+.39*clamp_jaw;
    }else if(stage<7.5){
        float warp=texture(grain,p*.63+vec2(.0,-t*.12)).x-.5;
        float band=line(r-.816-.079*warp,.016);
        float trail=line(r-.659-.092*warp,.052);
        float swirl=pow(.5+.5*sin(a*5.+r*9.+age*5.),5.);
        alpha=.957*band+.31*soft+.34*trail+.27*swirl*thick(r,.328,.814);
        shine=band*.84+.45*trail;
        float wake=line(r-.816-.042*warp,.097);
        float vein=line(r-.809-.104*warp,.011);
        alpha+=body*(.52*wake+.88*vein);
        shine+=body*(.663*vein+.113*wake);
        color=mix(color,mix(tint.rgb,vec3(.997,.971,.863),.42),body*wake);
        if(body>.23&&tint.r>tint.b+.13){
            float pointed=smoothstep(.23,.76,body);
            float f=a*.15915494;
            float red_arc=abs(r-.816-.133*strand(f-age*.061,157.,.033));
            float gold_arc=abs(r-.815-.126*strand(f+.047*age,179.,.831));
            float tangle=abs(r-.815-.078*strand(f-.067*age,138.,.619));
            float wire=line(min(red_arc,min(gold_arc,tangle)),.012);
            float hot_arc=line(gold_arc,.009);
            float lit_band=1.-smoothstep(.068,.093,abs(r-.816));
            alpha=mix(alpha,.769*lit_band+.71*wire,.932*pointed);
            color=mix(color,mix(vec3(.976,.229,.238),vec3(1.,.735,.543),wire),pointed*.89);
            shine=mix(shine,.088*lit_band+.22*wire,.71*pointed);
            ember_tips=.891*hot_arc*pointed+.13*wire*pointed;
        }
    }else if(stage<8.5){
        // A node divides into four. The health marks ride the orbit.
        float birth=clamp(age*2.,.0,1.);
        float sector=fold(a+.44-age*.96,4.)*1.5707963;
        vec2 cell=r*vec2(cos(sector),sin(sector))-vec2(.23+.43*birth,.0);
        vec2 q=abs(cell);
        float crosspoint=min(max(q.x-.045,q.y-.138),max(q.x-.138,q.y-.045));
        float heart=1.-smoothstep(-.015,.017,crosspoint);
        float wall=line(length(cell)-.196,.023);
        float dna=thick(r,.24,.714)*line(sin(a*2.-r*8.+age*3.),.126);
        alpha=heart+wall*.86+dna*.48+.39*soft;
        shine=.88*heart+wall*.45+.25*dna;
        color=mix(tint.rgb,vec3(.48,1.,.69),heart);
    }else if(stage<9.5){
        // Clock and casing. The long hand sweeps back, the short one settles.
        float index=thick(r,.684,.874)*line(fold(a,12.),.064);
        float tick=thick(r,.789,.858)*line(fold(a,60.),.069);
        float angle=a+1.570796-6.283185*(1.-age)*(1.-age);
        float hand=line(sin(angle)*r,.026)*thick(r,.068,.653)*step(.0,cos(angle));
        float small=angle+2.61-2.291*age;
        float h2=line(sin(small)*r,.042)*thick(r,.069,.452)*step(.0,cos(small));
        float wake=pow(.5+.5*cos(angle-.24),14.)*thick(r,.064,.762);
        alpha=soft*.35+rim+line(r-.628,.013)*.71+tick*.54+index+hand+h2+.43*wake+line(r-.064,.025);
        shine=.61*index+.74*hand+.53*h2+.57*rim+.32*tick;
        color=mix(tint.rgb,vec3(1.,.714,.152),h2+index*.88);
    }else if(stage<10.5){
        // Two courses recede towards the same gate.
        float l=abs(fold(a+.137+age*.83,6.));
        float slot=line(r-.77+.167*l,.033)*smoothstep(.041,.174,l);
        float reed=sin(a*3.+age*5.9-r*5.);
        float sweep=line(r-.67+.123*reed,.018);
        float gate=line(abs(p.x)-.27,.047)*thick(r,.1,.534);
        float curb=line(r-.49,.024)*smoothstep(.41,.61,abs(p.y)*2.);
        float wind=thick(r,.33,.847)*pow(.5+.5*sin(r*16.+age*8.),4.);
        alpha=slot+sweep+.91*gate+curb+.34*wind+.27*soft;
        shine=.62*slot+.78*gate+.83*curb+.47*sweep;
        color=mix(tint.rgb,vec3(.21,1.,.89),smoothstep(-.48,.48,p.x));
    }else if(stage<11.5){
        // Crossed links; a travelling gap breaks the truce.
        vec2 hand=p*vec2(1.,1.18);
        float links=length(vec2(abs(hand.x)-.291,hand.y));
        float chain=line(links-.409,.037);
        float line2=line(links-.317,.012);
        float race=.5+.5*cos(2.*a+age*6.1);
        float cut=smoothstep(.0,.093,abs(p.x)-max(.0,phase));
        alpha=(chain+.75*line2+.23*line(links-.439,.116))*cut+.31*rim*race;
        shine=.8*chain*cut+.39*rim+.45*line2;
        color=mix(vec3(.23,.92,1.),tint.rgb,smoothstep(-.14,.14,p.x));
    }else if(stage<12.5){
        // Latch teeth travel in from the outer edge.
        float sector=fold(a,8.)*6.283185;
        float leaf=abs(sin(sector*.5));
        float wall=.58+.21*leaf+.134*(1.-age);
        float jaws=line(r-wall,.034)+.67*line(r-wall+.089,.018);
        float rail=thick(r,.49,.873)*line(sector,.218);
        float bar=line(p.x+p.y,.067)*(1.-smoothstep(.58,.747,r));
        alpha=.83*jaws+.71*rail+bar+.42*soft+.4*rim;
        shine=jaws*.52+.92*rail+.81*bar;
    }else if(stage<13.5){
        // Signal iris. The slit opens first; the pupil and scan follow.
        float aperture=.23+.25*smoothstep(.07,.34,age)-.21*smoothstep(.73,1.,age);
        float almond=abs(p.y)-aperture*(1.-pow(abs(p.x)/.857,1.72));
        float edge=line(almond,.034);
        float iris=line(r-aperture*.78,.033);
        float pupil=line(r-aperture*.51,.019);
        float lens=thick(r,aperture*.29,aperture*.76)*(.45+.54*pow(.5+.5*sin(31.*a),4.));
        float sweep=pow(.5+.5*cos(a-age*6.28),21.)*thick(r,.34,.91);
        float wire=line(r-.739,.013)*smoothstep(.18,.44,abs(p.y));
        alpha=edge+iris+pupil+.49*lens+.48*sweep+wire;
        shine=.8*edge+.86*iris+.91*pupil+.35*wire;
        color=mix(tint.rgb,vec3(.247,.87,1.),lens);
    }else if(stage<14.5){
        // Narrow chevrons, drawn through the centre as the phase opens.
        float gap=abs(p.x)-.21*abs(p.y);
        float trail=fract(age*.83);
        float phase1=line(gap-.371*trail,.046);
        float phase2=line(gap-.25-.371*trail,.036);
        float phase3=line(gap-.54-.36*trail,.018);
        float flash=pow(.5+.5*cos(a*4.),3.)*soft;
        alpha=(phase1+.73*phase2+.58*phase3)*(1.-smoothstep(.58,.91,abs(p.y)))+.48*flash;
        shine=.64*phase1+.74*phase2+.57*flash;
    }else if(stage<15.5){
        // A lunar mask that closes into a dark pupil.
        float e=smoothstep(.0,.76,age);
        float cover=length(p+vec2(.39*(1.-e),.12));
        float moon=thick(r,.03,.651)*smoothstep(.554,.647,cover);
        float eclipse=line(r-.714,.016)+line(cover-.646,.016)*.51;
        float curtain=(1.-smoothstep(.1,.79,r))*.362;
        float drops=line(r-.819,.038)*smoothstep(.39,.812,cos(a*14.+age*4.));
        alpha=.79*moon+.84*eclipse+drops*.72+curtain;
        shine=.71*eclipse+.41*moon+.42*drops;
        color=mix(vec3(.073,.029,.247),tint.rgb,smoothstep(.42,.697,r)+moon*.41);
    }else{
        // A wave front for the local machinery, independent of the trap's decal.
        float e=r+.079*sin(6.*a-.79+age*7.);
        float one=line(e-.836,.031);
        float two=line(e-.734,.013);
        float fins=thick(r,.591,.791)*line(fold(a+age*.57,18.),.085);
        alpha=one+two+.68*fins+.38*soft;
        shine=one*.59+.73*fins+.42*two;
    }
    alpha*=1.-smoothstep(.925,.997,rad);
    alpha*=tint.a;
    if(alpha<.012)discard;
    vec3 glass=min(vec3(1.),mix(color,vec3(.91,.964,.954),clamp(shine*.72,0.,.897))+color*light);
    // Compress the broad body in bright spells. Keep narrow hot strokes
    // above the veil so the silhouette, cuts and gold trim survive.
    if((stage<3.5&&wing>.0)||(stage>6.5&&stage<7.5)){
        float energy=dot(glass,vec3(.213,.715,.072));
        bool ember=(stage>1.5&&stage<2.5)||(stage>6.5&&tint.r>tint.b+.13);
        float foot=ember?.718:.839;
        float toe=ember?.154:.112;
        float top=max(0.,energy-foot);
        float value=foot+toe*top/(top+toe);
        if(energy>foot)glass*=value/energy;
        if(ember)glass=mix(glass,vec3(1.,.428,.367),.123*smoothstep(.566,.926,energy));
    }
    ALBEDO=mix(glass,vec3(1.,.926,.799),clamp(ember_tips,.0,1.));
    ALPHA=clamp(alpha,.0,.98);
}
