// SPDX-License-Identifier: GPL-3.0-or-later
// PBR contact and panel light are baked in Cycles on the sculpted static
// surfaces. Reflections move with each army. Digging exposes the dark
// cable tray underneath a pass, without leaving its old shadow behind.
shader_type spatial;
render_mode unshaded,cull_disabled;
uniform sampler2D field_tex: filter_linear,repeat_disable;
uniform sampler2D albedo_map: source_color,filter_linear_mipmap,repeat_disable;
uniform sampler2D shade_map: filter_linear,repeat_disable,hint_default_black;
uniform vec3 tones[6];
uniform bool bed=false;
uniform float lacquer=.041;
uniform float ash_fill=.0036;
// The blue frost wave is reflected in the local panels. Origin and age
// come from the actual casting cell. Zero strength outside a freeze.
uniform vec3 cold_spot=vec3(0.);
uniform bool dug=false;
uniform bool scouting=false;
uniform float clock=0.;
varying vec3 metric;
void vertex(){
    metric=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
}
void fragment(){
    vec2 pt=metric.xz;
    vec2 cell=pt/vec2(1200.,720.);
    vec4 state=texture(field_tex,cell);
    float cut=dug?state.a:0.;
    vec2 uv=(pt+vec2(300.,144.))/vec2(1800.,1008.);
    vec3 c=texture(albedo_map,uv).rgb;
    if(!bed&&cut>.295)discard;
    if(bed){
        vec2 under=abs(fract(pt*.106)-.5);
        if(cut>.16){
            vec3 bore=vec3(.045,.066,.105)+vec3(.01,.032,.075)*step(.408,max(under.x,under.y));
            c=mix(c,bore,smoothstep(.11,.312,cut));
            c+=vec3(.194,.102,.038)*smoothstep(.26,.43,cut)*(1.-smoothstep(.59,.87,cut));
        }
        float wake=state.b;
        float mass=state.r;
        int army=clamp(int(floor(texelFetch(field_tex,clamp(ivec2(cell*vec2(480.,288.)),ivec2(0),ivec2(479,287)),0).g*6.375+.001)),0,5);
        vec3 ink=tones[army];
        float pulse=.65+.35*cos(clock*2.9+pt.x*.049+pt.y*.105);
        float rim=max(.0,wake-mass*.68);
        // At speed the spaces between hexagons expose the panel below.
        // Reflected light tints that panel, especially on red earth and lava.
        float covered=smoothstep(.039,.37,mass);
        float difference=length(c*2.-ink);
        c*=1.-(.36+.25*smoothstep(.83,1.45,difference))*covered;
        vec3 aura=ink*ink;
        float amber=max(.0,ink.r+ink.g-ink.b-1.);
        float reflected=mix(1.,.56,smoothstep(.73,1.,ink.g+.5*amber));
        c+=aura*(wake*.159+rim*(.108+.059*pulse))*reflected;
        if(scouting){
            vec2 dr=vec2(.005,.00833);
            float fog=texture(shade_map,cell).r;
            float a=abs(texture(shade_map,cell+vec2(dr.x,0.)).r-texture(shade_map,cell-vec2(dr.x,0.)).r);
            float b=abs(texture(shade_map,cell+vec2(.0,dr.y)).r-texture(shade_map,cell-vec2(.0,dr.y)).r);
            c=mix(c,c*vec3(.61,.68,.83)+vec3(.034,.036,.072),fog);
            c+=vec3(.075,.153,.218)*(a+b)*.54;
        }
    }
    // The compatibility renderer discards the very bottom of the sRGB
    // ramp on 8-bit backbuffers. Preserve the milled edge in the darks.
    vec3 foot=vec3(1.)-smoothstep(vec3(.004),vec3(.086),c);
    float warm=smoothstep(.012,.076,c.r-c.g);
    c+=foot*mix(vec3(.0025),vec3(.008,.016,.009),warm);
    float high=max(c.r,max(c.g,c.b));
    // Preserve the printed trace while softening the reflection on
    // highly polished inlays. Deep red and violet shadows read as metal.
    float trace=dot(c,vec3(.213,.715,.072));
    float shoulder=smoothstep(.30,.48,trace)*(1.-smoothstep(.52,.81,trace));
    c*=1.-lacquer*shoulder;
    // Charcoal with red reflections can still be dark even with a high
    // red channel. Put the fill on perceived luminance of those materials.
    c+=vec3(.96,1.,1.04)*ash_fill*(1.-smoothstep(.071,.175,trace));
    if(cold_spot.z>.0004){
        vec2 delta=(pt-cold_spot.xy)*.008;
        float light=cold_spot.z/(1.+dot(delta,delta));
        c+=vec3(.016,.033,.048)*light*(1.-smoothstep(.11,.42,trace));
    }
    float chroma=high-min(c.r,min(c.b,c.g));
    float toe=smoothstep(.42,.86,chroma/max(high,.002));
    ALBEDO=c+mix(vec3(.007,.008,.0086),vec3(.0114,.012,.012),toe)*(1.-smoothstep(.0,.47,high));
}
