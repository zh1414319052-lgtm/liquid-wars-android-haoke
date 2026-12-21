// SPDX-License-Identifier: GPL-3.0-or-later
// A world-space strand between two measured points. Supports a travelling
// frozen lance, a gravity wake that narrows into the throat, wing arcs and jets.
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;
varying vec2 curve;
varying vec4 glow;
varying vec4 life;
varying float power_k;
uniform float clock;
uniform float calm;
void vertex(){
    life=INSTANCE_CUSTOM;
    glow=COLOR;
    float u=VERTEX.x;
    vec3 p=MODEL_MATRIX[3].xyz;
    vec3 e=MODEL_MATRIX[0].xyz;
    float distance_x=length(e);
    float w=length(MODEL_MATRIX[1].xyz);
    vec3 axis=normalize(e);
    vec3 ortho=cross(axis,INV_VIEW_MATRIX[2].xyz);
    vec3 side=normalize(ortho+INV_VIEW_MATRIX[0].xyz*.001);
    float style=life.x;
    float age=life.y;
    float key=life.z;
    float gravity=life.w;
    float time=clock*(1.-.86*calm);
    float a=u;
    float f=sin(u*3.1415926);
    float fang=.0;
    float strength=1.;
    vec3 path=vec3(.0);
    if(style<.5){
        // Grow, ride the front, then let the tail catch up.
        float start=smoothstep(.27,1.,age);
        float end=smoothstep(.0,.58,age);
        a=mix(start,end,u);
        float swell=sin(3.14159*a);
        float drift=sin(a*32.+key*6.)+sin(a*67.+age*12.+key*5.)*.58;
        path=side*(gravity+.137*w*drift)*swell;
        path.y+=min(58.,distance_x*.16)*swell;
        fang=a;
        strength=mix(.6,1.,u);
    }else if(style<1.5){
        float slide=fract(age+key);
        float start=max(.0,slide*1.92-.92);
        a=mix(start,min(slide*1.92,1.),u);
        float radius=length(e.xz)*(1.-a);
        float turn=(.34+1.46*a)*a*gravity;
        mat2 whirl=mat2(vec2(cos(turn),sin(turn)),vec2(-sin(turn),cos(turn)));
        vec2 current=whirl*(e.xz*(a-1.));
        path.xz=current-e.xz*(a-1.);
        path.y+=sin(a*3.14159)*(3.6+12.*key)+7.*a;
        vec3 follow=normalize(vec3(-current.x-current.y*turn,.001,-current.y+current.x*turn));
        side=normalize(cross(follow,INV_VIEW_MATRIX[2].xyz)+INV_VIEW_MATRIX[0].xyz*.001);
        strength=clamp(f*2.,.0,1.)*smoothstep(.0,.09,slide)*(1.-smoothstep(.91,1.,slide));
        fang=1.-a;
    }else if(style<2.5){
        // Arcing steam jets and radial shards.
        float start=max(.0,age*1.31-.31);
        a=mix(start,min(age*1.32,1.),u);
        float bounce=4.*a*(1.-a);
        path+=side*sin(3.14159*a)*(gravity+sin(9.*a+key*3.)*3.);
        path.y+=(.17+key*.13)*distance_x*bounce;
        fang=u;
    }else if(style<3.5){
        float wave=sin(time*4.+key*6.);
        path=side*(gravity+wave*3.)*f;
        path.y+=min(distance_x*.24,85.)*f;
        fang=.65+.17*wave;
    }else{
        // A looping wing composed around the two anchors of a local seal.
        path=vec3(.0,gravity,.0)*f;
        path+=side*(key-.5)*w*f;
        fang=1.-u;
    }
    power_k=strength;
    float across=w*(.2+.8*min(1.,f*2.1))*(.53+.61*fang);
    curve=vec2(u,VERTEX.y);
    vec3 root=p+e*a+path+side*VERTEX.y*across;
    POSITION=PROJECTION_MATRIX*VIEW_MATRIX*vec4(root,1.);
}
float ray(float x,float d){return 1.-smoothstep(.0,d,abs(x));}
void fragment(){
    float u=curve.x;
    float v=curve.y;
    float k=life.z;
    float f=max(.0,sin(u*3.14159));
    float time=clock*(1.-.8*calm);
    float tail=sin(17.*u-11.*time+.43*k)*.23;
    float core=ray(v,.271);
    float mist=ray(v,.97);
    float line=ray(v-tail-.31,.082)+ray(v+tail+.39,.106);
    float point=pow(.5+.5*cos(u*59.-time*21.+k*9.),7.);
    float glowline=ray(v,.64)*point;
    float light=.27*mist+.76*core+.21*line+.32*glowline;
    light*=power_k*smoothstep(.0,.23,f);
    vec3 color=mix(glow.rgb*1.14,vec3(.96,.977,1.),.534*core+.086*line);
    ALBEDO=min(color,vec3(1.));
    ALPHA=.923*clamp(glow.a*light,.0,1.);
}
