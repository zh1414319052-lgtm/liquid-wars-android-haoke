// SPDX-License-Identifier: GPL-3.0-or-later
// Foam breaking over the lip is directional. Origin and reach are the two
// collision centres sent by the simulation, with world +Z pointing down.
shader_type spatial;
render_mode unshaded,cull_disabled,depth_draw_never,blend_mix,shadows_disabled;
uniform float clock=0.;
uniform vec3 tint=vec3(.74,.94,1.);
uniform vec2 route=vec2(1.,0.);
uniform float fuel=0.;
uniform float size_scale=1.;
uniform float opacity=1.;
uniform float quiet=0.;
uniform int role=0;
uniform int style=3;
uniform int which=0;
uniform int feature=0;
uniform int region=0;
uniform float age=0.;
uniform int stage=0;
uniform float charging=0.;
uniform sampler2D noise_tex:filter_linear_mipmap,repeat_enable;
float narrow(float x,float width){return 1.-smoothstep(width*.4,width,abs(x));}
float band(float x,float y,float w){return narrow(x-y,w);}
void fragment(){
    vec2 p=(UV-.5)*2.*size_scale;
    float r=length(p);
    if(r>1.15)discard;
    float a=atan(p.y,p.x+.0001);
    float clk=clock*(1.-.92*quiet);
    vec3 color=tint;
    float alpha=.0;
    float hot=0.;
    float pixel=max(.018,fwidth(r));
    if(role<2){
        float beat=sin(clk*3.2)*.055+.895;
        float swirl=clk*2.;
        float flash=pow(max(0.,cos(a*4.-swirl)),36.);
        float lit=band(r,.73,.039);
        float glow=exp(-r*r*2.);
        color=mix(vec3(.004,.03,.049),tint,clamp(3.*lit+.92*r,0.,1.));
        alpha=.343*(1.-smoothstep(.66,.78,r))+.46*lit;
        alpha+=band(r,beat,pixel*1.4+.018)*(.45+flash*.55);
        float energy=smoothstep(.07,.87,charging);
        float c=band(r,.62,.055)*step(fract(a*.159155+.25),charging);
        hot=.42*lit+flash*band(r,.878,.115)+c;
        color+=glow*(.4+energy*.64)*tint;
        alpha+=glow*r*.23+c*.86;
        if(role==1){
            float meridians=narrow(sin(4.*a),.235);
            alpha+=meridians*band(r,.91,.214);
        }
    }else{
        float live=float(stage==2||stage==3);
        float on=float(stage>0);
        float warn=float(stage==1);
        vec2 spin=vec2(dot(p,route),p.y*route.x-p.x*route.y);
        float rate=clk*(.37+1.98*live);
        vec3 pattern=texture(noise_tex,vec2(a*.125+clk*.05,r*.74-rate*.044)).rgb;
        float foam=pattern.r*.067+pattern.b*.084-.071;
        float rip=sin(r*24.-rate*4.+pattern.r*6.);
        float front=(1.-smoothstep(.93,1.,r));
        float teeth=narrow(fract(a*3.8197+.5)-.5,.27);
        float pre=(.4+.6*pow(.5+.5*cos(clk*13.),3.))*warn;
        float ring=band(r,.974,max(.024,pixel*1.4));
        float stripe=band(r,.89,max(.01,pixel));
        alpha=(ring*(.12+.18*teeth)+stripe*.105)*(1.-on);
        alpha+=ring*(.46+.26*teeth+pre*.27)*on+stripe*.21*on;
        float refill=1.-smoothstep(.0,.048,abs(r-fuel*.92));
        hot=on*(.54*ring+.16*stripe);
bool stolen=stage==3;
        bool braced=stolen && feature==8;
        int effect=style;
        // During a cast display the actual borrowed effect, including the
        // opposite direction, the protected passage and the paired gates.
        if(stolen&&!braced){
            if(feature==10)effect=9;
            else if(feature==7)effect=2;
            else if(feature==11)effect=1;
            else if(feature==3||feature==12)effect=11;
            else if(feature==15)effect=0;
            else if(feature!=5)effect=18;
        }
        float age_now=age*(1.-.94*quiet);
        float advance=fract(age_now/1.65)*2.-1.;
        float crest=fract(age_now/1.71);
        float idle=.24+.76*on;
        float pattern_alpha=0.;
        float spark=0.;
        float radius_px=max(.008,pixel*.7);
        float u=spin.x;
        float v=spin.y;
        float arc=abs(v);
        if(effect==5&&region==2){
            // Bridge shears in two. Draw a branched fissure and a pair
            // of flanks travelling away from it, exactly normal to the axis.
            float stepper=floor((u+1.)*7.);
            float w=sin(stepper*4.38)*.04;
            float nx=fract((u+1.)*7.);
            float shear=mix(w,sin((stepper+1.)*4.38)*.04,nx);
            float branch=abs(fract(u*2.67+.154)-.52+v*sign(sin(stepper*.17))*1.3);
            float hair=narrow(branch,max(.033,pixel*1.8))*(1.-smoothstep(.12,.48,arc));
            float seam=narrow(v-shear,max(.018,pixel*1.4));
            float wave=fract(age_now*1.17)*.965;
            float breaking=band(arc,wave,.117)*live;
            float grit=step(.54,texture(noise_tex,spin*.36+clk*.018).r);
            float splits=narrow(v-shear,.089);
            float arrow=abs(u)-.015;
            float force=band(arc+.46*abs(fract(arrow*2.+.5)-.5),.36+.119*live,.043);
            float frost=front*max(0.,1.-arc*1.53);
            pattern_alpha=(.13*grit+.12)*frost+front*(.63*seam+.35*hair+.21*splits+.56*breaking+.51*force);
            spark=front*(seam+.48*hair+.4*force+breaking);
            if(braced){
                float pin=band(r,.274,.035)+narrow(u,.036)*(1.-smoothstep(.28,.43,arc));
                pattern_alpha=.31*frost+.47*pin+force*front*.21;
                spark=pin*front;
            }
        }else if(effect==2||effect==3){
            float dir=stolen&&feature==5?-1.:1.;
            float swirl=cos(a*4.-r*9.3-clk*dir*(.59+4.3*live)+foam*6.);
            float fins=pow(max(0.,swirl),4.)*(.9-.3*r);
            float outward=effect==2?-dir:dir;
            float stream=band(fract(r*2.8-.58*clk*outward-.3*a*.15915),.52,.17);
            float white=pow(max(0.,rip),4.);
            float rim=band(r,.25,.133);
            pattern_alpha=front*((effect==3?fins:stream)*(.43+.43*live)+white*.17)+rim*.26;
            spark=front*(.64*(effect==3?fins:stream)+.34*white+rim*.38);
            color=mix(tint,vec3(.034,.115,.221),1.-smoothstep(.08,.28,r));
            pattern_alpha+=(1.-smoothstep(.08,.42,r))*.76*live;
        }else if(effect==9){
            float pull=fract(r*6.+clk*1.6);
            float gate=band(r,.64,.037)+.6*band(r,.723,.024);
            float hairs=narrow(cos(a*3.-rate),.37)*band(r,.623,.25);
            float cells=pow(max(0.,cos(a*7.+r*13.-rate)),5.);
            pattern_alpha=.32*front*pull+.72*gate+.53*hairs+.21*front*cells;
            spark=gate+hairs*.92+cells*front*.21;
            color=mix(vec3(.03,.044,.123),tint,smoothstep(.08,.67,r));
        }else if(effect==1||effect==7||effect==10||effect==16){
            vec2 origin=p;
            float beat=effect==1?1.410:effect==10?1.38:effect==7?1.71:1.05;
            float f=fract(age_now/beat);
            if(effect==16){
                float off=(mod(floor(age_now/1.05),3.)-1.)/3.;
                origin-=vec2(off,which==0?-off:off);
            }
            float rho=length(origin);
            if(stolen&&feature==5)f=1.-f;
            float launch=band(rho,.075+.93*f,.133);
            float echo=band(rho,.27+.49*f,.066);
            float shocks=band(fract(rho*3.-age_now/beat+.03),.56,.135);
            float radial=narrow(sin(atan(origin.y,origin.x+.001)*7.),.215);
            float coal=narrow(foam+sin(rho*7.-clk)*.022,.02);
            if(effect==10||effect==16){
                float splash=max(.0,1.-rho*1.7);
                pattern_alpha=front*((.24+.46*coal)*(.37+.59*live)+splash+.44*launch);
                spark=front*(splash*.86+launch*.68+coal*.45);
            }else if(effect==7){
                pattern_alpha=front*(shocks*.44+launch*.46+echo*.31);
                spark=front*(.64*launch+.26*echo+.26*shocks);
            }else{
                pattern_alpha=front*(.57*launch+.41*echo+.51*radial*band(r,.49,.32));
                spark=front*(.61*launch+.38*radial+.23*echo);
            }
        }else if(effect==4||effect==6||effect==11){
            vec2 tile=spin*.33;
            float q=texture(noise_tex,tile+vec2(.01*clk,-.023*clk)).r;
            float f=texture(noise_tex,vec2(.078,.2)-tile*.7+.021*clk).g;
            if(effect==6){
                pattern_alpha=front*(.27+.54*f+q*.16);
                spark=front*.35*(f+q);
            }else if(effect==4){
                float pools=band(fract(q*4.1+f*.31),.5,.14);
                pattern_alpha=front*(pools*.41+f*.27+.16);
                spark=front*(pools*.54+.28*f);
            }else{
                float twist=cos(a*7.+sin(r*8.+clk*.39)*.92);
                float roots=narrow(twist,max(.14,radius_px*4.))*smoothstep(.04,.33,r);
                float hold=step(fract(age_now/1.15),.374);
                pattern_alpha=front*(.65*roots+.21*f+.53*band(r,.42+.31*hold,.048));
                spark=front*(roots*.6+.47*hold);
            }
        }else if(effect==14||effect==15||effect==17){
            float jag=sin(v*39.+floor(clk*17.)*.67)*.017+sin(v*13.+floor(clk*17.)*4.3)*.051;
            float wall=band(u+jag*float(effect==14),advance,effect==14?max(pixel,.026):.076);
            float rail=band(arc,.264,max(pixel,.014));
            float box=(1.-smoothstep(.15,.165,abs(u-advance)))*(1.-smoothstep(.196,.22,arc));
            float hatch=step(.41,fract(u*6.+v*6.));
            float seam=narrow(sin(8.*v),.29);
            float side_warning=pow(max(0.,cos(14.*u+11.*arc-clk*.87)),6.);
            pattern_alpha=front*(.21*side_warning+wall*.64*live);
            spark=wall*front;
            if(effect==14){
                float forks=band(u-jag*1.74,advance-.13,.027);
                pattern_alpha+=front*(forks*.42+.31*band(u,advance,.28))*live;
                spark+=front*forks*.82;
            }else if(effect==15){
                pattern_alpha+=front*(.54*hatch*band(u,advance,.17)+.12*seam);
            }else{
                pattern_alpha+=front*(rail*.43+box*live*(.33+.41*hatch));
                spark+=box*.72*front;
            }
        }else if(effect==18){
            float wheel=band(r,.674,.032)+.35*band(r,.551,.031);
            float dial=narrow(sin(a*6.+rate),.29);
            float spokes=dial*band(r,.63,.268);
            float swirl=pow(max(.0,cos(a*3.+rate*2.-r*7.)),5.);
            pattern_alpha=front*(.16+.65*wheel+.6*spokes+.18*swirl);
            spark=front*(wheel+spokes+.29*swirl);
        }else{
            // Crosswind, spring, momentum and flood gates.
            float flip=stolen&&feature==5?-1.:1.;
            if(effect==13&&age>0.)flip*=crest<.515?1.:-1.;
            if(effect==12||effect==5)flip=sign(u+.0001);
            float track=fract(v*2.16+.5)-.5;
            float jet=narrow(fract(u*flip*1.66+abs(track)*.69-.32*rate)-.5,.109);
            float warp=band(arc,.37,.026);
            float lines=pow(max(0.,cos(v*31.+.61*sin(5.*u))),8.);
            pattern_alpha=front*(.41*jet+.16*lines+.19*warp);
            if(effect==8)pattern_alpha+=front*jet*band(u,.14,.74)*.55;
            if(effect==13)pattern_alpha+=front*narrow(rip,.33)*.27;
            spark=front*(jet*.61+lines*.39);
        }
        alpha+=pattern_alpha*idle*(.65+.29*live);
        hot+=spark*(.62*live+.22*warn);
        float warning=pre*front*(.19+.36*refill);
        alpha+=warning+refill*front*warn*.61;
        hot+=warning*.47;
    }
    if(alpha<.014)discard;
    ALBEDO=mix(color,vec3(1.,.984,.899),clamp(hot,.0,.91));
    ALPHA=clamp(alpha*opacity,0.,.989);
}
