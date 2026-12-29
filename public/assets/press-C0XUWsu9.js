import{P as I,S as L,l as O,H as G,a as N,b as X,c as H}from"./layout-bduUSVQg.js";import{m as F}from"./works-DkQtnTiL.js";import"./index-C176YrG_.js";const Y=`#version 300 es
layout(location=0) in vec2 a; out vec2 v; void main(){ v = a*.5+.5; gl_Position = vec4(a, 0., 1.); }`,j=`#version 300 es
precision highp float; in vec2 v; out vec4 o; uniform sampler2D t; uniform vec2 d; uniform float s, st, pass;
void main(){
  vec2 a = vec2(0.); float w = 0.;
  for (int i = -14; i <= 14; i++) { float x = float(i)*st, g = exp(-.5*x*x/(s*s)); vec4 q = texture(t, v + d*x); a += (pass < .5 ? q.rg : pass < 1.5 ? q.rb : pass < 2.5 ? q.rb : q.gb)*g; w += g; }
  a /= w; vec4 c = texture(t, v);
  o = pass < 1.5 ? vec4(a.x, 0., a.y, 1.) : vec4(c.r, a.x, c.b, 1.);
}`,W=`#version 300 es
precision highp float; in vec2 v; out vec4 o;
uniform vec2 uRes; uniform float uS, uW, uAge, uBend, uSeed, uFrame; uniform vec4 uM, uB0, uB1;
#define ss smoothstep
float hash(vec2 p){ p = fract(p*vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x*p.y); }
float noise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3. - 2.*f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p){ float a = .5, s = 0.; for (int i = 0; i < 4; i++) { s += a*noise(p); p = p*2.03 + 17.1; a *= .5; } return s; }
float box(vec2 p, vec2 b, float r){ vec2 q = abs(p) - b + r; return length(max(q, 0.)) + min(max(q.x, q.y), 0.) - r; }
float sdPlate(vec2 p){ return box(p - vec2(uW*.5, 50.), vec2(uW*.5, 50.), 7.6); }
float sdOut(vec2 p){ return box(p - vec2(uW*.5 + (uM.z - uM.x)*.5, 50. + (uM.w - uM.y)*.5), vec2(uW*.5 + (uM.x + uM.z)*.5 - 3., 50. + (uM.y + uM.w)*.5 - 3.), 8.); }
float sdIn(vec2 p){ return box(p - vec2(uW*.5, 50.), vec2(uW*.5 - 1.5, 48.5), 6.1); }
bool onBolt(vec2 p){ return (uB0.z > 0. && distance(p, uB0.xy) < uB0.z) || (uB1.z > 0. && distance(p, uB1.xy) < uB1.z); }
/** 0 the plate, 1 its holder, 2 a bolt */
float stuff(vec2 p){ return onBolt(p) ? 2. : uFrame > .5 && sdIn(p) > 0. ? 1. : 0.; }
`,$=`${W}
uniform sampler2D tBlur;
/** a screw has a head, a small one sits in its hole */
float head(vec4 b){ return ss(1.5, 2.2, b.z); }
float bolt(vec2 p, vec4 b){
  float k = b.z > 0. ? distance(p, b.xy)/b.z : 2.; if (k > 1.) return 0.;
  float h = 1.6*sqrt(max(0., 1. - k*k*.86)) - .45, c = cos(b.w), s = sin(b.w); vec2 q = mat2(c, -s, s, c)*(p - b.xy);
  return (h - .9*(1. - ss(-.18, .12, max(min(abs(q.x), abs(q.y)) - .34, max(abs(q.x), abs(q.y)) - b.z*.56))))*head(b);
}
float sheet(vec2 p){
  float w = (fbm(p*.016 + uSeed*7.) - .5)*2.1*(1. + uAge*1.4);
  vec2 c = vec2(step(.5, fract(uSeed*3.7))*uW, step(.5, fract(uSeed*5.3))*100.); float k = max(0., 1. - length((p - c)/vec2(46., 38.))); w += uBend*9.*k*k;
  vec2 q = vec2(uW*(.2 + .6*fract(uSeed*9.1)), 30. + 40.*fract(uSeed*2.3)); return w - uBend*2.2*exp(-dot(p - q, p - q)/90.);
}
void main(){
  vec2 p = v*uRes/uS - uM.xy; vec4 b = texture(tBlur, v); float m = stuff(p);
  float h = .92*ss(.08, .62, b.r) + .5*b.g - 1.2*(1. - ss(0., 1.2, -sdPlate(p)));
  if (m > 1.5) h = h*.2 + mix(-.5, 1.1, head(uB0)) + bolt(p, uB0) + bolt(p, uB1);
  else if (m > .5) h = 1.5 + 1.7*sqrt(clamp(min(-sdOut(p), sdIn(p))/2.4, 0., 1.)) + .35*ss(.15, .6, b.b);
  o = vec4(h, b.r, b.g, sheet(p));
}`,V=`${W}
uniform sampler2D tMask, tRelief, tWear, tMark; uniform vec2 uTilt; uniform vec3 uStrip, uGreen, uGold; uniform vec4 uSeal; uniform float uEye, uDust, uFade, uChip, uFlash, uNight, uDay, uUp, uLinear;
float lamp(vec3 r, vec3 d, vec3 up, vec2 h, float ro){
  vec3 x = normalize(cross(up, d)), y = cross(d, x); float w = dot(r, d); if (w <= 0.) return 0.; float s = .02 + ro*.62; vec2 q = vec2(dot(r, x), dot(r, y));
  return ss(-h.x - s, -h.x + s, q.x)*(1. - ss(h.x - s, h.x + s, q.x))*ss(-h.y - s, -h.y + s, q.y)*(1. - ss(h.y - s, h.y + s, q.y))*(h.x*h.y)/((h.x + s*.5)*(h.y + s*.5));
}
vec3 studio(vec3 r, float ro){
  vec3 c = mix(vec3(.05, .05, .052), vec3(.30, .31, .33), ss(-.7, .9, r.y - .25*r.x));
  c += 6.5*vec3(1., .985, .96)*lamp(r, normalize(vec3(-.36, .74, .56)), vec3(0, 0, 1), vec2(.62, .15), ro); c += 2.4*vec3(.93, .97, 1.)*lamp(r, normalize(vec3(.90, .12, .42)), vec3(0, 1, 0), vec2(.07, .62), ro);
  c += .55*vec3(1., .9, .78)*lamp(r, normalize(vec3(.1, -.92, .4)), vec3(0, 0, 1), vec2(.8, .2), ro); return c + 2.6*vec3(.98, .99, 1.)*lamp(r, normalize(vec3(-.40, .36, .84)), normalize(vec3(.28, 1., 0.)), vec2(.30, .26), ro*.55);
}
vec3 day(vec3 r, float ro){
  float y = r.y; vec3 sky = mix(vec3(.78, .75, .70), vec3(.20, .36, .70), ss(0., .85, y)), gr = vec3(.27, .215, .155)*(.7 + .5*ss(-1., 0., y));
  float hz = .02 + .10*noise(vec2(atan(r.x, r.z)*5. + uSeed, 3.)) + .05*step(.55, noise(vec2(floor(atan(r.x, r.z)*22.), 7.))), s = .03 + ro*.7;
  vec3 c = mix(gr, sky, ss(hz - s, hz + s, y)); c = mix(c, vec3(.16, .14, .12), .55*(ss(-.02 - s, .0, y)*(1. - ss(hz, hz + s, y))));
  float k = max(dot(r, normalize(vec3(-.42, .72, .56))), 0.), a = max(ro*ro, .0016); return c + vec3(1., .95, .86)*min(18., .022/a)*pow(k, 2./a);
}
vec3 env(vec3 r, float ro){ return uDay > .5 ? day(r, ro) : studio(r, ro); }
vec3 rot(vec3 n){ float a = uTilt.x, b = uTilt.y; n = vec3(n.x, n.y*cos(a) - n.z*sin(a), n.y*sin(a) + n.z*cos(a)); return vec3(n.x*cos(b) + n.z*sin(b), n.y, -n.x*sin(b) + n.z*cos(b)); }
vec3 tone(vec3 x){ x *= .92; return clamp((x*(2.51*x + .03))/(x*(2.43*x + .59) + .14), 0., 1.); }
float H(vec2 uv){ return texture(tRelief, uv).r; }
void main(){
  vec2 uv = vec2(v.x, uUp > .5 ? 1. - v.y : v.y), px = uv*uRes, p = px/uS - uM.xy, one = 1./uRes; float e = 1./uS, m = stuff(p), cov = 1. - ss(-e*.7, e*.7, uFrame > .5 ? sdOut(p) : sdPlate(p));
  // the shadow it throws on what it hangs on
  vec2 q0 = p - vec2(.9, 1.9); float sh = .55*(1. - ss(-1.2, 2.4, uFrame > .5 ? sdOut(q0) : sdPlate(q0)));
  if (cov <= 0.) { o = vec4(0., 0., 0., sh); return; }
  vec2 g = clamp(vec2(H(uv + vec2(one.x, 0.)) - H(uv - vec2(one.x, 0.)), H(uv + vec2(0., one.y)) - H(uv - vec2(0., one.y)))/(2.*e), -2.6, 2.6);
  if (m < .5) { vec2 E = 1.2*uS*one; g += vec2(texture(tRelief, uv + vec2(E.x, 0.)).a - texture(tRelief, uv - vec2(E.x, 0.)).a, texture(tRelief, uv + vec2(0., E.y)).a - texture(tRelief, uv - vec2(0., E.y)).a)/2.4; }
  vec4 mk = texture(tMask, uv), re = texture(tRelief, uv), wr = texture(tWear, uv); float soft = re.g, far = re.b;
  float grain = hash(floor(px*.5) + uSeed*91.), grain2 = hash(floor(px) + uSeed*37.);
  // light from above and a little to the left: what stands proud throws a shadow
  vec2 to = normalize(vec2(-.46, -.89))*uS*one; float occ = 0.; for (int i = 1; i <= 9; i++) { float t = float(i)*.42; occ = max(occ, ss(0., .42, H(uv + to*t) - re.r - t*.78)*(1. - t*.12)); }
  float top = ss(.08, .62, soft), ao = 1. - .42*clamp(far - top*.9, 0., 1.), ro, f0, metal = 0., film = 0., ink = 0., holo = 0.; vec3 al;
  if (m < .5) {
    float eg = (fbm(p*1.3 + uSeed) - .5)*.09; ink = ss(.42 + eg, .58 + eg, mk.r);
    // worn print: the edges of what stands proud go first
    float ed = ss(.25, .62, soft)*(1. - ss(.80, .99, soft)), q1 = fbm(p*1.9 + uSeed*3.), q2 = fbm(p*.62 + uSeed*11.);
    float ch = ss(.60 - .16*uChip, .63 - .16*uChip, q1)*ss(.15, .75, ed + .18*q2)*min(1., uChip*1.6)*ss(.30, .62, fbm(p*.045 + uSeed*13.) + .22*ss(60., 100., p.y) + .12*uChip);
    ch = max(ch, ss(.70 - .05*uChip, .715 - .05*uChip, q2 + .22*(q1 - .5))*uChip); ch = max(ch, wr.r*uChip*ss(.45, .6, q1));
    film = 1. - ink; vec3 col = mix(vec3(.80, .80, .785)*mix(vec3(1.), vec3(1., .955, .83), uFade*.8), uStrip, mk.g);
    vec2 t = p/15.; t.x += .5*mod(floor(t.y), 2.); float wm = textureLod(tMark, fract(t), 0.).r*film*(1. - mk.g*.6);
    col *= 1. - .020*wm; col *= .985 + .03*grain*film;
    vec3 dark = mix(vec3(.010, .010, .011), vec3(.034, .030, .028), uFade*.8);
    // the palm in green over swords in gold: uSeal is its middle, where the swords begin, where the trunk ends, and how far it reaches to each side
    float qx = abs(p.x - uSeal.x); if (qx < uSeal.w && abs(p.y - 50.) < 45.) dark = mix(p.y < uSeal.y || (qx < uSeal.w*.1 && p.y < uSeal.z) ? uGreen : uGold, vec3(.42, .42, .38), uFade*.35);
    al = mix(col, dark, ink); al = mix(al, vec3(.60, .60, .59), ch*ink); al *= 1. - .35*wr.r*film*(1. - uChip*.4);
    ro = mix(.20, .27, ink) + .30*uFade + .22*wr.r; f0 = mix(.045 + .055*wm, .055, ink); holo = mk.b; g += (vec2(grain, grain2) - .5)*.030*film;
    // dust: low, in the corners of the letters, and flung up from the road
    float du = uDust*(.30 + .70*ss(20., 104., p.y + 14.*(fbm(p*.05 + uSeed) - .5)))*(.40 + .85*fbm(p*.13 + uSeed*5.)) + uDust*.85*clamp(far - top*.7, 0., 1.)*fbm(p*.4 + 3.) + uDust*wr.g; du = clamp(du*1.45, 0., .94);
    al = mix(al, vec3(.40, .285, .170)*(.85 + .3*grain), du*mix(.85, .60, ink)); ro = mix(ro, .95, min(1., du*1.5)); f0 *= 1. - .85*min(1., du*1.4);
    al = mix(al, vec3(.23, .095, .03), wr.b*.75); ro = mix(ro, .9, wr.b); film *= 1. - du;
  } else if (m < 1.5 && uFrame > 1.5) { // brushed alloy, the name engraved in it
    float br = noise(vec2(p.x*.045 + hash(vec2(floor(p.y*9.), 3.))*50., p.y*9.)) - .5 + .8*(noise(vec2(p.x*.09 + hash(vec2(floor(p.y*24.), 5.))*50., p.y*24.)) - .5), t = ss(.4, .6, mk.g);
    al = mix(vec3(.70, .705, .72)*(.97 + .06*br), vec3(.012), t); g.y += br*.13; f0 = mix(.7, .04, t); metal = 1. - t; ro = mix(.24, .6, t); ao = 1.;
  } else if (m < 1.5) { // black plastic, the name printed on it
    float t = ss(.4, .6, mk.g), du = uDust*(.25 + .75*ss(60., 110., p.y))*(.35 + .9*fbm(p*.2 + 9.));
    al = mix(mix(vec3(.018, .018, .019), vec3(.055, .052, .05), uFade), vec3(.72, .73, .74), t); g += (vec2(noise(p*7.), noise(p*7. + 40.)) - .5)*.20*(1. - t);
    al = mix(al, vec3(.47, .365, .245), clamp(du*.85, 0., .85)); ro = mix(.46, .95, du); f0 = .045; ao = 1.;
  } else { // a screw: nearly always dark, now and then a bright new one
    float rs = uAge*ss(.30, .70, fbm(p*.7 + uSeed)), new = step(.8, fract(uSeed*6.31))*(1. - uAge);
    al = mix(mix(vec3(.030, .029, .030), vec3(.58, .58, .57), new), vec3(.105, .046, .022), rs)*mix(1., .8, uDust); ro = mix(mix(.42, .26, new), .8, rs); f0 = mix(.06, .6, new); metal = new*(1. - rs); g *= .75; ao = 1.;
  }
  vec3 n = rot(normalize(vec3(-g.x, g.y, 1.))), V = normalize(vec3(-(p.x - uW*.5)/uEye, (p.y - 50.)/uEye, 1.)), R = reflect(-V, n), L = uDay > .5 ? normalize(vec3(-.42, .72, .56)) : normalize(vec3(-.40, .70, .62));
  float nv = max(dot(n, V), .02), kd = max(dot(n, L), 0.)*(1. - occ*(uDay > .5 ? .92 : .72));
  vec3 amb = uDay > .5 ? mix(vec3(.20, .17, .135), vec3(.27, .32, .41), .5 + .5*n.y) : mix(vec3(.19, .185, .18), vec3(.42, .43, .445), .5 + .5*n.y), key = uDay > .5 ? vec3(.86, .79, .68) : vec3(.86, .85, .83);
  vec3 dif = al*(amb*ao + key*kd)*(1. - metal), F = mix(vec3(f0), al, metal); F += (1. - F)*pow(1. - nv, 5.)*(1. - ro*.6); vec3 sp = env(R, ro)*F*mix(ao, 1., .5)*(1. - occ*.35);
  if (holo > .01) {
    float ph = R.x*5. + R.y*7. + p.x*.10 + p.y*.05, ln = .5 + .5*sin((p.x*.8 + p.y)*7.5); vec3 rb = .5 + .5*cos(6.2832*(vec3(0., .33, .67) + ph + .10*ln));
    // to one who stands here it is dark, to one there it is light, to a third it is hardly there: the plates on the road are all three
    float hs = fract(uSeed*5.17); vec3 hb = hs < .42 ? vec3(.095, .090, .088) : hs < .82 ? vec3(.50, .505, .52) : al*.93;
    dif = mix(dif, hb*(amb*ao + key*kd) + rb*(hs < .42 ? .030 : .085)*(1. - .85*uDay)*(.35 + 1.6*ss(.35, .98, dot(R, normalize(vec3(-.2, .5, .9))))), holo); sp *= 1. - .5*holo;
  }
  vec3 c = (dif + sp)*mix(1., .055, uNight);
  // headlights on it at night: the film sends the light back where it came from, the print does not
  if (uFlash > 0.) {
    float cell = .86 + .14*ss(.0, .35, abs(fract((p.x + p.y*.577)*1.25) - .5))*ss(.0, .35, abs(fract((p.y*1.155)*1.25) - .5)); vec2 h = p - vec2(uW*.46, 58.); float hot = exp(-dot(h, h)/(uW*uW*.16));
    vec3 rt = pow(al, vec3(.92))*film*cell*vec3(1., .975, .92)*2.9*(1. - .25*length((p - vec2(uW*.5, 50.))/vec2(uW, 100.)))*(.13 + 1.12*hot);
    c += uFlash*(rt*(1. - ink) + al*.10 + sp*.22 + vec3(1., .95, .86)*(m < .5 ? .10*(1. - far)*hot : .035*hot));
  }
  c = tone(c); if (uLinear < .5) c = pow(c, vec3(1./2.2)) + (grain2 - .5)/255.*1.5;
  o = vec4(c*cov, cov + (1. - cov)*sh);
}`,J=`#version 300 es
precision highp float; in vec2 v; out vec4 o; uniform sampler2D tFace; uniform mat3 uTo; uniform vec2 uOut; uniform vec3 uLight; uniform float uSoft, uGrain, uLift, uSeed;
const int N = 7;
vec2 at(vec2 p){ vec3 q = uTo*vec3(p, 1.); return q.xy/q.z; }
float hash(vec2 p){ p = fract(p*vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x*p.y); }
void main(){
  vec2 px = vec2(gl_FragCoord.x, uOut.y - gl_FragCoord.y), u0 = at(px); float r = .5 + uSoft*2., st = 2.*r/float(N), s2 = 2.*uSoft*uSoft + 1e-4, w = 0.; vec4 c = vec4(0.);
  vec2 dx = at(px + vec2(st, 0.)) - u0, dy = at(px + vec2(0., st)) - u0;
  for (int i = 0; i < N; i++) for (int j = 0; j < N; j++) {
    vec2 d = (vec2(i, j) + .5)*st - r, u = at(px + d); float g = uSoft > .02 ? exp(-max(0., dot(d, d) - .1)/s2) : 1.; w += g;
    if (u.x > 0. && u.y > 0. && u.x < 1. && u.y < 1.) c += textureGrad(tFace, u, dx, dy)*g;
  }
  c /= w; if (c.a < .003) { o = vec4(0.); return; }
  vec3 k = pow(clamp(c.rgb/c.a, 0., 1.), vec3(1./2.2)); k = uLight*(k + (1. - k)*uLift) + (hash(floor(px) + uSeed*37.) - .5)*uGrain;
  o = vec4(clamp(k, 0., 1.)*c.a, c.a);
}`,P=typeof document>"u",D=(l,e)=>P?new OffscreenCanvas(l,e):Object.assign(document.createElement("canvas"),{width:l,height:e}),_=(l,e)=>l.getContext("2d",e),K=l=>()=>(l=Math.imul(l^l>>>15,2246822507)^Math.imul(l^l>>>13,3266489909),((l^=l>>>16)>>>0)/4294967296),Q=1440,Z=480,A=900;class C{constructor(){var n;this.tools=new Map,this.beds=[],this.dot=new Uint8Array(4),this.cv=D(8,8);const e=this.cv.getContext("webgl2",{alpha:!0,premultipliedAlpha:!0,antialias:!1,depth:!1,stencil:!1,powerPreference:"low-power"});if(!e||!(e.getExtension("EXT_color_buffer_float")||e.getExtension("EXT_color_buffer_half_float")))throw Error("no press");this.gl=e,this.fb=e.createFramebuffer(),e.bindBuffer(e.ARRAY_BUFFER,e.createBuffer()),e.bufferData(e.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),e.STATIC_DRAW),e.enableVertexAttribArray(0),e.vertexAttribPointer(0,2,e.FLOAT,!1,0,0);const a=Object.entries({BLUR:j,RELIEF:$,FACE:V,LAY:J}).map(([r,o])=>{const c=e.createProgram();for(const[p,d]of[[e.VERTEX_SHADER,Y],[e.FRAGMENT_SHADER,o]]){const f=e.createShader(p);e.shaderSource(f,d),e.compileShader(f),e.attachShader(c,f)}return e.linkProgram(c),[r,c]});for(const[r,o]of a){if(!e.getProgramParameter(o,e.LINK_STATUS))throw Error(`${r}: ${e.getProgramInfoLog(o)||((n=e.getAttachedShaders(o))==null?void 0:n.map(c=>e.getShaderInfoLog(c)).join(" "))}`);this.tools.set(r,{p:o,at:new Map})}const t=D(128,128),s=_(t);s.fillStyle="#000",s.fillRect(0,0,128,128),s.fillStyle="#fff",s.translate(64,28);for(const r of[.72,-.72])s.save(),s.scale(r,.72),s.fill(new Path2D(I+L)),s.restore();this.mark=this.picture(t,!0)}static open(){try{return new C}catch{return null}}get lost(){return this.gl.isContextLost()}make(e,a=P){const t=this.pressed(e);return a&&this.gl.readPixels(0,0,1,1,this.gl.RGBA,this.gl.UNSIGNED_BYTE,this.dot),t}pressed(e){var d,f,i,b,S,h;const a=!e.to,t=e.w>=A,s=Math.min(Q,Math.max(Z,e.w*(t?1:2))),n=F(e.life.frame),r=O(e.face,e.life.crest),o=Math.min(s/(r.W+n[0]+n[2]),8),c=this.bedOf(e.face,e.life,r,o);if(a&&t)return this.size(e.w,e.h),this.light(c,e.life,e.light,null),this.cv;const p=JSON.stringify(e.light);return c.lit!==p&&((d=c.face)!=null||(c.face=this.room(c.w,c.h,!0)),this.light(c,e.life,e.light,c.face),this.gl.bindTexture(this.gl.TEXTURE_2D,c.face),this.gl.generateMipmap(this.gl.TEXTURE_2D),c.lit=p),this.size(e.w,e.h),this.run("LAY",null,e.w,e.h,{tFace:c.face,uTo:(f=e.to)!=null?f:[1/e.w,0,0,0,1/e.h,0,0,0,1],uOut:[e.w,e.h],uLight:(i=e.dim)!=null?i:[1,1,1],uSoft:(b=e.soft)!=null?b:0,uGrain:(S=e.grain)!=null?S:0,uLift:(h=e.lift)!=null?h:0,uSeed:e.life.seed}),this.cv}forget(){for(const e of this.beds.splice(0))this.drop(e)}bedOf(e,a,t,s){const n=F(a.frame),r=Math.round((t.W+n[0]+n[2])*s),o=Math.round((100+n[1]+n[3])*s),c=JSON.stringify([e.ar,e.num,t.kind,t.W,a,r]),p=this.beds.findIndex(u=>u.key===c);if(p>=0){const[u]=this.beds.splice(p,1);return this.beds.unshift(u),u}let d=r>=A?0:1;this.beds=this.beds.filter((u,x)=>{const m=u.w>=A?d++<1&&r<A:x<3;return m||this.drop(u),m});const f=this.gl,i=K(Math.round(a.seed*7919)+11),b=u=>{const x=D(r,o),m=_(x);return m.fillStyle=u,m.fillRect(0,0,r,o),m.setTransform(s,0,0,s,n[0]*s,n[1]*s),[x,m]},[S,h]=b("#000");if(h.fillStyle="#f00",h.fill(new Path2D(t.ring)),h.fillStyle="#000",h.fill(new Path2D(t.white)),h.globalCompositeOperation="lighter",h.fillStyle=h.strokeStyle="#f00",ee(h,t),t.kind!=="private"&&(h.fillStyle="#0f0",h.fill(new Path2D(t.strip))),h.fillStyle="#00f",h.fillRect(t.holo.x,t.holo.y,t.holo.w,t.holo.h),a.frame){const[u,x,m,g]=G,y=6.2/m;h.save(),h.translate(t.W/2-x*y/2,106.6-g*y),h.scale(y,y),h.fillStyle="#0f0",h.fill(new Path2D(u)),h.restore()}const q=a.bolts&&!a.frame?te(t,i):[],[U,v]=b("#000");v.globalCompositeOperation="lighter",v.lineCap="round",v.strokeStyle="#f00";for(let u=0,x=Math.round(a.age*34);u<x;u++){const m=i()*t.W,g=i()*100,y=(i()-.5)*.7+(i()<.25?1.3:0),T=3+i()*i()*46;v.globalAlpha=.25+.6*i(),v.lineWidth=.1+i()*i()*.5,v.beginPath(),v.moveTo(m,g),v.quadraticCurveTo(m+Math.cos(y)*T*.5,g+Math.sin(y)*T*.5+(i()-.5)*2,m+Math.cos(y)*T,g+Math.sin(y)*T),v.stroke()}v.fillStyle="#0f0";for(let u=0,x=Math.round(a.dust*260);u<x;u++){const m=100-i()*i()*96,g=.12+i()*i()*i()*1.7;v.globalAlpha=.35+.6*i(),v.beginPath(),v.ellipse(i()*t.W,m,g,g*(1+i()),i()*3,0,7),v.fill()}v.globalAlpha=1;for(const[u,x,m]of q){const g=v.createRadialGradient(u,x+.6,m*.7,u,x+.6,m*1.9);g.addColorStop(0,`rgba(0,0,255,${.7*a.age})`),g.addColorStop(1,"rgba(0,0,255,0)"),v.fillStyle=g,v.fillRect(u-9,x-9,18,18),i()<a.age*1.7-.35&&z(v,u+(i()-.5)*1.2,x,m*(1.7+i()*.8),26+i()*42,.42*a.age+.12);for(let y=0;y<4;y++)z(v,u-2.2+i()*4.4,x+1,.35+i()*.9,8+i()*26,.5*a.age*i())}const w={key:c,w:r,h:o,S:s,L:t,bolts:q,mask:this.picture(S),wear:this.picture(U),relief:this.room(r,o)},E=this.room(r,o),R=this.room(r,o),M=.46*s,k=2.3*s,B=Math.max(1,M/4);return this.run("BLUR",E,r,o,{t:w.mask,d:[1/r,0],s:M,st:B,pass:0}),this.run("BLUR",R,r,o,{t:E,d:[0,1/o],s:M,st:B,pass:1}),this.run("BLUR",E,r,o,{t:R,d:[1/r,0],s:k,st:k*.215,pass:2}),this.run("BLUR",R,r,o,{t:E,d:[0,1/o],s:k,st:k*.215,pass:3}),this.run("RELIEF",w.relief,r,o,{tBlur:R,...this.shape(w,a)}),f.deleteTexture(E),f.deleteTexture(R),this.beds.unshift(w),w}shape(e,a){var s,n;const t=[0,0,0,0];return{uRes:[e.w,e.h],uS:e.S,uW:e.L.W,uM:F(a.frame),uAge:a.age,uBend:a.bend,uSeed:a.seed,uFrame:a.frame==="alloy"?2:a.frame?1:0,uB0:(s=e.bolts[0])!=null?s:t,uB1:(n=e.bolts[1])!=null?n:t}}light(e,a,t,s){var n,r,o,c,p;this.run("FACE",s,e.w,e.h,{tMask:e.mask,tRelief:e.relief,tWear:e.wear,tMark:this.mark,...this.shape(e,a),uStrip:H[e.L.kind],uSeal:(n=e.L.seal)!=null?n:[0,0,0,0],uGreen:X,uGold:N,uEye:(r=t.eye)!=null?r:330,uTilt:(o=t.tilt)!=null?o:[0,0],uDust:a.dust,uFade:a.fade,uChip:a.chip,uFlash:(c=t.flash)!=null?c:0,uNight:(p=t.night)!=null?p:0,uDay:t.day?1:0,uUp:s?0:1,uLinear:s?1:0})}drop(e){for(const a of[e.mask,e.relief,e.wear,e.face])a&&this.gl.deleteTexture(a)}size(e,a){(this.cv.width!==e||this.cv.height!==a)&&(this.cv.width=e,this.cv.height=a)}kept(e,a){const t=this.gl,s=t.createTexture(),n=e?t.REPEAT:t.CLAMP_TO_EDGE;t.bindTexture(t.TEXTURE_2D,s);for(const[r,o]of[[t.TEXTURE_WRAP_S,n],[t.TEXTURE_WRAP_T,n],[t.TEXTURE_MIN_FILTER,a],[t.TEXTURE_MAG_FILTER,t.LINEAR]])t.texParameteri(t.TEXTURE_2D,r,o);return s}picture(e,a=!1){const t=this.gl,s=this.kept(a,t.LINEAR);return t.texImage2D(t.TEXTURE_2D,0,t.RGBA,t.RGBA,t.UNSIGNED_BYTE,e),s}room(e,a,t=!1){const s=this.gl,n=this.kept(!1,t?s.LINEAR_MIPMAP_LINEAR:s.LINEAR);return s.texStorage2D(s.TEXTURE_2D,t?Math.floor(Math.log2(Math.max(e,a)))+1:1,s.RGBA16F,e,a),n}run(e,a,t,s,n){const r=this.gl,{p:o,at:c}=this.tools.get(e);r.bindFramebuffer(r.FRAMEBUFFER,a?this.fb:null),a&&r.framebufferTexture2D(r.FRAMEBUFFER,r.COLOR_ATTACHMENT0,r.TEXTURE_2D,a,0),r.viewport(0,0,t,s),r.useProgram(o);let p=0;for(const[d,f]of Object.entries(n)){c.has(d)||c.set(d,r.getUniformLocation(o,d));const i=c.get(d);i!==null&&(typeof f=="number"?r.uniform1f(i,f):Array.isArray(f)?f.length===9?r.uniformMatrix3fv(i,!0,f):f.length===4?r.uniform4fv(i,f):f.length===3?r.uniform3fv(i,f):r.uniform2fv(i,f):(r.activeTexture(r.TEXTURE0+p),r.bindTexture(r.TEXTURE_2D,f),r.uniform1i(i,p++)))}r.drawArrays(r.TRIANGLES,0,3),r.activeTexture(r.TEXTURE0)}}function ee(l,e){l.lineJoin="round";for(const a of e.lines)l.fillRect(a.x,a.y,a.w,a.h);for(const[a,t,s]of e.knots)l.beginPath(),l.arc(a,t,s,0,7),l.fill();for(const[a,t,s,n,r,o,c]of e.ink){const p=new Path2D(a);l.save(),l.translate(t,s),l.scale(n,r),c||l.fill(p),o&&(l.lineWidth=o,l.stroke(p)),l.restore()}}function z(l,e,a,t,s,n){const r=t>2?9:1;for(let o=0;o<r;o++){const c=r>1?Math.sin((o+.5)/r*Math.PI):1,p=s*(.55+.45*c),d=l.createLinearGradient(0,a,0,a+p);d.addColorStop(0,`rgba(0,0,255,${n*c})`),d.addColorStop(.45,`rgba(0,0,255,${n*c*.55})`),d.addColorStop(1,"rgba(0,0,255,0)"),l.fillStyle=d,l.fillRect(e-t/2+o*t/r,a,t/r+.02,p)}}function te(l,e){const a=(r,o,c)=>[r+(e()-.5)*1.4,o+(e()-.5)*.8,c,e()*3.1],t=e();if(l.W>250)return[a(10.5,50,2.1),a(l.W-10.5,50,2.1)];if(t>.84)return[a(31.3,56.2,1.25),a(172.8,56.8,1.25)];if(t>.56)return[a(11,7.9,1.2),a(172,8,1.2)];const s=10+e()*5.5,n=2.3+e()*.5;return[a(33.6,s,n),a(166,s,n)]}export{C as Press};
