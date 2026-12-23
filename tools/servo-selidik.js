// Dipasang di halaman oleh servo-selidik.py: menghitung apa yang dipanggil halamannya terus-menerus
(() => {
  if (window.__selidik) return 'sudah';
  const hitung = {}, jejak = {}, galat = [];
  const catat = (nama) => {
    hitung[nama] = (hitung[nama] || 0) + 1;
    // jejak pemanggilnya, sekali-sekali
    if (hitung[nama] % 50 === 1) {
      const j = (new Error().stack || '').split('\n').slice(2, 7).map(b => b.replace(/https:\/\/[^ ]*\/assets\//, '')).join(' < ');
      const m = jejak[nama] ||= {};
      if (Object.keys(m).length < 12 || m[j]) m[j] = (m[j] || 0) + 1;
    }
  };
  // yang dilempar oleh fungsi bawaan, walaupun halamannya menangkapnya sendiri
  const lempar = {};
  const dilempar = (nama, e, a) => {
    const s = `${nama}(${a.map(x => { try { return typeof x === 'object' ? JSON.stringify(x) : String(x); } catch { return '?'; } }).join(', ').slice(0, 160)}): ${e}`;
    lempar[s] = (lempar[s] || 0) + 1;
  };
  for (const k of [Element, HTMLElement, SVGElement, Node, Document, HTMLMediaElement, HTMLVideoElement, HTMLCanvasElement, EventTarget, CSSStyleDeclaration, IntersectionObserver, ResizeObserver, MutationObserver, Window]) {
    const o = k === Window ? window : k.prototype;
    for (const n of Object.getOwnPropertyNames(o)) {
      const d = Object.getOwnPropertyDescriptor(o, n);
      if (!d || !d.configurable || !d.writable || typeof d.value !== 'function' || n === 'constructor' || /^[A-Z]/.test(n)) continue;
      const asli = d.value;
      Object.defineProperty(o, n, { ...d, value: function (...a) { try { return asli.apply(this, a); } catch (e) { dilempar(k.name + '.' + n, e, a); throw e; } } });
    }
  }
  // React: apa yang dilempar oleh fungsi ref. Setiap Fiber lahir dengan "this.refCleanup = this.ref = null"
  const selubung = new WeakMap();
  Object.defineProperty(Object.prototype, 'refCleanup', { configurable: true, get() { return undefined; }, set(v) {
    Object.defineProperty(this, 'refCleanup', { value: v, writable: true, configurable: true, enumerable: true });
    let r = null;
    Object.defineProperty(this, 'ref', { configurable: true, enumerable: true, get() { return r; }, set(f) {
      if (typeof f !== 'function') { r = f; return; }
      if (!selubung.has(f)) selubung.set(f, (x) => {
        try { return f(x); } catch (e) {
          dilempar('ref ' + sebut(x), e + ' @ ' + String(e.stack).split('\n').slice(0, 5).join(' < '), []);
          throw e;
        }
      });
      r = selubung.get(f);
    } });
  } });
  const bungkus = (di, nama, label) => {
    const asli = di && di[nama];
    if (typeof asli !== 'function') return;
    di[nama] = function (...a) { catat(label || nama); return asli.apply(this, a); };
  };
  for (const n of ['requestAnimationFrame', 'setTimeout', 'setInterval', 'matchMedia', 'getComputedStyle', 'queueMicrotask', 'requestIdleCallback', 'fetch']) bungkus(window, n);
  bungkus(Element.prototype, 'getBoundingClientRect');
  bungkus(Element.prototype, 'animate');
  bungkus(HTMLMediaElement.prototype, 'play');
  bungkus(HTMLMediaElement.prototype, 'load', 'media.load');
  for (const [n, k] of [['scrollHeight', Element.prototype], ['clientWidth', Element.prototype], ['clientHeight', Element.prototype], ['offsetHeight', HTMLElement.prototype], ['offsetWidth', HTMLElement.prototype]]) {
    const d = Object.getOwnPropertyDescriptor(k, n);
    if (d && d.get) Object.defineProperty(k, n, { ...d, get() { catat(n); return d.get.call(this); } });
  }
  for (const n of ['ResizeObserver', 'IntersectionObserver', 'MutationObserver']) {
    const A = window[n];
    if (!A) { hitung['tidak ada ' + n] = 1; continue; }
    window[n] = class extends A { constructor(f, o) { catat('new ' + n); try { super((...a) => { catat(n + ' memanggil'); return f(...a); }, o); } catch (e) { dilempar('new ' + n, e, [o]); throw e; } } };
  }
  for (const n of ['resize', 'scroll', 'error', 'loadstart', 'progress', 'suspend', 'stalled', 'animationiteration', 'animationend', 'transitionend', 'visibilitychange', 'popstate'])
    window.addEventListener(n, e => { catat('kejadian ' + n + ' ' + (e.target && (e.target.localName || e.target.nodeName) || 'window')); }, true);
  // galat yang tidak ditangkap, dengan jejak lengkapnya: servo-selidik.py mencetak kode di sekitarnya
  window.__galat = [];
  // yang disisipkan ke halaman: React yang berputar-putar memasang elemen yang sama berulang kali
  const sebut = (n) => n && n.nodeType === 1 ? n.localName + (n.id ? '#' + n.id : '') + '.' + String(n.getAttribute('class') || '').split(' ').slice(0, 3).join('.') : n ? '"' + String(n.textContent).slice(0, 30) + '"' : 'null';
  const pasang = [], kali = {};
  for (const n of ['insertBefore', 'appendChild', 'removeChild']) {
    const asli = Node.prototype[n];
    Node.prototype[n] = function (...a) {
      if (this.isConnected) {
        const s = `${n === 'removeChild' ? 'cabut' : 'pasang'} ${sebut(a[0])} di ${sebut(this)}`;
        kali[s] = (kali[s] || 0) + 1; pasang.push(s); if (pasang.length > 40) pasang.shift();
      }
      return asli.apply(this, a);
    };
  }
  const sekitar = () => 'terakhir: ' + pasang.slice(-24).join('\n   ') + '\npaling sering: ' + Object.entries(kali).sort((x, y) => y[1] - x[1]).slice(0, 14).map(([s, j]) => `${j}x ${s}`).join('\n   ');
  window.addEventListener('error', e => { if (e.error && window.__galat.length < 5) window.__galat.push({ pesan: String(e.error).slice(0, 200), jejak: e.error.stack || '', sekitar: sekitar() }); }, true);
  window.addEventListener('unhandledrejection', e => { if (e.reason && window.__galat.length < 5) window.__galat.push({ pesan: 'janji: ' + String(e.reason).slice(0, 200), jejak: e.reason.stack || '' }); });
  const c = console.error;
  console.error = function (...a) {
    if (galat.length < 6) galat.push(a.map(x => x && x.stack ? String(x) .slice(0, 200) + ' @ ' + x.stack.split('\n').slice(0, 22).map(b => b.replace(/https:\/\/[^ ]*\/assets\//, '')).join(' < ') : String(x).slice(0, 900)).join(' | '));
    catat('console.error');
    return c.apply(this, a);
  };
  let dulu = {};
  window.__selidik = () => {
    const baru = Object.entries(hitung).map(([n, j]) => [n, j - (dulu[n] || 0)]).filter(([, j]) => j > 0).sort((a, b) => b[1] - a[1]).slice(0, 16);
    dulu = { ...hitung };
    const vid = [...document.querySelectorAll('video, audio')].map(v => `${v.localName} jaringan ${v.networkState} siap ${v.readyState} preload=${v.preload} autoplay=${v.autoplay} ${(v.currentSrc || v.src || '').slice(-50)}${v.error ? ' GALAT ' + v.error.code : ''}`);
    const gambar = [...document.images].filter(i => !i.complete).map(i => (i.currentSrc || i.src).slice(-60));
    const anim = document.getAnimations ? document.getAnimations().length : 'tidak ada getAnimations';
    const kanvas = [...document.querySelectorAll('canvas')].map(k => `${k.width}x${k.height}`);
    const bingkai = [...document.querySelectorAll('iframe')].map(f => (f.src || 'srcdoc').slice(0, 80));
    return [
      `dokumen ${document.readyState}, elemen ${document.querySelectorAll('*').length}, animasi ${anim}, kanvas ${kanvas}, iframe ${bingkai}`,
      'baru: ' + baru.map(([n, j]) => `${n} ${j}`).join(', '),
      'video: ' + vid.join('; '),
      'gambar belum selesai: ' + gambar.length + ' ' + gambar.slice(0, 6).join(' '),
      'dilempar: ' + Object.entries(lempar).sort((a, b) => b[1] - a[1]).slice(0, 12).map(([s, j]) => `${j}x ${s}`).join('\n   '),
      'galat: ' + galat.splice(0).join('\n   '),
      'jejak: ' + baru.slice(0, 5).map(([n]) => `\n   ${n}: ` + Object.entries(jejak[n] || {}).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([j, k]) => `${k}x ${j}`).join('\n      ')).join(''),
    ].join('\n');
  };
  return 'ya, dokumen ' + document.readyState + ', skrip ' + document.scripts.length;
})()
