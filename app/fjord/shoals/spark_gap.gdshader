// SPDX-License-Identifier: GPL-3.0-or-later
shader_type spatial;
render_mode unshaded,blend_add,cull_disabled,depth_draw_never;
varying vec2 at;
varying vec4 hue;
varying vec4 pulse;
void vertex(){
    at=VERTEX.xy;
    hue=COLOR;
    pulse=INSTANCE_CUSTOM;
}
float line(float d,float w){
    return 1.-smoothstep(w*.32,w,d);
}
void fragment(){
    vec2 p=at;
    float rate=pulse.x;
    float seed=pulse.y;
    float light=0.;
    float hot=0.;
    if(pulse.z>1.32){
        // Soft spill only under a live relay head. The white filament
        // itself is drawn separately so that it stays narrow in a crowd.
        float r=dot(p,p);
        if(r>1.)discard;
        light=(1.-r)*(1.-r)*(.43+.42*(1.-r));
    }else if(pulse.z>.81){
        vec2 q=abs(p);
        float r=length(p);
        if(r>1.)discard;
        float a=min(q.x,q.y);
        hot=pow(max(0.,1.-r),5.)+line(a,.046/(.73+r))*(1.-r);
        light=pow(max(0.,1.-r),2.);
    }else if(pulse.z>.47){
        float u=p.x*.5+.5;
        hot=line(abs(p.y),.16)*u;
        light=line(abs(p.y),.66)*u*u;
    }else{
        // Analytically continuous jitter at seven samples with fixed ends.
        float u=clamp(p.x*.668+.5,.0,1.);
        float k=6.999*u;
        float offset=fract(sin((floor(k)+seed*41.)*46.383)*274.337)-.5;
        float next=fract(sin((floor(k)+1.+seed*41.)*46.383)*274.337)-.5;
        float wiggle=mix(offset,next,fract(k))*sin(u*3.14159);
        float bolt=length(vec2(max(abs(p.x)-.74,0.),p.y-.578*wiggle));
        light=pow(max(0.,1.-bolt),3.)*.671;
        // Each segment has the same fixed endpoints as its physical edge.
        // The local return stroke moves towards the front of the chain.
        float surge=1.-smoothstep(.07,.34,abs(rate*1.21-u));
        hot=line(bolt,.146+.101*(1.-rate)+.045*surge);
        light+=.197*line(bolt,.481)*surge;
    }
    ALBEDO=hue.rgb*light+vec3(.82,.92,1.)*hot;
    ALPHA=hue.a;
}
