// Sculpted cap and channel share the packed survey UVs. Direct light and
// occlusion use the scene sun and its shadow map in both materials.
shader_type spatial;
render_mode diffuse_burley,specular_schlick_ggx,cull_back;
uniform sampler2D albedo_map: source_color,filter_linear_mipmap,repeat_disable;
uniform sampler2D grain: filter_linear_mipmap,repeat_enable;
uniform sampler2D field_tex: filter_linear,repeat_disable;
uniform sampler2D soundings: filter_linear,repeat_disable,hint_default_white;
uniform float surf=0.0;
uniform float shallows=0.0;
uniform vec3 tones[6];
uniform bool dug=false;
uniform bool scouting=false;
uniform sampler2D shade_map: filter_linear,repeat_disable,hint_default_black;
uniform bool bed=false;
uniform float water=0.0;
uniform float heat=0.0;
uniform float dusk=0.0;
uniform float clock=0.0;
uniform vec3 tint=vec3(1.0);
uniform float bias=0.0;
varying vec2 pt;
void vertex(){
    pt=(MODEL_MATRIX*vec4(VERTEX,1.)).xz;
}
void fragment(){
    vec2 patch_uv=pt/vec2(1200.,720.);
    float cut=dug?texture(field_tex,patch_uv).a:0.;
    if(!bed&&cut>.31)discard;
    vec4 a=texture(grain,pt*vec2(.005,.009)-clock*vec2(.017,.008)*water);
    vec4 b=texture(grain,pt*vec2(.010,-.019)+clock*vec2(.005,.016)*water);
    vec2 dir=a.rg*.72+b.gr*.44-.58;
    float rough=(a.b*.66+b.b*.34-.5);
    vec2 uv=UV+dir*.00086*water;
    vec3 c=texture(albedo_map,uv).rgb;
    if(bed){
        vec2 at=pt/vec2(1200.,720.);
        // Only small refracted highlights move. Depth comes from the exact
        // collision mask. A fixed clock (gallery or reduced motion) is stable.
        if(surf>.0){
            float depth=texture(soundings,at).r*127.5;
            float shore=1.-smoothstep(7.,42.,depth);
            float swell=depth*0.336+clock*1.74+dir.r*3.2+2.*rough;
            float seam=pow(max(0.,cos(swell)),5.);
            float scatter=smoothstep(.28,.84,a.b*.59+b.g*.67);
            float foam=shore*surf*scatter*seam*smoothstep(.8,5.,depth);
            float flicker=shore*smoothstep(.52,.88,b.b)*smoothstep(.32,.83,a.b);
            c+=vec3(.54,.79,.82)*foam*.54+vec3(.086,.159,.191)*flicker;
            // Suspended chalk and ice filter the shallow-water glint.
            c*=1.-shallows*shore*smoothstep(.14,.43,c.g);
        }
        vec4 ink=texture(field_tex,at);
        float mass=ink.r;
        float wake=ink.b;
        float behind=texture(field_tex,at-vec2(.005,.0064)).r;
        float dark=smoothstep(.035,.5,behind);
        int team=clamp(int(floor(texelFetch(field_tex,clamp(ivec2(at*vec2(480.,288.)),ivec2(0),ivec2(479,287)),0).g*6.375+.001)),0,5);
        vec3 film=tones[team];
        if(cut>.18)c=mix(c,vec3(.145,.2,.248),smoothstep(.18,.51,cut));
        float plume=max(0.,wake-mass*.94);
        float pulse=pow(max(0.,sin(25.*plume+rough*5.-clock*2.6)),5.);
        c=mix(c,vec3(.014,.044,.063),smoothstep(.01,.33,mass)*.85);
        // A short, soft contact shadow stays directly beside the wet edge.
        float contact=smoothstep(.016,.138,mass);
        c*=1.-.51*dark-.20*contact;
        c+=film*(.43+rough)*wake+film*(.41*plume+.28*pulse*smoothstep(.024,.42,plume));
        c+=vec3(.21,.27,.26)*(1.-smoothstep(.02,.077,abs(plume-.16+rough*.076)))*plume;
        c*=1.-.21*smoothstep(.014,.069,mass)*(1.-smoothstep(.128,.34,mass));
        float sunray=smoothstep(.48,.79,dot(dir,vec2(-.95,.45)));
        c+=vec3(.21,.35,.42)*sunray*water;
        c+=rough*(.044+water*.051);
        if(heat>.0){
            float seam=smoothstep(.12,.53,c.r-c.b)*heat;
            c+=vec3(.2,.069,.011)*seam*(.65+.35*sin(clock*2.+pt.x*.06+pt.y*.02));
        }
        if(dusk>.0){
            float firefly=pow(max(a.a-.25,0.),7.)*dusk;
            c+=vec3(.33,.75,.87)*firefly*(.64+.36*sin(clock*1.7+b.a*23.));
        }
        ROUGHNESS=.82-.36*water+.08*rough;
        SPECULAR=.071+.054*water;
        NORMAL_MAP=vec3(.5+dir*(.034+.138*water),1.);
        // The ground texture already contains ambient shadowing in the
        // narrow passes. Roll off highlights under the direct key.
        vec3 toned=mix(c,vec3(dot(c,vec3(.2126,.7152,.0722))),.039+.047*water);
        ALBEDO=(.132+toned*.57+bias)*tint;
        if(scouting){
            // Light grain on unrevealed ground. Narrow isocontour along the
            // edge of vision also tracks separated squads and moving fog.
            float obscured=texture(shade_map,at).r;
            vec2 step_uv=vec2(1./200.,1./120.);
            float gx=texture(shade_map,at+vec2(step_uv.x,0.)).r-texture(shade_map,at-vec2(step_uv.x,0.)).r;
            float gy=texture(shade_map,at+vec2(0.,step_uv.y)).r-texture(shade_map,at-vec2(0.,step_uv.y)).r;
            float border=min(1.,length(vec2(gx,gy)));
            float shimmer=.55+.45*cos(dot(pt,vec2(.285,.214))+.56*clock);
            float stroke=(1.-smoothstep(.0,.375,abs(obscured-.5)))*(.6+.4*shimmer);
            vec3 mist=ALBEDO*vec3(.76,.85,.99)+vec3(.017,.017,.032)*(.8+rough*.45);
            ALBEDO=mix(ALBEDO,mist,obscured);
            ALBEDO+=vec3(.083,.175,.218)*(stroke+border*.26);
        }
    }else{
        vec3 frost=mix(c,vec3(dot(c,vec3(.21,.71,.08))),.046);
        ALBEDO=(.087+.64*frost+rough*.036+bias)*tint;
        NORMAL_MAP=vec3(.5+dir*.213,1.);
        ROUGHNESS=.73+rough*.14;
        SPECULAR=.129;
    }
}
