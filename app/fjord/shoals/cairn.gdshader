shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
uniform int kind=0;
uniform bool inlaid=false;
uniform bool dug=false;
uniform sampler2D cuts:filter_linear,repeat_disable;
uniform float reflectance=1.;
uniform float clock=0.;
uniform float warning=0.;
uniform float held=0.;
uniform sampler2D grain:filter_linear_mipmap,repeat_enable;
varying vec3 world;
void vertex(){
    world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
}
void fragment(){
    if(dug&&texture(cuts,world.xz/vec2(1200.,720.)).a>.3)discard;
    vec3 tint=max(vec3(0.),1.055*pow(COLOR.rgb,vec3(.454545))-.055);
    float smoothness=.43;
    if(kind==1){
        vec4 rip=texture(grain,world.xz*vec2(.013,.023));
        tint*=.94+.135*rip.b;
        if(tint.b>tint.r){
            tint+=vec3(.019,.03,.037)*smoothstep(.29,.75,rip.a);
            float veins=smoothstep(.915,.953,1.-abs(sin(world.x*.082+world.z*.16+rip.r*4.)));
            float pulse=sin(clock*10.)*.25+.64;
            tint=mix(tint,vec3(1.,.285,.094),warning*(pulse*.54+veins*.34));
            // Angular fractures spread outwards from the loaded centre. Only
            // pixels on the eight bridge slabs ever evaluate the pattern.
            if(warning>.01){
                vec2 p=(world.xz-vec2(540.,242.))*vec2(.047,.063);
                vec2 lattice=floor(p);
                vec2 rel=fract(p);
                float nearest=10.;
                float second=10.;
                for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
                    vec2 offset=vec2(float(i),float(j));
                    vec2 noise=lattice+offset;
                    noise=fract(sin(vec2(dot(noise,vec2(17.3,74.7)),dot(noise,vec2(43.3,21.5))))*4129.53);
                    vec2 delta=offset+vec2(.1)+noise*.8-rel;
                    float edge_dist=dot(delta,delta);
                    second=min(second,max(nearest,edge_dist));
                    nearest=min(edge_dist,nearest);
                }
                float limit=warning*5.6;
                float depth=second-nearest;
                float strength=1.-smoothstep(limit-.95,limit+.24,length(p*vec2(.93,.64)));
                float fracture=strength*(1.-smoothstep(.026,.13,depth));
                float frost=strength*(1.-smoothstep(.02,.072,abs(depth-.14)))*.48;
                tint=mix(tint,vec3(.907,.997,1.),frost);
                tint=mix(tint,vec3(.018,.128,.186),fracture*.92);
                EMISSION=fracture*warning*vec3(.095,.054,.029);
            }
            float edge=smoothstep(12.,35.,abs(world.z-242.));
            tint=mix(tint,vec3(.98,.76,.37),held*(.17+.23*edge)*(.89+.11*sin(world.x*.12-clock*3.)));
            tint+=veins*.068;
        }
        smoothness=.26;
    }else if(kind==2){smoothness=.3;}
    else if(kind==3){
        tint*=.93+.12*texture(grain,vec2(world.x*.016+world.z*.003,world.y*.091)).b;
    }
    vec3 base=tint*(kind==2?.796:.758)+vec3(.033,.036,.039);
    if(kind==1)base*=vec3(1.06,.965,.961);
    if(inlaid){
        base=(.048+.879*base)*reflectance;
        smoothness+=.069;
    }
    ALBEDO=base;
    ROUGHNESS=smoothness;
    SPECULAR=(kind==2?.31:.205)*(inlaid?.86:1.);
    METALLIC=kind==2?.16:.015;
}
