// SPDX-License-Identifier: GPL-3.0-or-later
// Camera-facing light, diamond, flight streak, particulate mist or snow.
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;
varying vec2 at;
varying vec4 dye;
varying vec4 life;
uniform sampler2D grain:filter_linear_mipmap,repeat_enable;
void vertex(){
    at=VERTEX.xy;
    dye=COLOR;
    life=INSTANCE_CUSTOM;
}
float stripe(float x,float w){return 1.-smoothstep(w*.07,w,abs(x));}
void fragment(){
    vec2 p=at;
    float rr=dot(p,p);
    if(rr>1.)discard;
    float r=sqrt(rr);
    float hot=.0;
    float light=.0;
    if(life.x<.5){
        light=(1.-r)*(1.-r)*(.48+.52*(1.-rr));
        hot=pow(1.-r,7.);
    }else if(life.x<1.5){
        vec2 q=abs(p);
        float heart=stripe(r,.41);
        float ray=stripe(min(q.x,q.y),.117/(1.+2.1*r))*(1.-r);
        float mini=stripe(q.x-q.y,.064)*stripe(r,.62);
        light=heart*.77+ray+mini*.44+.22*(1.-r)*(1.-r);
        hot=heart+.87*ray;
    }else if(life.x<2.5){
        float w=1.-rr;
        light=pow(w,4.);
        hot=pow(w,12.);
    }else if(life.x<3.5){
        vec2 v=p*vec2(.63,.54)+vec2(life.z*.53,life.z*.39+life.y*.37);
        vec2 cloud=texture(grain,v).xy;
        float curl=.16+.84*cloud.x+.36*(cloud.y-.5);
        light=(1.-r)*(1.-r)*(.54+curl);
        hot=light*light*life.w;
    }else if(life.x<4.5){
        float a=atan(p.y,p.x);
        float d=abs(sin(a*3.));
        float b=stripe(d,.102)*(1.-smoothstep(.63,.97,r));
        b+=stripe(.59-r+d*.2,.066)*(1.-smoothstep(.1,.77,d));
        light=b+pow(1.-r,4.);
        hot=b*.67;
    }else{
        // A short four-ray glint. The centre is occluded by the actual
        // 3D charm while the two unequal arms skim past either side.
        vec2 q=abs(p);
        float d=min(q.y*(1.+q.x*7.),q.x*(1.+q.y*7.));
        float tip=stripe(d,.092);
        light=tip*1.112*(1.-smoothstep(.36,.98,r))+.49*stripe(d,.162)*(1.-r);
        hot=tip;

    }
    // Multiple volleys can cross the same formation. Bound the light
    // at each layer so the rim retains the colour of the cast.
    vec3 light_tint=mix(dye.rgb,vec3(1.),min(.91,hot*.70));
    ALBEDO=min(light_tint*(1.11-.14*min(hot,1.)),vec3(.948,.967,1.));
    ALPHA=.94*clamp(light*dye.a,.0,1.);
}
