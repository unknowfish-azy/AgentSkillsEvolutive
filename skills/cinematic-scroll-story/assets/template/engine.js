/* Cinematic Scroll Story engine. No dependencies, no build step.
   You normally edit only the theme file; see ../../references/design-spec.md.
   Debug: ?p=1.8 freezes the scroll position (chapter 1, 80% of the way to chapter 2). */
(function () {
  'use strict';
  var T = window.THEME;
  if (!T || !T.chapters || !T.chapters.length) { document.body.textContent = 'Missing window.THEME.chapters'; return; }

  var $ = function (id) { return document.getElementById(id); };
  var N = T.chapters.length;
  var HOLD = 0.68;   // share of each chapter spent holding before the transition starts
  var query = new URLSearchParams(location.search);
  var frozen = query.has('p') ? parseFloat(query.get('p')) : null;
  var reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- DOM ---------- */
  var root = document.documentElement;
  if (T.lang) root.lang = T.lang;
  document.title = T.title || T.brand || document.title;
  if (T.accent) root.style.setProperty('--accent', T.accent);
  $('brand').textContent = T.brand || '';
  if (T.cta) { $('cta').textContent = T.cta.label; $('cta').href = T.cta.href || '#'; } else $('cta').remove();

  var sections = T.chapters.map(function (c, i) {
    var s = document.createElement('section');
    s.className = 'chapter';
    s.dataset.layout = c.layout || ['hero', 'left', 'center', 'right', 'left', 'stack'][i % 6];
    var h = document.createElement(i ? 'h2' : 'h1');
    h.className = 'title';
    c.title.forEach(function (text) {
      var line = document.createElement('span');
      line.className = 'line';
      line.textContent = text;
      h.appendChild(line);
      h.appendChild(document.createTextNode(' '));
    });
    h.insertAdjacentHTML('beforeend',
      '<svg class="bracket" aria-hidden="true" viewBox="0 0 100 100" preserveAspectRatio="none">' +
      '<path vector-effect="non-scaling-stroke" d="M2 20 L2 72 L10 99 L98 99"/></svg>');
    var p = document.createElement('p');
    p.className = 'lead';
    p.textContent = c.body || '';
    s.appendChild(h);
    s.appendChild(p);
    $('story').appendChild(s);
    return { el: s, lines: h.querySelectorAll('.line'), shown: false, p: 0 };
  });

  /* ---------- Scene look ---------- */
  var KINDS = { landscape: 0, columns: 1, night: 2, grid: 3, void: 4 };
  function rgb(hex) {
    var n = parseInt(hex.slice(1), 16);
    return [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255];
  }
  var scenes = T.chapters.map(function (c) {
    var s = c.scene || {};
    var col = (s.colors || ['#6d726f', '#c9beaa', '#1c2a17']).map(rgb);
    // 2.5D: layers = [background, midground, foreground]; `media` is shorthand for a single layer
    var planes = (c.layers || (c.media ? [c.media] : [])).slice(0, 3).map(function (src) {
      return { src: src, el: null, tex: null, size: [16, 9], dirty: true };
    });
    return { kind: KINDS[s.kind] || 0, col: col, planes: planes, scrub: !!c.scrub, front: null };
  });

  function goStatic() {
    root.classList.add('static');
    sections.forEach(function (s, i) {
      var c = T.chapters[i].scene && T.chapters[i].scene.colors || ['#222', '#444', '#111'];
      var still = T.chapters[i].poster || (T.chapters[i].layers || [T.chapters[i].media])[0];
      var image = still && !/\.(mp4|webm)$/i.test(still) ? 'url("' + still + '") center/cover' : 'linear-gradient(' + c.join(',') + ')';
      s.el.style.background = 'linear-gradient(rgba(0,0,0,.45),rgba(0,0,0,.45)),' + image;
    });
  }

  var canvas = $('gl');
  var gl = !reduced && canvas.getContext('webgl', { antialias: false, preserveDrawingBuffer: frozen !== null });
  if (!gl) { goStatic(); return; }

  /* ---------- Shaders ---------- */
  var VS = 'attribute vec2 a;void main(){gl_Position=vec4(a,0.,1.);}';
  var FS = [
    '#ifdef GL_FRAGMENT_PRECISION_HIGH',
    'precision highp float;',
    '#else',
    'precision mediump float;',
    '#endif',
    'uniform vec2 uRes,uMouse,uSizeA,uSizeB;',
    'uniform float uPush,uTime,uMix,uType,uLocal,uKindA,uKindB,uHasA,uHasB;',
    'uniform vec3 uA0,uA1,uA2,uB0,uB1,uB2,uAccent;',
    'uniform sampler2D uA0t,uA1t,uA2t,uB0t,uB1t,uB2t;',
    'float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}',
    'vec2 hash2(vec2 p){return vec2(hash(p),hash(p+19.19));}',
    'float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);',
    ' return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}',
    'float fbm(vec2 p){float v=0.,a=.5;for(int i=0;i<5;i++){v+=a*noise(p);p=p*2.03+7.1;a*=.5;}return v;}',

    // procedural scenes: p is aspect-corrected, origin at screen centre
    'vec3 scene(float kind,vec2 p,vec3 sky,vec3 hor,vec3 gnd,float t){',
    ' vec3 c=mix(hor,sky,smoothstep(0.,.55,p.y));',
    ' c+=(fbm(p*vec2(1.6,3.4)+vec2(t*.015,0.))-.5)*.22*smoothstep(-.05,.3,p.y);',
    ' if(kind<.5){',               // landscape: layered ridges, fog, winding path
    '  for(int i=0;i<4;i++){float fi=float(i);',
    '   float y=.04-fi*.10+(fbm(vec2(p.x*(1.7+fi*.5)+fi*13.+uMouse.x*.02*(fi+1.),fi))-.5)*(.34-fi*.03);',
    '   float tex=.75+.5*fbm(p*(22.-fi*3.)+fi*5.);',
    '   vec3 layer=mix(hor,gnd*tex,.35+fi*.21);',
    '   c=mix(c,layer,smoothstep(.004,-.004,p.y-y));',
    '   c=mix(c,hor,fbm(vec2(p.x*2.-t*.03*(fi+1.),p.y*9.+fi))*smoothstep(.1,0.,abs(p.y-y+.07))*.55);}',
    '  float d=-p.y-.04;',
    '  float path=abs(p.x-sin(d*13.)*.12*(d+.2)-d*d*.5+.04);',
    '  c=mix(c,hor*1.05,smoothstep(d*.07,0.,path)*step(0.,d)*.75);',
    ' } else if(kind<1.5){',       // columns: foggy silhouettes (trees, towers, kelp)
    '  for(int i=0;i<4;i++){float fi=float(i);float sc=9.-fi*1.8;',
    '   float x=(p.x+uMouse.x*.015*fi)*sc+fi*3.7+sin(p.y*3.+fi+t*.2)*.15;',
    '   float id=floor(x);float w=.05+.13*hash(vec2(id,fi));',
    '   float trunk=smoothstep(w+.03,w-.03,abs(fract(x)-.5+(fbm(vec2(p.y*7.,id))-.5)*.35));',
    '   float crown=smoothstep(.5,.62,fbm(p*vec2(sc*1.3,sc*1.1)+fi*9.))*smoothstep(-.1,.4,p.y);',
    '   float bush=smoothstep(.0,-.12,p.y+.36-fi*.04-fbm(p*sc+fi)*.3);',
    '   float m=max(max(trunk*step(.45,hash(vec2(id+5.,fi))),crown),bush);',
    '   c=mix(c,mix(hor*.75,gnd,fi/3.),m);}',
    ' } else if(kind<2.5){',       // night: rotating star trails over a dark ridge
    '  vec2 q=p-vec2(.24,.22);float r=length(q);float a=atan(q.y,q.x)+t*.03;',
    '  float ring=floor(r*90.);float seg=a/6.28318*(14.+mod(ring,9.));',
    '  float len=.06+.55*smoothstep(0.,1.,uLocal+.35);',
    '  float on=step(.62,hash(vec2(ring,floor(seg))))*step(fract(seg),len);',
    '  c+=vec3(.75,.8,.95)*on*smoothstep(.45,.1,abs(fract(r*90.)-.5))*.7*hash(vec2(ring,3.));',
    '  float y=-.14+(fbm(vec2(p.x*2.2+4.,1.))-.5)*.34;',
    '  c=mix(c,gnd*(.7+.5*fbm(p*14.)),smoothstep(.004,-.004,p.y-y));',
    ' } else if(kind<3.5){',       // grid: wave mesh in perspective
    '  float h=.03;float d=h-p.y;',
    '  if(d>0.){float z=.3/(d+.02);vec2 g=vec2(p.x*z*9.,z*9.+t*.6+uLocal*4.);',
    '   g+=vec2(sin(g.y*.45+t*.7),sin(g.x*.5+t*.5))*.45;',
    '   vec2 l=abs(fract(g)-.5);float line=smoothstep(.5-.035*z,.5,max(l.x,l.y));',
    '   c=mix(gnd,hor,smoothstep(.2,0.,d));c+=sky*line*1.6*smoothstep(0.,.2,d);}',
    '  float y=.02+smoothstep(.15,.75,p.x)*(.2+.05*fbm(vec2(p.x*9.,0.)));',
    '  c=mix(c,gnd,smoothstep(.004,-.004,p.y-y)*step(0.,p.y-h)*.8);',
    ' } else {',                   // void: near-black room for dense text
    '  c=mix(sky,hor,exp(-dot(p,p)*3.));c=mix(c,gnd,smoothstep(.55,.75,fbm(p*vec2(5.,1.2)+3.))*.5);',
    ' }',
    ' return c;}',

    // pointed leaf blades, one per cell, growing with `grow` (0..1)
    'float leaves(vec2 g,float grow){vec2 i=floor(g),f=fract(g);float m=0.;',
    ' for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 o=vec2(float(x),float(y));vec2 h=hash2(i+o);',
    '  vec2 d=f-o-.2-.6*h;float a=hash(i+o+3.7)*6.283;d=mat2(cos(a),-sin(a),sin(a),cos(a))*d;',
    '  float len=(.5+.75*h.x)*grow;float u=d.x/max(len,.001);',
    '  float w=len*.24*max(0.,1.-u*u);',
    '  m=max(m,smoothstep(.015,-.015,abs(d.y+u*u*len*.18)-w)*step(abs(u),1.));}',
    ' return m;}',

    // one chapter background: up to three image/video planes moving at different depths, or procedural.
    // keep planeScale() in sync with the JS function of the same name.
    'float planeScale(float d,float local){return max(1.02,1.06+d*.02+local*.18*uPush*d);}',
    'vec2 planeUv(vec2 uv,vec2 size,float d,float local){float r=(uRes.x/uRes.y)/(size.x/size.y);',
    ' return (uv-.5)*vec2(min(r,1.),min(1./r,1.))/planeScale(d,local)+.5+uMouse*.02*d;}',
    'vec3 over(vec3 c,vec4 t){return c*(1.-t.a)+t.rgb;}',  // premultiplied alpha
    'vec3 layerA(vec2 uv,float z){float l=uLocal;',
    ' if(uHasA>.5){vec3 c=texture2D(uA0t,planeUv(uv,uSizeA,.25,l)).rgb;',
    '  c=over(c,texture2D(uA1t,planeUv(uv,uSizeA,.6,l)));return over(c,texture2D(uA2t,planeUv(uv,uSizeA,1.,l)));}',
    ' return scene(uKindA,(uv-.5)*vec2(uRes.x/uRes.y,1.)*z+uMouse*.008,uA0,uA1,uA2,uTime);}',
    'vec3 layerB(vec2 uv,float z){float l=(uMix-1.)*.35;',
    ' if(uHasB>.5){vec3 c=texture2D(uB0t,planeUv(uv,uSizeB,.25,l)).rgb;',
    '  c=over(c,texture2D(uB1t,planeUv(uv,uSizeB,.6,l)));return over(c,texture2D(uB2t,planeUv(uv,uSizeB,1.,l)));}',
    ' return scene(uKindB,(uv-.5)*vec2(uRes.x/uRes.y,1.)*z+uMouse*.008,uB0,uB1,uB2,uTime);}',

    // Each transition only decides where to sample and how to blend. layerA / layerB are called
    // exactly once, because every extra call site is inlined and makes shader compile much slower.
    'void main(){',
    ' vec2 uv=gl_FragCoord.xy/uRes;float asp=uRes.x/uRes.y;vec2 m=uv-.5;vec2 q=vec2(uv.x*asp,uv.y);',
    ' float zA=1.-.14*uLocal;float zB=1.+.14*(1.-uMix);',
    ' float k=sin(uMix*3.14159);float e=uMix*uMix*(3.-2.*uMix);',
    ' vec2 ua=uv,ub=uv;float w=step(.5,uMix);',
    ' vec2 g=uv*vec2(asp,1.)*11.;float edge=1.,band=0.,d=0.;vec2 id=floor(g);',
    ' if(uMix<=0.){w=0.;}',
    ' else if(uType<.5){',         // cells: a diagonal Voronoi lattice sweeps upward
    '  float front=mix(-.55,1.65,uMix);',
    '  d=uv.y+(uv.x-.5)*.35+(noise(uv*5.)-.5)*.08-front;',
    '  vec2 i=floor(g),f=fract(g);float m1=8.,m2=8.;',
    '  for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 o=vec2(float(x),float(y));',
    '   vec2 r=o+.15+.7*hash2(i+o)-f;float dd=dot(r,r);',
    '   if(dd<m1){m2=m1;m1=dd;id=i+o;}else if(dd<m2)m2=dd;}',
    '  edge=sqrt(m2)-sqrt(m1);band=smoothstep(.22,.08,abs(d));',
    '  ua=ub=uv+(hash2(id)-.5)*.06*band;w=step(d,0.);',
    ' } else if(uType<1.5){w=smoothstep(.4,.6,uMix);',       // occlude
    ' } else if(uType<2.5){',                                // fade
    ' } else if(uType<3.5){',      // sand: fly forward into a storm
    '  vec2 sh=vec2(noise(uv*4.+uMix*9.)-.5,noise(uv*5.-uMix*7.)-.5)*.06*k;',
    '  ua=m/(1.+uMix*uMix*2.4)+.5+sh;ub=m/(1.+(1.-uMix)*(1.-uMix)*1.4)+.5+sh;',
    ' } else if(uType<4.5){',      // rise: the camera cranes upward
    '  float y=uv.y+e;float j=(noise(vec2(uv.x*asp*160.,uMix*9.))-.5)*.012*k;',
    '  ua=vec2(uv.x,y+j);ub=vec2(uv.x,y-1.+j);w=step(1.,y);',
    ' } else {',                   // dive: punch through the middle of the frame
    '  float j=1.+(noise(vec2(atan(m.y,m.x)*38.,uMix*5.))-.5)*.04*k;',
    '  ua=m*j/(1.+e*3.2)+.5;ub=m*j/(1.+(1.-e)*.9)+.5;',
    '  w=smoothstep(-.12,.12,e*1.35-.12-length(m*vec2(asp,1.)));',
    ' }',
    ' vec3 c=vec3(0.);',
    ' vec3 ca=layerA(ua,zA);vec3 cb=uMix>0.?layerB(ub,zB):ca;',
    ' c=mix(ca,cb,w);',
    ' if(uMix<=0.){}',
    ' else if(uType<.5){',
    '  float lit=band*(1.-smoothstep(.07,.13,edge));',
    '  c=mix(c,c*.18,lit);',
    '  c+=uAccent*band*smoothstep(.06,.0,abs(edge-.13))*(.35+.65*hash(id));',
    '  c+=uAccent*band*step(.8,hash(id+7.))*step(.3,edge)*.35;',
    ' } else if(uType<1.5){',      // leaves pass close to the camera, the scene swaps behind them
    '  vec2 p=(uv-.5)*vec2(asp,1.)/(1.+uMix*.5);',   // drift toward the lens
    '  float grow=k*mix(.5,1.15,smoothstep(.05,.75,length(m)));',  // thickest at the frame edges
    '  float lv=max(leaves(p*10.+vec2(uMix*5.,0.),grow),leaves(p*6.5+vec2(uMix*8.,7.3),grow*1.05));',
    '  c*=1.-k*.35;',
    '  c=mix(c,vec3(.012,.018,.012)+uAccent*.012,lv);',
    ' } else if(uType<2.5){',      // dip through darkness
    '  c*=uMix<.5?1.-smoothstep(0.,.5,uMix):smoothstep(.5,1.,uMix);',
    ' } else if(uType<3.5){',      // dust, flying grains and a dune crest rushing past the lens
    '  float gust=fbm(vec2(q.x*1.1-uMix*13.+q.y*1.2,q.y*7.5-q.x*1.6));',
    '  float fine=noise(vec2(q.x*4.-uMix*52.+q.y*6.,q.y*70.-q.x*14.));',
    '  float dust=clamp(k*k*(.35+1.7*gust)+k*(fine-.5)*.8,0.,1.);',
    '  vec3 tone=mix(vec3(.19,.11,.05),vec3(.86,.62,.33),clamp(gust*1.5-.25+(fine-.5)*.7,0.,1.));',
    '  c=mix(c,tone,dust);',
    '  float streak=step(.985,noise(vec2(q.x*14.-uMix*190.+q.y*30.,q.y*240.))*.5+noise(vec2(q.x*3.-uMix*40.,q.y*90.))*.52);',
    '  c+=vec3(1.,.82,.52)*streak*k;',
    '  float ridge=mix(-.45,1.5,uMix)+(noise(vec2(q.x*2.+uMix*2.,3.))-.5)*.3-.55;',
    '  float crest=smoothstep(.02,-.02,uv.y-ridge)*smoothstep(ridge-.55,ridge-.2,uv.y);',
    '  c=mix(c,vec3(.09,.05,.02)+tone*.12,crest*k);',
    ' } else if(uType<4.5){',      // a band of high cloud hides the seam
    '  float seam=smoothstep(.26,0.,abs(uv.y+e-1.+(noise(vec2(q.x*3.,e*4.))-.5)*.22));',
    '  c=mix(c,vec3(.05,.045,.08)+uAccent*.14*noise(q*vec2(4.,9.)),seam*k);',
    '  c+=uAccent*step(.975,noise(vec2(q.x*90.,q.y*3.+uMix*22.)))*k*.8;',
    ' } else {',                   // rim of light and speed lines around the opening
    '  float r=length(m*vec2(asp,1.));',
    '  c+=uAccent*smoothstep(.09,0.,abs(e*1.35-.12-r))*k*.45;',
    '  c+=uAccent*step(.8,noise(vec2(atan(m.y,m.x)*55.,r*3.-uMix*18.)))*smoothstep(.2,.9,r)*k*.3;',
    '  c*=1.-.35*k*smoothstep(.35,1.,r);',
    ' }',
    ' c+=(hash(gl_FragCoord.xy+fract(uTime))-.5)*.045;',  // film grain
    ' gl_FragColor=vec4(c,1.);}'
  ].join('\n');

  function compile(type, src) {
    var s = gl.createShader(type);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(s));
    return s;
  }
  var prog = gl.createProgram();
  gl.attachShader(prog, compile(gl.VERTEX_SHADER, VS));
  gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, FS));
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) { console.error(gl.getProgramInfoLog(prog)); goStatic(); return; }
  gl.useProgram(prog);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  var U = {};
  ['uPush', 'uRes', 'uMouse', 'uTime', 'uMix', 'uType', 'uLocal', 'uAccent', 'uKindA', 'uKindB', 'uHasA', 'uHasB',
    'uSizeA', 'uSizeB', 'uA0', 'uA1', 'uA2', 'uB0', 'uB1', 'uB2'].forEach(function (n) { U[n] = gl.getUniformLocation(prog, n); });
  ['uA0t', 'uA1t', 'uA2t', 'uB0t', 'uB1t', 'uB2t'].forEach(function (n, unit) { gl.uniform1i(gl.getUniformLocation(prog, n), unit); });
  gl.uniform3fv(U.uAccent, rgb(T.accent || '#b3fd5e'));
  gl.uniform1f(U.uPush, T.motion || 1);   // how far image layers push in while a chapter holds

  /* ---------- Layers: images or video (needs an http server; file:// blocks textures) ---------- */
  function makeTexture() {
    var t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    return t;
  }
  var blank = makeTexture();  // stands in for a missing or still-loading plane
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));

  scenes.forEach(function (s, i) {
    s.planes.forEach(function (plane) {
      var video = /\.(mp4|webm)$/i.test(plane.src);
      var el = document.createElement(video ? 'video' : 'img');
      if (video) { el.muted = true; el.loop = true; el.playsInline = true; el.preload = 'auto'; }
      el.addEventListener(video ? 'loadeddata' : 'load', function () {
        plane.size = [el.videoWidth || el.naturalWidth, el.videoHeight || el.naturalHeight];
        plane.el = el; plane.dirty = true;
        if (video && !s.scrub) el.play().catch(function () {});
      });
      // a scrubbed video only needs a new texture upload when it lands on a new frame
      if (video && s.scrub) el.addEventListener('seeked', function () { plane.dirty = true; });
      if (video && s.scrub) {
        // load as a blob so seeking works on servers without HTTP range support
        fetch(plane.src).then(function (r) { return r.blob(); })
          .then(function (b) { el.src = URL.createObjectURL(b); })
          .catch(function () { el.src = plane.src; });
      } else el.src = plane.src;
    });
    // `front: true` repeats the nearest plane above the title, so the title sits inside the scene
    if (T.chapters[i].front && s.planes.length > 1) {
      var img = document.createElement('img');
      img.className = 'front';
      img.alt = '';
      img.src = s.planes[s.planes.length - 1].src;
      $('story').appendChild(img);
      s.front = img;
    }
  });

  function bind(unit, s, k, local) {
    gl.activeTexture(gl.TEXTURE0 + unit);
    var plane = s.planes[k];
    if (!plane || !plane.el) { gl.bindTexture(gl.TEXTURE_2D, blank); return false; }
    if (!plane.tex) { plane.tex = makeTexture(); plane.dirty = true; }
    gl.bindTexture(gl.TEXTURE_2D, plane.tex);
    var el = plane.el, video = el.tagName === 'VIDEO';
    if (video && s.scrub && el.duration && !el.seeking) {
      var t = Math.max(0, Math.min(1, local)) * (el.duration - 0.05);
      if (Math.abs(el.currentTime - t) > 0.02) el.currentTime = t;
    }
    if ((video && !s.scrub) || plane.dirty) {
      try {
        gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
        gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, el);
        plane.dirty = false;
      } catch (e) {
        console.warn('Cannot use layer. Serve over http:// (python -m http.server).', e.message);
        plane.el = null; gl.bindTexture(gl.TEXTURE_2D, blank); return false;
      }
    }
    return true;
  }

  // keep in sync with planeScale() in the shader
  function planeScale(d, local) { return Math.max(1.02, 1.06 + d * 0.02 + local * 0.18 * (T.motion || 1) * d); }
  function placeFront(s, visible, local) {
    if (!s.front) return;
    s.front.style.visibility = visible ? 'visible' : 'hidden';
    if (!visible) return;
    var plane = s.planes[s.planes.length - 1], d = s.planes.length > 2 ? 1 : 0.6;
    var r = (canvas.width / canvas.height) / (plane.size[0] / plane.size[1]);
    var k = planeScale(d, local);
    var x = -eased[0] * 0.02 * d * k / Math.min(r, 1) * innerWidth;
    var y = eased[1] * 0.02 * d * k / Math.min(1 / r, 1) * innerHeight;
    s.front.style.transform = 'translate(' + x + 'px,' + y + 'px) scale(' + k + ')';
  }

  /* ---------- Title decode masks: shards that resolve left to right ---------- */
  var STEPS = 18;
  var masks = (function () {
    var W = 200, H = 14, seed = [], out = [], c = document.createElement('canvas');
    c.width = W; c.height = H;
    var ctx = c.getContext('2d');
    for (var i = 0; i < W * H; i++) seed.push(Math.random());
    for (var s = 0; s <= STEPS; s++) {
      var front = s / STEPS * 1.5;
      ctx.clearRect(0, 0, W, H);
      for (var y = 0; y < H; y++) for (var x = 0; x < W; x++) {
        if (x / W + seed[y * W + x] * 0.5 < front) ctx.fillRect(x, y, 1, 1);
      }
      out.push('url(' + c.toDataURL() + ')');
    }
    return out;
  })();
  function setLine(line, p) {
    var step = Math.round(Math.max(0, Math.min(1, p)) * STEPS);
    var m = step >= STEPS ? 'none' : masks[step];
    line.style.webkitMaskImage = line.style.maskImage = m;
    line.style.visibility = step === 0 ? 'hidden' : 'visible';
  }
  function animateTitles(dt) {
    sections.forEach(function (s) {
      var total = 1 + 0.35 * (s.lines.length - 1);
      s.p = frozen !== null ? (s.shown ? total : 0) : Math.max(0, Math.min(total, s.p + (s.shown ? dt : -dt) / 0.55));
      for (var i = 0; i < s.lines.length; i++) setLine(s.lines[i], s.p - i * 0.35);
    });
  }

  /* ---------- Virtual scroll ---------- */
  var loop = T.loop !== false;
  var target = frozen || 0, pos = target, last = 0, touchY = null;
  function clamp(v) { return loop ? v : Math.max(0, Math.min(N - 1, v)); }
  function push(d) { if (frozen === null) target = clamp(target + d); }
  addEventListener('wheel', function (e) {
    push(Math.max(-120, Math.min(120, e.deltaY * (e.deltaMode ? 40 : 1))) / 900);
  }, { passive: true });
  addEventListener('touchstart', function (e) { touchY = e.touches[0].clientY; }, { passive: true });
  addEventListener('touchmove', function (e) {
    var y = e.touches[0].clientY;
    if (touchY !== null) push((touchY - y) / (innerHeight * 0.7));
    touchY = y;
  }, { passive: true });
  addEventListener('keydown', function (e) {
    if (e.target.closest && e.target.closest('a,button,input,textarea')) return;
    var down = e.key === 'ArrowDown' || e.key === 'PageDown' || (e.key === ' ' && !e.shiftKey);
    var up = e.key === 'ArrowUp' || e.key === 'PageUp' || (e.key === ' ' && e.shiftKey);
    if (down || up) { e.preventDefault(); target = clamp(down ? Math.floor(target + 0.01) + 1 : Math.ceil(target - 0.01) - 1); }
  });

  var mouse = [0, 0], eased = [0, 0], chip = $('chip');
  chip.textContent = T.hint || '';
  addEventListener('pointermove', function (e) {
    mouse = [e.clientX / innerWidth - 0.5, 0.5 - e.clientY / innerHeight];
    chip.style.transform = 'translate(' + Math.min(e.clientX + 14, innerWidth - chip.offsetWidth - 4) + 'px,' + (e.clientY + 14) + 'px)';
    // never cover the words: hide the label while the pointer is on a title or body
    var onText = [].some.call(document.querySelectorAll('.chapter.on .line, .chapter.on .lead'), function (el) {
      var r = el.getBoundingClientRect();
      return e.clientX > r.left - chip.offsetWidth - 14 && e.clientX < r.right && e.clientY > r.top - 30 && e.clientY < r.bottom;
    });
    chip.classList.toggle('on', !!T.hint && !onText);
  });

  /* ---------- HUD readout: a clock, depth, altitude, year... driven by scroll ---------- */
  var hud = T.hud || { format: 'number', suffix: '%' };
  var marks = T.chapters.map(function (c, i) {
    if (hud.format === 'time') {
      var m = String(c.hud || '00:00').split(':');
      return +m[0] * 60 + +m[1];
    }
    return typeof c.hud === 'number' ? c.hud : i / N * 100;
  });
  function readout(i, f) {
    var a = marks[i], b = marks[(i + 1) % N];
    if (!loop && i === N - 1) b = a;
    if (hud.format === 'time') {
      if (b < a) b += 1440;
      var v = Math.round(a + (b - a) * f) % 1440;
      return ('0' + Math.floor(v / 60)).slice(-2) + ':' + ('0' + v % 60).slice(-2);
    }
    return (hud.prefix || '') + Math.round(a + (b - a) * f).toLocaleString('en-US') + (hud.suffix || '');
  }

  /* ---------- Frame ---------- */
  var TYPES = { cells: 0, occlude: 1, fade: 2, sand: 3, rise: 4, dive: 5 };
  function resize() {
    var dpr = Math.min(devicePixelRatio || 1, 1.5);
    canvas.width = Math.round(innerWidth * dpr);
    canvas.height = Math.round(innerHeight * dpr);
    gl.viewport(0, 0, canvas.width, canvas.height);
  }
  addEventListener('resize', resize);
  resize();

  function frame(now) {
    var dt = Math.min(0.05, (now - last) / 1000 || 0.016);
    last = now;
    pos += (target - pos) * (1 - Math.exp(-dt * 5));
    if (frozen !== null) pos = frozen;
    eased[0] += (mouse[0] - eased[0]) * 0.06;
    eased[1] += (mouse[1] - eased[1]) * 0.06;

    var wrapped = loop ? ((pos % N) + N) % N : Math.max(0, Math.min(N - 1, pos));
    var i = Math.floor(wrapped), f = wrapped - i, j = loop ? (i + 1) % N : Math.min(N - 1, i + 1);
    var mix = Math.max(0, (f - HOLD) / (1 - HOLD));
    mix = mix * mix * (3 - 2 * mix);

    // text leaves when the transition starts and the next one decodes near its end
    var active = f < HOLD + 0.02 ? i : (mix > 0.7 ? j : -1);
    sections.forEach(function (s, k) {
      s.shown = k === active;
      s.el.classList.toggle('on', s.shown);
    });
    animateTitles(dt);

    var A = scenes[i], B = scenes[j];
    gl.uniform2f(U.uRes, canvas.width, canvas.height);
    gl.uniform2f(U.uMouse, eased[0], eased[1]);
    gl.uniform1f(U.uTime, frozen !== null ? 12 : now / 1000);
    gl.uniform1f(U.uMix, mix);
    gl.uniform1f(U.uType, TYPES[T.chapters[i].transition] || 0);
    gl.uniform1f(U.uLocal, f);
    gl.uniform1f(U.uKindA, A.kind);
    gl.uniform1f(U.uKindB, B.kind);
    gl.uniform3fv(U.uA0, A.col[0]); gl.uniform3fv(U.uA1, A.col[1]); gl.uniform3fv(U.uA2, A.col[2]);
    gl.uniform3fv(U.uB0, B.col[0]); gl.uniform3fv(U.uB1, B.col[1]); gl.uniform3fv(U.uB2, B.col[2]);
    var hasA = bind(0, A, 0, f);
    bind(1, A, 1, f); bind(2, A, 2, f);
    var hasB = bind(3, B, 0, 0);
    bind(4, B, 1, 0); bind(5, B, 2, 0);
    scenes.forEach(function (s, k) { placeFront(s, k === i && mix === 0, f); });
    gl.uniform1f(U.uHasA, hasA ? 1 : 0);
    gl.uniform1f(U.uHasB, hasB ? 1 : 0);
    if (hasA) gl.uniform2fv(U.uSizeA, A.planes[0].size);
    if (hasB) gl.uniform2fv(U.uSizeB, B.planes[0].size);
    gl.drawArrays(gl.TRIANGLES, 0, 3);

    var text = readout(i, f);
    if ($('readout').textContent !== text) $('readout').textContent = text;
    root.style.setProperty('--ruler', (-pos * 160 % 8) + 'px');
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();
