// SPDX-License-Identifier: GPL-3.0-or-later
// Two nearest-filtered RGBA8 texels identify a live physical hexagon. The
// emission belongs to the spark gap only. Keep the cathode dark even in a pack.
shader_type spatial;
render_mode unshaded,cull_disabled,skip_vertex_transform;
uniform sampler2D residents : filter_nearest,repeat_disable;
uniform vec3 tones[6];
uniform vec4 effects[6];
uniform bool contrast=false;
uniform float calm=0.;
uniform float clock=0.;
uniform float pitch=2.5;
uniform float distant=0.;
uniform float contact=0.;
uniform float distance_light=0.;
uniform float copper=0.;
// Height of the ground under every drop.
uniform sampler2D tier_map:filter_linear,repeat_disable;
uniform vec2 span=vec2(1200.,720.);
varying vec2 poi;
varying float depth;
varying flat vec4 ink;
varying flat vec4 charge;
varying flat vec4 power;
void vertex(){
    int index=INSTANCE_ID*2;
    ivec2 ij=ivec2(index%512,index/512);
    ivec4 a=ivec4(floor(texelFetch(residents,ij,0)*255.+.5));
    vec4 b=floor(texelFetch(residents,ij+ivec2(1,0),0)*255.+.5);
    int wide=int(b.a);
    int x=a.x+(a.y%4)*256+((wide/2)%4)*1024;
    int z=a.y/4+(a.z%16)*64+((wide/8)%2)*1024;
    int side=clamp((a.z/16)%8,0,5);
    float hp=float(a.z/128+(a.w%8)*2)*.1;
    float glow=float(a.w/8)/31.;
    float seed=b.b/255.;
    vec2 previous=(b.rg-128.)/96.;
    vec2 at=vec2(float(x)+.5*float(z%2),float(z))+previous*.77;
    power=effects[side];
    float heat=glow*glow;
    float angle=(sin(clock*3.7+seed*190.)*.5+.5)*(1.-calm);
    ink=vec4(tones[side],float(side));
    charge=vec4(seed,hp,heat,float(wide%2));
    poi=VERTEX.xz;
    depth=VERTEX.y;
    float width=(.492+.011*distant+.015*power.z+.051*heat);
    float height=2.2+(1.1+seed*.061+angle*.024+heat*.37+VERTEX.y)*pitch;
    vec2 planar=(at+poi*width*vec2(1.,1.128))*pitch;
    if (power.w>.2)height+=39.*power.w;
    height+=textureLod(tier_map,at*pitch/span,0.).r*127.5;
    VERTEX=(VIEW_MATRIX*vec4(planar.x,height,planar.y,1.)).xyz;
}
void fragment(){
    vec2 a=abs(poi);
    float r=max(a.y*1.1547005,a.x+a.y*.57735027);
    float pix=clamp(fwidth(r)*.47,.014,.32);
    vec3 tint=ink.rgb;
    float seed=charge.x;
    float heat=charge.z;
    float animated=(1.-calm);
    float lit=.74+.29*step(.264,seed)+.045*cos(seed*181.+clock*3.1)*animated;
    float outer=1.-smoothstep(.927-pix,.927+pix,r);
    float ring=outer*smoothstep(.627-pix,.627+pix,r);
    float core=mix(.347,.476,step(.5,fract(seed*41.1)))*step(.14,fract(seed*7.3));
    float face=(1.-smoothstep(core-pix,core+pix,r))*(.487+.513*charge.y);
    float top=.58-.23*poi.x-.25*poi.y;
    float flash=mix(.04,.61,step(.917,seed));
    float band=ring*(.927+flash*.107)+face*(.737+flash*.49);
    vec3 shell=tint*(.213+.284*top)*lit;
    vec3 led=mix(tint*1.15,vec3(1.),.32+flash*.32);
    bool blue=!contrast&&tint.r<.32&&tint.b>.94;
    bool rose=!contrast&&tint.g<.24&&tint.r>.94;
    if(rose)led=mix(tint*1.24,vec3(1.,.83,.918),.531+flash*.35);
    if(blue)led=mix(vec3(.095,.74,1.08),vec3(.9,.977,1.),.504+flash*.52);
    vec3 c=mix(shell,led,clamp(band*(1.23+flash)*lit,.0,1.));
    c+=tint*(.096*outer+.085*(1.-r));
    c+=vec3(.28,.32,.35)*flash*face;
    float rim=smoothstep(.34,.84,depth);
    c*=.628+.372*rim;
    float scale=smoothstep(.094,.246,pix);
    c=mix(c,tint*(.76+seed*.21)+vec3(.119*seed),.36*scale);
    c+=scale*vec3(.034,.04,.057)*step(.48,seed);
    if(blue)c+=vec3(.031,.063,.143)*band+vec3(-.018,.006,.056)*outer;
    if(rose)c+=vec3(.102,-.034,-.028)*outer+vec3(.12,-.017,.018)*band;
    // A few faceted highlights, deliberately absent on the faint rings
    // so that a transfer remains brighter than the adjacent units.
    float bevel=clamp(.56-.45*poi.y-.31*poi.x,.0,1.);
    c+=vec3(.059,.067,.072)*(bevel-.49)*ring*(1.-distant);
    c+=vec3(.049,.055,.063)*face*smoothstep(.78,.995,seed);
    // Violet crystal uses the smoky base between conductors. The six-side
    // material has a smaller white highlight than the blue and red pair.
    if(!contrast&&tint.b>.96&&tint.r>.57&&tint.g<.48){
        c*=vec3(.812,.838,.981);
        c+=vec3(.008,.021,.067)*band;
    }
    if(!contrast&&tint.r>.94&&tint.g>.55&&tint.b<.2)c*=vec3(1.,.902,.789);
    c=mix(c,vec3(.58,.846,.991),power.x*(.24+.327*ring));
    // The brass line belongs on the outer insulator. A gold wash over
    // the whole chip made protected rose and orange squads indistinct.
    float shield=power.y*smoothstep(.817-pix*.41,.956+pix*.41,r);
    float glint=.71+.29*cos(seed*19.17+clock*4.*animated-poi.y*2.4);
    c=mix(c,vec3(.98,.72,.255),shield*glint*.64);
    c+=vec3(.078,.039,.019)*power.y*ring;
    // When the side has a map buff, accents travel along the conductor.
    // Do not bleach the dark spaces between boosted violet and rose cells.
    float sweep=.48+.52*cos(2.94*clock*animated+seed*11.7+poi.x*2.77);
    c+=vec3(.36,.58,.47)*power.z*(.012+.099*ring*sweep);
    c=mix(c,vec3(.811,.961,1.),min(1.,heat*(.46+.24*ring)+charge.w*.17));
    if(contrast){
        float mark=ink.a;
        float notch=mark<.5?1.:(mark<1.5?1.-smoothstep(.07,.159,a.y):(mark<2.5?1.-smoothstep(.066,.166,a.x):(mark<3.5?1.-smoothstep(.056,.173,abs(a.y-a.x)):(mark<4.5?1.-smoothstep(.046,.155,abs(poi.y-poi.x)):1.-smoothstep(.09,.22,min(a.x,a.y))))));
        c+=vec3(.61)*notch*(1.-smoothstep(.29,.48,r));
    }
    // A narrow shoulder protects the brightest blue rim when several
    // emitters touch. Keep midtone contrast and unlit cathodes intact.
    c=min(c,vec3(1.));
    float value=dot(c,vec3(.2126,.7152,.0722));
    // Preserve the raised shoulder at play scale. The very brightest
    // sparks keep the existing roll-off.
    float mid=smoothstep(.30,.493,value)*(1.-smoothstep(.62,.80,value));
    float crest=blue?mix(.39,.92,smoothstep(.61,.87,value)):1.;
    c+=mid*vec3(.041,.054,.056)*crest;
    // A cooler, brighter rebate below the light restores the facets at
    // mobile scale. Accent brightens at larger gatherings of teams.
    if(blue)c+=vec3(.021,.033,.027)*smoothstep(.055,.29,value)*(1.-smoothstep(.34,.515,value));
    if(!blue&&!rose)c+=vec3(.038,.032,.047)*smoothstep(.335,.61,value)*(1.-smoothstep(.693,.785,value));
    // Reflected arc light on the glass shoulder in combat. The recesses
    // stay dark. Diffuse blue in quiet formations gets a smaller highlight.
    float bounce=contact*(1.-distant);
    float rebate=smoothstep(.148,.405,value)*(1.-smoothstep(.62,.815,value));
    if(blue){
        c+=vec3(.081,.069,.044)*bounce*rebate;
        c+=vec3(.019,-.035,-.002)*rebate*(1.-contact);
    }else if(rose){
        c+=vec3(.033,.045,.032)*bounce*rebate;
    }else{
        c+=vec3(.031,.032,.035)*bounce*rebate;
    }
    value=dot(c,vec3(.2126,.7152,.0722));
    float tail=max(.0,value-.715);
    float knee=.715+.22*tail/(.22+tail);
    if(value>.715)c*=knee/value;
    // Facets of the rare pearl centres catch a cold pin of light.
    // Leave their insulating rims and the unlit part of the pack untouched.
    float pearl=step(.917,seed)*face*(1.-.76*distant);
    // Ground reflection on the shoulder when ranks meet. Preserve a dark
    // channel between the tiles and let occasional pearls catch the light.
    float light_mid=smoothstep(.245,.423,value)*(1.-smoothstep(.66,.803,value));
    // The near view resolves each chip's dark glass lip. Recover some
    // light lost to minification when the camera pulls back in a melee.
    float minified=mix(.072,1.,distance_light)*mix(.884,1.15,smoothstep(.036,.137,pix));
    c+=vec3(.039,.045,.042)*light_mid*(.026+.974*bounce)*minified;
    // The master has smoked glass, two conductor finishes and a pearl,
    // all attached to the same cell throughout motion and capture. At
    // distance keep the team readable even on a sub-pixel shoulder.
    float cold=1.-step(.27,seed);
    float cone=clamp(ring*.94+face*.79,.0,1.);
    float lip=smoothstep(.825-pix,.963+pix,r);
    float sheen=clamp(.623-.433*poi.y-.267*poi.x,.0,1.);
    if(blue||rose){
        vec3 deep=blue?vec3(.228,.542,.875):vec3(.916,.276,.432);
        vec3 ice=blue?vec3(.791,.889,.992):vec3(1.,.664,.759);
        vec3 lit_glass=blue?vec3(.208,.502,.746):vec3(.738,.177,.351);
        vec3 unlit_glass=blue?vec3(.013,.259,.485):vec3(.451,.017,.146);
        vec3 filament=mix(ice,deep,cold);
        vec3 groove=mix(lit_glass,unlit_glass,cold);
        groove*=1.-.272*lip;
        // The enamel reflects neighbouring chips at the wider play scale.
        // Keep a thin, much darker contact groove on unlit red electrodes.
        float recess=(1.-cone)*(1.-.29*lip);
        float ambient=mix(.21,1.,distance_light)*recess;
        if(blue){
            groove+=vec3(.139,.129,.121)*ambient*(1.-.381*cold);
            groove+=vec3(.069,.111,.088)*recess*(1.-distance_light)*(1.-.911*cold);
        }else{
            groove+=vec3(.145,.101,.094)*ambient*(1.-.671*cold);
            groove+=vec3(.101,.044,.073)*recess*(1.-distance_light)*(1.-cold);
        }
        vec3 chip=mix(groove,filament,clamp(ring*1.102+face*.984,.0,1.));
        chip+=(.093+.041*cold)*(sheen-.54)*(.48+.52*ring);
        float lens=(.55+.45*sheen)*face;
        if(blue){
            chip+=vec3(.114,.071,.043)*lens;
        }else{
            chip+=vec3(.0,.072,.066)*lens;
        }
        chip+=vec3(.068,.071,.064)*contact*(1.-cold)*distance_light*(1.-cone);
        // Keep a charged front brighter than the rest and leave the
        // frost, brass rim, boosted sweep and accessibility palette intact.
        float magic=max(power.x,max(power.y*.78,power.z*.4));
        float weight=(1.-smoothstep(.025,.415,heat))*(1.-.889*distant)*(1.-magic);
        c=mix(c,chip,weight*mix(.821,.87,cold));
    }else if(!contrast){
        float deep=cold*(1.-distant)*(.071+.081*cone);
        c=mix(c,tint*.68,deep);
        // Ocher conductors have a dark copper seat and a bright warm edge.
        // Keep their value distinct from the yellow-green army beside it.
        bool ocher=tint.r>.97&&tint.g<.821&&tint.b<.28;
        bool mint=tint.g>.92&&tint.b>.51;
        float relief=(1.-distant)*(1.-max(power.x,power.y))*(1.-heat);
        if(ocher){
            vec3 base=mix(vec3(.773,.442,.146),vec3(.535,.247,.012),cold);
            vec3 high=mix(vec3(.998,.674,.457),vec3(.826,.413,.097),cold);
            vec3 amber=mix(base,high,cone)*(.92+.122*sheen-.221*lip);
            c=mix(c,amber,.713*relief);
        }else if(mint){
            vec3 tone=mix(vec3(.571,.871,.795),vec3(.228,.652,.392),cold);
            c=mix(c,tone,.364*relief);
        }else if(tint.b>.9){
            // A dim indigo enamel around the violet cells prevents a
            // pale haze at busy junctions. Preserve their lavender lens.
            vec3 base=mix(vec3(.442,.341,.674),vec3(.206,.149,.434),cold);
            vec3 high=mix(vec3(.772,.685,.937),vec3(.485,.406,.723),cold);
            vec3 violet=mix(base,high,cone)*(.984+.058*sheen-.176*lip);
            c=mix(c,violet,relief*.604);
        }else{
            c+=vec3(.079,.083,.127)*(1.-cone)*distance_light*relief;
        }
    }
    // A recessed gasket under a cluster should remain dark even with
    // strong neighbouring arcs. Do not suppress lit faces or spell light.
    if(!contrast){
        float recess_y=dot(c,vec3(.213,.715,.072));
        // A small cell covers fewer samples. Let the lacquer fill the
        // gaps only at that scale, preserving the dark pick-up grooves
        // on the larger cells of a coarser basin.
        float fine=1.-smoothstep(1.978,2.116,pitch);
        float glaze=mix(fine,1.,distance_light);
        float low=smoothstep(.115,.277,recess_y)*(1.-smoothstep(mix(.374,.353,glaze),mix(.559,.482,glaze),recess_y));
        float middle=smoothstep(.346,.484,recess_y)*(1.-smoothstep(.593,.714,recess_y));
        float unbound=bounce*(1.-heat)*(1.-max(power.x,power.y));
        if(rose){
            c+=vec3(.128,.087,.062)*copper*unbound*(.43+.57*glaze)*(1.-.91*cone)*(1.-.54*cold);
        }else if(blue){
            c+=vec3(.071,.042,.014)*copper*unbound*glaze*(1.-cone)*(1.-cold);
        }
        // Retain the team hue on a warm floor. Only colour the glass
        // between filament and edge, never the white core of a hit.
        float warm=copper*unbound*(1.-glaze)*(1.-cone)*(1.-.71*cold);
        if(blue)c+=vec3(-.021,.003,.016)*warm;
        if(rose)c+=vec3(.014,-.009,.003)*warm;
        float plate=blue?mix(-.53,1.,glaze):(.282+.718*glaze);
        c+=middle*unbound*vec3(.023,.025,.024)*plate*(1.-.451*distance_light);
        c*=1.-mix(.239,.213,glaze)*low*unbound;
    }
    ALBEDO=mix(c,vec3(.947,.986,1.),.85*pearl);
}
