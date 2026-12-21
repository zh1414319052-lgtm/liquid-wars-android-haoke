// SPDX-License-Identifier: GPL-3.0-or-later
// Distinguish the powered metal in a rotating induction core from the
// amber and pearl inlays of a field cell. Colour is per physical face.
shader_type spatial;
render_mode unshaded,cull_disabled;
uniform bool cell=false;
uniform bool voltage=false;
uniform vec3 bounce=vec3(1.);
uniform vec3 patina=vec3(1.);
uniform float pulse=0.;
uniform bool dug=false;
uniform sampler2D cuts:filter_linear,repeat_disable;
uniform float clock=0.;
varying vec3 p;
void vertex(){
    p=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
}
void fragment(){
    if(!cell&&dug&&texture(cuts,p.xz/vec2(1200.,720.)).a>.295)discard;
    vec3 srgb=max(vec3(0.),1.055*pow(COLOR.rgb,vec3(.41666667))-.055);
    float incidence=abs(dot(NORMAL,normalize(vec3(-.46,.59,.78))));
    float dark=.386+.499*incidence;
    vec3 projected=srgb*vec3(.86,1.08,1.22)*(dark*1.18);
    if(cell&&voltage)projected=mix(srgb*dark*1.18,srgb*(.97+.21*incidence),smoothstep(.586,.8,srgb.r));
    if(!voltage){
        // PBR bronze in warm or cool bounced light. A collecting piece
        // catches a little extra light from its own halo during play.
        float gold=smoothstep(.37,.75,srgb.r)*smoothstep(.045,.235,srgb.r-srgb.b);
        vec3 undertone=mix(vec3(.027,.05,.086),vec3(.072,.045,.104),gold);
        vec3 lacquer=srgb*bounce*vec3(.91,1.,1.026)*(.352+.57*incidence);
        float exposure=cell?.773:.95;
        projected=undertone+(lacquer+.063*pow(incidence,9.))*(exposure+.265*pulse);
        projected=min(projected,vec3(.95,.91,.942));
    }
    ALBEDO=projected*patina;
}
