// SPDX-License-Identifier: GPL-3.0-or-later
// An accretion disc seen obliquely. Its back half bends up around a circular
// shadow. The near side crosses in front. Both sample the same rotating flow.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
uniform sampler2D grain:filter_linear_mipmap,repeat_enable;
uniform float phase;
uniform float opacity;
uniform float spin;
uniform float mass;
uniform float calm;
varying vec2 local;
void vertex(){
    local=VERTEX.xy;
}
float bar(float value,float size){return 1.-smoothstep(.0,size,abs(value));}
float line(float value,float width){return 1.-smoothstep(.0,width+fwidth(value)*.736,abs(value));}
float pulse(float x){return pow(.5+.5*cos(x),8.);}
void fragment(){
    vec2 p=local;
    float r=length(p);
    if(r>1.)discard;
    float opening=smoothstep(.064,1.,phase);
    float hot=smoothstep(.748,1.,phase);
    float core=.129+.199*opening+.013*mass;
    float sweep=.197+.064*opening+.021*sin(spin*.71)*(1.-calm);
    float c=cos(sweep),s=sin(sweep);
    vec2 q=vec2(c*p.x+s*p.y,c*p.y-s*p.x);
    float angle=atan(q.y,q.x+.00001);
    float t=spin*(1.-.68*calm);
    float guard=r-core;
    float key=smoothstep(.34,.94,opening);
    float w=.011+fwidth(r)*.69;
    float shadow=1.-smoothstep(-w,.0,guard);
    float halo=exp(-abs(guard)*12.8);
    vec3 pearl=vec3(1.,.968,1.);
    vec3 lavender=vec3(.587,.331,.993);
    vec3 rose=vec3(1.,.443,.751);
    vec3 mercury=vec3(.171,.741,1.);
    vec3 apricot=vec3(1.,.779,.337);
    // At a glancing angle, higher orbits are visible over the far limb.
    float distance_x=q.x;
    float x=abs(distance_x);
    float z=abs(q.y);
    float bend=1.-smoothstep(.0,core*1.68,x);
    float farSide=smoothstep(-.019,.019,q.y);
    float bend_y=mix(.035,(.66*core+.057),farSide)*bend;
    float thick=.298+.075*smoothstep(.1,.91,x)+.057*bend*farSide;
    float y=(z-bend_y)/thick;
    float disk=length(vec2(distance_x,y));
    float azimuth=atan(y*(farSide*2.-1.),distance_x+.00001);
    vec2 orbit=vec2(cos(azimuth),sin(azimuth));
    float bank=clamp((disk-core-.031)*1.46,.0,1.);
    float speed=1./(.109+disk);
    vec2 sample_pos=vec2(disk*2.49,azimuth*.159155);
    vec2 cloud=texture(grain,sample_pos+vec2(.095,-.248)*t).xy-.5;
    vec2 fine=texture(grain,sample_pos*vec2(4.7,2.)+vec2(.231,-.406)*t).zy-.5;
    float grit=.77*cloud.x+.47*cloud.y+.44*fine.x;
    float knot=azimuth*3.+t*4.7+speed*21.+grit*2.6;
    float inner=core+.068+.021*sin(azimuth*3.+t*.53);
    float dr=disk+grit*.028;
    float dust=bar(dr-.624,.368);
    float cloudRing=bar(dr-(inner+.114),.155);
    float curl=bar(dr-(inner+.114),.082);
    float zone=smoothstep(inner-.035,inner+.053,dr)*(1.-smoothstep(.69,.913,dr));
    float detail=pulse(71.*dr+azimuth*3.+t*2.+grit);
    float warp=pulse(132.*disk-knot*.61+cloud.x*2.);
    float rim=line(dr-inner-.016,.029);
    float stream=line(dr-.665-.031*sin(knot),.021);
    float grainy=(cloudRing*.81+curl*.44+detail*.64+warp*.34)*(.79+grit);
    float thin=bar(dr-.82,.058)*pulse(azimuth*3.+t*2.+disk*18.);
    float light=zone*(.216+grainy+.315*dust)+1.27*rim+.42*stream+.8*thin;
    light*=smoothstep(-.012,.052,y);
    light*=1.-shadow*farSide;
    // Fast, approaching gas at the left, a cold blue return current below it.
    float swing=clamp(.56-.44*orbit.x+grit*.31,.0,1.);
    vec3 spectrum=mix(mercury,rose,swing);
    vec3 diskColor=mix(spectrum,apricot,clamp(.37+grit*.71+.39*curl,.0,.89));
    diskColor=mix(diskColor,pearl,clamp(.63*rim+.37*detail+.34*warp+.23*curl,.0,.84));
    diskColor+=vec3(.239,.149,.069)*min(1.,light);
    // Secondary image, lensed round the edge of the black disk.
    float rings=bar(guard-.031,.067);
    float d=guard+.006*cloud.x;
    float lens=line(d-.015,.013)+.42*line(d-.051,.009)+.18*line(d-.099,.006);
    float sun=pow(.5+.5*cos(angle+.63),5.);
    float turn=pulse(4.*angle+6.1*guard+t*2.7);
    vec3 fringe=mix(lavender,mercury,.45+.45*sin(angle+t*.93));
    vec3 horizon=mix(fringe,rose,sun);
    vec3 abyss=vec3(.009,.001,.032)+vec3(.028,.009,.058)*smoothstep(.0,core,r);
    vec3 air=vec3(.102,.012,.23)+fringe*halo*.83;
    vec3 base=mix(air,abyss,shadow);
    base+=horizon*(.551*rings+.211*turn*halo+.188*halo);
    base+=pearl*(.76*lens+.57*sun*rings);
    float a=max(shadow,clamp(halo*1.29+.39*rings+.31*lens,.0,1.));
    float ringLight=clamp(light,.0,1.);
    base=mix(base,diskColor,ringLight);
    base+=horizon*(.067*mass+.15*hot)*dust*ringLight;
    a=max(a,ringLight);
    ALBEDO=min(base,vec3(1.));
    ALPHA=clamp(a*opacity*(1.-smoothstep(.86,1.,r)),.0,.998);
}
