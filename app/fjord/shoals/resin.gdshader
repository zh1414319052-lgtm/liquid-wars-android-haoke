// SPDX-License-Identifier: GPL-3.0-or-later
// The moving front is a displaced surface. Geometry, marks on the floor and
// ejecta share the exact density and velocity field; only light is animated.
shader_type spatial;
render_mode unshaded, cull_disabled;
uniform sampler2D field_tex:filter_linear,repeat_disable;
uniform sampler2D grain:filter_linear_mipmap,repeat_enable;
uniform vec3 tones[6];
uniform vec2 directions[6];
uniform vec4 effects[6];
uniform bool contrast=false;
uniform float clock=0.;
uniform float calm=0.;
uniform float energy=1.;
uniform float shine_boost=1.;
varying vec2 at;
varying float crown;
const vec2 span=vec2(1200.,720.);
#include "res://shoals/meniscus.gdshaderinc"
void vertex(){
    at=(MODEL_MATRIX*vec4(VERTEX,1.)).xz;
    crown=head(at,clock,calm);
    VERTEX.y=crown;
}
float fill(vec2 p){return texture(field_tex,p/span).r;}
float strip(float x,float w){return 1.-smoothstep(w*.12,w,abs(x));}
float glint(vec3 a, vec3 b, float k){return pow(clamp(dot(a,b),.0001,1.),k);}
void fragment(){
    vec2 uv=at/span;
    vec4 field=texture(field_tex,uv);
    float level=field.r;
    if(level<.069)discard;
    // Never interpolate packed team IDs. Reconstruct a signed seam from
    // the four neighbouring mass samples. Empty texels have zero vote.
    vec2 texel=uv*vec2(480.,288.)-.5;
    ivec2 low=clamp(ivec2(floor(texel)),ivec2(0),ivec2(478,286));
    vec2 f=fract(texel);
    vec4 bilinear=vec4(1.-f.x,f.x,1.-f.x,f.x)*vec4(1.-f.y,1.-f.y,f.y,f.y);
    vec2 a0=texelFetch(field_tex,low,0).rg;
    vec2 a1=texelFetch(field_tex,low+ivec2(1,0),0).rg;
    vec2 a2=texelFetch(field_tex,low+ivec2(0,1),0).rg;
    vec2 a3=texelFetch(field_tex,low+ivec2(1,1),0).rg;
    vec4 ids=floor(vec4(a0.g,a1.g,a2.g,a3.g)*255.+.5);
    ivec4 who=clamp(ivec4(floor(ids*.025+.0001)),ivec4(0),ivec4(5));
    vec4 mix_ratio=clamp((ids-vec4(who)*40.)/31.,vec4(0.),vec4(1.));
    float clash=dot(bilinear,mix_ratio);
    vec4 vote=bilinear*vec4(a0.r,a1.r,a2.r,a3.r)*(1.-.86*mix_ratio);
    int side=who.x;
    float peak=vote.x;
    if(vote.y>peak){side=who.y;peak=vote.y;}
    if(vote.z>peak){side=who.z;peak=vote.z;}
    if(vote.w>peak){side=who.w;}
    vec4 belongs=1.-step(vec4(.5),abs(vec4(who)-float(side)));
    float own=dot(vote,belongs);
    float mass=max(.0001,dot(vote,vec4(1.)));
    float share=own/mass;
    vec3 blended=(tones[who.x]*vote.x+tones[who.y]*vote.y+tones[who.z]*vote.z+tones[who.w]*vote.w)/mass;
    vec4 mood=effects[side];
    vec2 stream=directions[side];
    float reach=length(stream);
    float flow=smoothstep(.01,.64,reach);
    vec2 course=stream*inversesqrt(.001+dot(stream,stream));
    vec2 crosswind=vec2(-course.y,course.x);
    vec3 dye=mix(blended,tones[side],smoothstep(.51,.73,share));
    vec3 crest=mix(dye,vec3(.93,1.,1.),.54);
    vec3 foam=mix(crest,vec3(1.),.81);
    vec2 wind=vec2(-.017,.011);
    float t=clock*(1.-calm*.86);
    float lap=fract(t*1.74);
    float dupe=fract(lap+.5);
    vec2 drift=stream*46.*(1.-calm*.8);
    vec3 grain_a=texture(grain,(at-drift*(lap-.5))*.011+wind*t).xyz;
    vec3 grain_b=texture(grain,(at-drift*(dupe-.5))*.011+wind*t).xyz;
    vec3 fleck=mix(grain_a,grain_b,1.-abs(lap*2.-1.))-.5;
    vec3 glaze=texture(grain,at*.0057-wind*t).xyz-.5;
    vec2 ax=vec2(3.6,0.),az=vec2(0.,3.6);
    float l=fill(at-ax),r=fill(at+ax),u=fill(at-az),d=fill(at+az);
    vec2 g=vec2(l-r,u-d);
    vec2 da=vec2(5.5,5.5),db=vec2(5.5,-5.5);
    float dg=fill(at-da)-fill(at+da);
    float dh=fill(at-db)-fill(at+db);
    vec2 wide=vec2(dg+dh,dg-dh);
    float h=.48*level+.13*(l+r+u+d);
    float ripple=dot(at,vec2(.119,.234))+t*3.44;
    float eddy=dot(at,vec2(-.179,.107))+t*3.;
    float curl=dot(at,vec2(.369,-.261))+t*3.9+.43*sin(ripple);
    vec2 swell=-vec2(.061,.119)*cos(ripple)+vec2(-.064,.038)*sin(eddy)-vec2(.096,-.069)*cos(curl);
    float atten=(1.-.85*calm)*(.89-.41*flow);
    vec2 channel=fleck.xy+crosswind*dot(crosswind,fleck.yx)*flow;
    vec2 slope=g*(.88-.18*h)+wide*.39;
    slope+=swell*atten+.179*glaze.xy+(.11+.46*flow)*channel;
    slope*=1.-.37*strip(level-.184,.138);
    vec3 normal=normalize(vec3(slope.x,1.,slope.y));
    vec3 eye=normalize(INV_VIEW_MATRIX[2].xyz);
    vec3 ray=reflect(-eye,normal);
    float facing=clamp(dot(normal,eye),.0,1.);
    float fresnel=pow(1.-facing,3.);
    float shallow=1.-smoothstep(.153,.487,h);
    float tip=smoothstep(.04,.72,dot(normal.xz,course));
    float front=1.-smoothstep(.086,.67,field.b-level);
    float bright=clamp(dot(normal,normalize(vec3(-.61,.78,-.38))),0.,1.);
    vec3 depth=dye*.189+vec3(.015,.009,.042);
    float thickness=clamp(crown*.104,0.,1.);
    float cloud=glaze.z*.5+fleck.y*.32;
    float raypath=dot(at,vec2(.014,.081))+4.*sin(eddy*.43+cloud)+ripple*.47;
    float lace=pow(.5+.5*cos(15.1*h+raypath+cloud*3.),5.);
    float pooled=clamp(.16+.615*bright+.266*thickness+.166*cloud-.26*shallow,0.,1.);
    vec3 pigment=mix(depth,dye,pooled);
    pigment+=dye*(.107*lace+.095*tip*flow+.195*cloud);
    // Total internal reflection under the near rim, then a thin dark waist.
    float lip=strip(level-.139,max(.037,fwidth(level)*.91));
    float wall=strip(level-.277,.099);
    float rim=1.-smoothstep(.075,.138,level);
    vec3 color=pigment;
    color*=1.-.31*wall;
    color+=crest*(.29*lip+.169*rim+.11*lace*thickness);
    float refl=strip(ray.x+.56+.183*ray.z,.235);
    float sky=strip(ray.z+.163-.37*sin(ray.x*4.),.083);
    float key=glint(ray,normalize(vec3(-.52,.795,-.29)),25.);
    float box=glint(ray,normalize(vec3(-.52,.795,-.29)),123.);
    float high=glint(ray,normalize(vec3(.19,.82,.45)),62.);
    float sun=glint(ray,normalize(vec3(.13,.61,-.84)),97.);
    float spec=(.47*key+.96*box+.71*high+.29*sun);
    float line=refl*strip(ray.z+.48,.36)+sky*.71*max(.0,-ray.x);
    float window=strip(ray.x-.715,.065)*strip(ray.z+.125,.356);
    float jet=strip(h-.644-.13*fleck.z-.078*sin(curl),.046)*.56+strip(level-.81+fleck.y*.21,.065)*.49;
    float wick=strip(h-.221+fleck.x*.039,.063);
    float flecks=step(.0,ray.y)*(.66+.34*bright);
    color+=foam*(spec+line*.59+window*.73)*flecks*shine_boost;
    color+=crest*(jet*(.28+.51*tip*flow)*front+fresnel*.54+wick*.21)*shine_boost;
    float pearl=strip(dot(slope,crosswind)+fleck.y*.56,.083);
    color+=crest*(.14*pearl*flow+.1*flow*strip(fleck.z-.048,.044)*thickness);
    color+=foam*(.22*lip+.12*rim+.13*shallow)*flow*tip;
    // The four state channels are actual timers from the native battle.
    if(mood.x>.01){
        vec2 s=at*.314;
        float cracks=abs(sin(s.x+s.y*.68)+cos(s.y-s.x*.39)+.31*sin(s.x*1.27+s.y));
        float frost=1.-smoothstep(.03,.18,cracks);
        vec3 trapped=mix(color*vec3(.48,.64,.81)+vec3(.15,.319,.48),vec3(.91,.98,1.),frost*.9+.08);
        color=mix(color,trapped,.92*mood.x);
    }
    if(mood.y>.01){
        float ward=pow(.5+.5*sin(dot(at,vec2(.12,.09))-t*5.),6.);
        color+=vec3(.82,.54,.129)*mood.y*(.13*thickness+.47*ward+.73*rim);
    }
    if(mood.z>.01)color+=crest*(.09+.39*lip+.211*jet)*mood.z;
    if(mood.w>.01){
        float ghost=.5+.5*cos(at.y*.59+t*5.+fleck.x);
        color=mix(color,vec3(.57,.83,1.)*(.39+ghost*.51),mood.w*.63);
    }
    if(contrast){
        float mark=sin(at.x*.41+at.y*(.26+float(side)*.251));
        color*=.76+.24*smoothstep(-.18,.19,mark);
    }
    float blade=1.-smoothstep(.051,.213,abs(share-.5));
    float seam=smoothstep(.29,.9,clash);
    float cutline=blade*smoothstep(.20,.59,clash);
    float battle=sin(clock*15.+dot(at,vec2(.53,.33)));
    color=mix(color,vec3(.168,.051,.081),seam*.53);
    color+=vec3(1.,.81,.48)*(seam*smoothstep(-.06,.91,battle+fleck.x+glaze.b)+cutline*.94);
    vec3 over=max(vec3(0.),color*energy-.774);
    ALBEDO=min(vec3(.992),min(vec3(.774),color*energy)+over/(1.+over*3.26));
}
