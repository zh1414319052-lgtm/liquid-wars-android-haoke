// SPDX-License-Identifier: GPL-3.0-or-later
// Six real faces and two bevels per tip. Cooler, darker root, high key glints.
shader_type spatial;
render_mode unshaded, cull_disabled;
varying vec3 dye;
varying vec4 flight;
varying vec3 shape;
void vertex(){
    shape=VERTEX;
    flight=INSTANCE_CUSTOM;
    dye=COLOR.rgb;
    // The inverse transpose of the differently-scaled crystal axes.
    vec3 lengths=vec3(length(MODEL_MATRIX[0].xyz),length(MODEL_MATRIX[1].xyz),length(MODEL_MATRIX[2].xyz));
    NORMAL=normalize(NORMAL/max(lengths*lengths,vec3(.0001)));
}
float band(float x,float k){return 1.-smoothstep(k*.18,k,abs(x));}
void fragment(){
    vec3 n=normalize(NORMAL);
    if(!FRONT_FACING)n=-n;
    float fac=clamp(n.z,.0,1.);
    float frost=pow(1.-fac,2.);
    float key=max(.0,dot(n,normalize(vec3(-.54,.62,.49))));
    float lamp=max(.0,dot(n,normalize(vec3(.59,.41,.71))));
    vec3 R=reflect(vec3(0.,0.,-1.),n);
    float speck=pow(max(.0,dot(R,normalize(vec3(-.53,.75,.39)))),13.);
    float edge=band(abs(UV.x-.5)-.5,.062);
    float v=clamp(UV.y,.0,1.);
    float fault=v+.095*UV.x;
    float streak=band(fault-.39,.022)+.62*band(fault-.336,.009)+.35*band(fault-.747,.014);
    float reflection=band(R.x+.41*R.y+.6,.24)+.51*band(R.z-.33,.25);
    float light=.27+.35*key+.23*lamp+.21*frost+.35*v;
    vec3 icy=mix(dye*vec3(.44,.57,.74),dye,light);
    icy+=vec3(.1,.137,.25)*key;
    icy+=mix(dye,vec3(1.),.77)*(.37*edge+.21*streak+speck*1.2+.22*reflection+.23*frost);
    icy+=vec3(.68,.86,1.)*pow(v,7.)*.44;
    icy=mix(icy,dye*.2,.29*(1.-smoothstep(.0,.38,v)));
    icy+=vec3(.78,.91,1.)*flight.y*band(v-flight.x,.21);
    // Compress just the glints, retaining the darker facet boundaries.
    vec3 tip=max(vec3(0.),icy-.68);
    icy=min(icy,vec3(.68))+.316*tip/(.316+tip);
    ALBEDO=max(vec3(.015),icy);
}
