// SPDX-License-Identifier: GPL-3.0-or-later
// World-space spiral over the real centre of the map. Telegraph -> suction.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
uniform sampler2D grain:filter_linear_mipmap,repeat_enable;
uniform float phase;
uniform float opacity;
uniform float spin;
uniform float calm;
uniform float mass;
varying vec2 local;
void vertex(){
    local=VERTEX.xy;
}
float line(float x,float w){return 1.-smoothstep(.0,w+.41*fwidth(x),abs(x));}
void fragment(){
    vec2 p=local;
    float r=length(p);
    if(r>1.)discard;
    float a=atan(p.y,p.x+.00001);
    float t=spin*(1.-.76*calm);
    float speed=smoothstep(.74,1.,phase);
    float alarm=1.-speed;
    vec2 uv=vec2(r*1.51,a*.159155+.571*r);
    float n=texture(grain,uv+vec2(.149,.16)*t).g-.5;
    float m=texture(grain,uv*vec2(2.64,2.)+vec2(.28,.34)*t).r-.5;
    float twist=a+3.63*r+1.113*t+.58*n;
    float spiral=.5+.5*sin(twist*5.);
    float swirl=.5+.5*cos(twist*4.+m*2.);
    float flow=.5+.5*sin(26.*r+a*3.+t*3.7+m*3.);
    float micro=.5+.5*sin(51.*r+a*6.+t*6.1+n*4.);
    float cut=pow(spiral,8.)*pow(flow,1.7)+.41*pow(swirl,7.)*micro;
    float twirl=pow(micro,16.)*pow(spiral,3.);
    float spoke=fract(a*1.909859-.36*t)-.5;
    float rim=line(r-.807,.009)+.32*line(r-.859,.015);
    float warn=line(r-.742+abs(spoke)*.126,.022);
    float count=line(r-.775+.34*phase,.018);
    float boundary=rim*(.91-.72*speed)+(warn+.72*count)*alarm;
    float glow=.8*cut+.33*twirl+boundary;
    float lens=1.-smoothstep(.0,.861,r);
    float shadow=.94*lens+.249*(1.-smoothstep(.417,.826,r));
    vec3 violet=mix(vec3(.29,.12,.89),vec3(.184,.882,1.),.5+.4*sin(a*2.+t*.73));
    vec3 hot=mix(vec3(1.,.46,.07),vec3(1.,.824,.452),step(.69,phase));
    vec3 color=mix(hot,violet,speed);
    vec3 ink=mix(vec3(.009,.006,.031),vec3(.079,.022,.214),swirl);
    ink+=color*(cut*1.29+.41*twirl+.32*lens*mass);
    ink=mix(ink,mix(color,vec3(1.),.38),clamp(boundary,.0,1.));
    float fade=(1.-smoothstep(.59,1.,r))*(.38*alarm+.88*speed);
    float alpha=clamp(.81*shadow+glow,.0,1.)*fade+boundary;
    ALBEDO=min(vec3(1.),ink);
    ALPHA=clamp(alpha*opacity,.0,.964);
}
