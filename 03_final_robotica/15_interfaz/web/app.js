(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const NOMBRES = ['J1', 'J2', 'J3', 'J4', 'J5', 'J6'];
  const LIM = [[-165, 165], [-110, 110], [-110, 70], [-160, 160], [-120, 120], [-400, 400]];   // IRB 120
  let ultimo = null, sinRespuesta = 0;

  // ---- visor de planta (se usa el componente directamente para poder leer la punta)
  const mesa = crearVisorMesa($('mesa'), {etiquetas: true, interpolacionMs: 100, caducidadMs: 2500,
    alError: e => console.warn(e.message)});
  $('etiquetas').onchange = e => mesa.etiquetas(e.target.checked);
  window.mesaPlanta = mesa;          // para inspeccionar desde la consola del navegador

  // ---- tabla de ejes
  $('ejes').innerHTML = NOMBRES.map((n, i) =>
    `<tr><td>${n}</td><td id="q${i}">0.0°</td><td><div class="pista"><i id="b${i}"></i></div></td><td id="v${i}">0.0°/s</td></tr>`).join('');

  // ---- secuencia del enlace (lo que se ve cambiar de estado)
  const PASOS = [['idle', 'Espera caja'], ['leyendo', 'Lectura'], ['publicado', 'Resultado enviado'], ['limpiando', 'PLC recibió'], ['retirando', 'Brazo retira'], ['hecho', 'Listo']];
  $('pasos').innerHTML = PASOS.map(([k, t]) => `<li data-k="${k}">${t}</li>`).join('');
  const TXT = {idle: 'Esperando una caja en la estación de lectura', leyendo: 'Caja en lectura: la cámara está leyendo', publicado: 'Resultado enviado al PLC: espera su acuse',
    limpiando: 'El PLC recibió el resultado', retirando: 'Brazo retirando la caja negra', hecho: 'Retiro completo: el PLC puede continuar', falla_robot: 'FALLA DEL ROBOT: el PLC no recibe «Listo»'};
  function pintarPasos(d) {
    const k = d.robot_estado, i = PASOS.findIndex(p => p[0] === k);
    document.querySelectorAll('#pasos li').forEach((li, n) => {
      li.className = k === 'falla_robot' ? (n === 0 ? 'falla' : '') : n === i ? 'activo' : n < i ? 'hecho' : '';
    });
    $('estadoTxt').textContent = !d.plc_conectado ? 'PLC sin enlace' : d.plc.Emergencia ? 'EMERGENCIA del PLC' : (TXT[k] || k) + (d.plc.ModoCiclico ? ' · modo cíclico' : '');
  }

  // ---- bits
  const BITS = [['Del PLC', null], ['Caja en lectura', 'CajaEnLectura'], ['Modo cíclico', 'ModoCiclico'], ['Resultado recibido', 'ResultadoRecibido'],
    ['Emergencia', 'Emergencia', 1], ['Del PC', null], ['Listo', 'Listo'], ['Res. negro', 'ResNegro'], ['Res. blanco', 'ResBlanco'],
    ['Res. no seguro', 'ResNoSeguro'], ['Retiro completo', 'RetiroCompleto'], ['Fuera de zona', 'FueraDeZona']];
  $('bits').innerHTML = BITS.map(([t, k, al]) => k === null ? `<div class="bit titulo2">${t}</div>` :
    `<div class="bit${al ? ' alerta' : ''}" data-k="${k}"><i></i>${t}</div>`).join('');

  function chip(id, texto, nivel) {
    const e = $(id); e.lastChild.textContent = texto; e.className = 'chip ' + nivel;
  }
  const f1 = v => (v >= 0 ? '+' : '') + v.toFixed(1);
  const hora = t => new Date(t * 1000).toLocaleTimeString('es-BO', {hour12: false});

  function pintar(d) {
    ultimo = d;
    const p = d.plc, r = d.rb;
    // barra superior
    chip('chPlc', d.plc_conectado ? (p.Emergencia ? 'PLC · EMERGENCIA' : 'PLC conectado') : 'PLC sin enlace',
      !d.plc_conectado ? 'error' : p.Emergencia ? 'error' : 'ok');
    chip('chModo', p.ModoCiclico ? 'Modo cíclico' : 'Modo normal', p.ModoCiclico ? 'aviso' : 'ok');
    chip('chRobot', 'Robot · ' + d.robot_estado, d.robot_estado === 'falla_robot' ? 'error' : d.robot_estado === 'retirando' ? 'aviso' : 'ok');
    chip('chPinza', d.pinza ? 'Pinza cerrada' : 'Pinza abierta', d.pinza ? 'aviso' : 'ok');
    const c2 = d.cam2;
    chip('chCam', c2 ? 'Cámara 2 · ' + c2.estado : 'Cámara 2 apagada', !c2 ? 'aviso' : c2.estado === 'sin_imagen' ? 'error' : 'ok');
    $('cNegra').textContent = d.contador.negro; $('cBlanca').textContent = d.contador.blanco;
    $('cNosafe').textContent = d.contador.nosafe; $('cCiclos').textContent = d.contador.ciclos;
    // franja de aviso
    const fr = $('franja');
    let msg = '', cls = '';
    if (d.paro) { msg = d.paro.texto || 'PARO'; cls = 'error'; }
    else if (d.robot_estado === 'falla_robot') { msg = 'FALLA DEL ROBOT: el brazo se detuvo. Usa «Volver a cero» cuando la zona esté libre.'; cls = 'error'; }
    else if (!d.plc_conectado) { msg = 'Esperando que el PLC se conecte al servidor…'; }
    else if (p.Emergencia) { msg = 'El PLC reporta EMERGENCIA.'; cls = 'error'; }
    else if (d.accion && Date.now() / 1000 - d.accion.t < 8) { msg = d.accion.texto; cls = 'ok'; }
    fr.hidden = !msg; fr.textContent = msg; fr.className = 'franja ' + cls;
    // planta
    try { mesa.actualizar(d.visor); } catch (e) { console.warn(e.message); }
    $('faseTxt').textContent = d.fase || 'En espera de una caja';
    // lectura
    const L = d.lectura, mu = $('muestra');
    if (L) {
      const clave = L.color === 'negro' ? 'negra' : L.color === 'blanco' ? 'blanca' : '';
      mu.className = 'muestra ' + clave;
      $('lColor').textContent = L.color === 'negro' ? 'Caja NEGRA' : L.color === 'blanco' ? 'Caja BLANCA' : 'No reconocida';
      $('lDetalle').textContent = `${L.hora} · giro ${L.giro == null ? '—' : f1(L.giro) + '°'} · centro ${L.centro ? L.centro.join(', ') + ' px' : '—'} · ` +
        (L.modo_ciclico ? 'cíclico (el brazo no actúa)' : L.actua ? 'el brazo actúa' : 'no actúa el brazo');
    }
    hist.push({t: d.t, q: d.q.slice(), v: d.vel.slice()});
    while (hist.length > 1 && d.t - hist[0].t > 30) hist.shift();
    if (pestana === 'graf') dibujarGraf();
    // brazo
    d.q.forEach((v, i) => {
      $('q' + i).textContent = v.toFixed(1) + '°';
      $('v' + i).textContent = f1(d.vel[i]) + '°/s';
      const [a, b] = LIM[i], bar = $('b' + i), x = (Math.max(a, Math.min(b, v)) - a) / (b - a);
      const cero = (0 - a) / (b - a);
      bar.style.left = Math.min(x, cero) * 100 + '%'; bar.style.width = Math.max(0.8, Math.abs(x - cero) * 100) + '%';
    });
    try { const t = mesa.leer().tcpMm; $('punta').textContent = t.map(v => v.toFixed(0)).join(', ') + ' mm'; } catch (e) { /* aún no listo */ }
    $('movTxt').textContent = d.mov_est_s > 0 ? 'en movimiento' : 'quieto';
    $('tMov').textContent = d.mov_est_s > 0 ? d.mov_est_s.toFixed(1) + ' s' : '—';
    $('tCiclo').textContent = d.ciclo_s != null ? d.ciclo_s + ' s' : '—';
    const du = d.duraciones;
    $('tUlt').textContent = du.length ? `${du[du.length - 1]} s / ${(du.reduce((a, b) => a + b, 0) / du.length).toFixed(1)} s` : '—';
    // PLC
    document.querySelectorAll('#segForz button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.m === (d.forzado || 'camara'))));
    $('badgeForz').hidden = !d.forzado;
    const bm=$('badgeModo');
    bm.textContent = p.Emergencia ? 'EMERGENCIA' : p.ModoCiclico ? 'MODO CÍCLICO' : 'MODO NORMAL';
    bm.className = 'badge' + (p.Emergencia ? ' alerta' : p.ModoCiclico ? ' ciclico' : '');
    pintarPasos(d);
    document.querySelectorAll('.bit').forEach(e => e.classList.toggle('on', !!(p[e.dataset.k] || r[e.dataset.k])));
    // eventos
    $('eventos').innerHTML = d.eventos.slice().reverse().map(e => `<li><time>${hora(e.t)}</time><span class="${e.nivel === 'info' ? '' : e.nivel}"></span></li>`).join('');
    const li = $('eventos').children;
    d.eventos.slice().reverse().forEach((e, i) => { li[i].lastChild.textContent = e.texto; });
    // cámara 2: disponible solo si el servidor la tiene
    document.querySelector('#segCam [data-v="2"]').disabled = !d.cam2_disponible;
    document.querySelector('#segCam [data-v="12"]').disabled = !d.cam2_disponible;
  }

  // ---- pestañas del brazo: velocidades | gráficas | cálculos | rutas
  const COL = ['#0f766e', '#2563eb', '#d97706', '#9333ea', '#dc2626', '#64748b'];
  const hist = [];                       // {t, q, v} de los últimos 30 s
  let pestana = 'vel', grafModo = 'q', rutas = null, cfgLanz = null;
  $('leyenda').innerHTML = NOMBRES.map((n, i) => `<span><b style="background:${COL[i]}"></b>${n}</span>`).join('');
  function pestanaA(t) {
    pestana = t;
    document.querySelectorAll('#segBrazo button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.t === t)));
    for (const k of ['vel', 'graf', 'calc', 'rutas']) $('tab' + k[0].toUpperCase() + k.slice(1)).hidden = k !== t;
    if (t === 'rutas') cargarRutas();
    if (t === 'graf') dibujarGraf();
    if (t === 'calc') pedirCalc();
  }
  document.querySelectorAll('#segBrazo button').forEach(b => b.onclick = () => pestanaA(b.dataset.t));
  document.querySelectorAll('#segGraf button').forEach(b => b.onclick = () => {
    grafModo = b.dataset.g;
    document.querySelectorAll('#segGraf button').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
    dibujarGraf();
  });
  function preparar(cv) {
    const dpr = window.devicePixelRatio || 1, w = cv.clientWidth, h = cv.clientHeight;
    if (cv.width !== Math.round(w * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
    const g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, h);
    return [g, w, h];
  }
  const estilo = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  function trazar(cv, series, xs, xmin, xmax, etqX) {
    const [g, w, h] = preparar(cv);
    const ml = 38, mb = 16, mt = 6, mr = 6;
    let lo = Infinity, hi = -Infinity;
    series.forEach(s => s.forEach(v => { lo = Math.min(lo, v); hi = Math.max(hi, v); }));
    if (!isFinite(lo)) return;
    if (hi - lo < 2) { lo -= 1; hi += 1; }
    const pad = (hi - lo) * 0.08; lo -= pad; hi += pad;
    const X = x => ml + (x - xmin) / (xmax - xmin || 1) * (w - ml - mr), Y = y => mt + (1 - (y - lo) / (hi - lo)) * (h - mt - mb);
    g.strokeStyle = estilo('--borde'); g.fillStyle = estilo('--tenue'); g.font = '10.5px system-ui'; g.lineWidth = 1;
    for (let i = 0; i <= 4; i++) {
      const v = lo + (hi - lo) * i / 4, y = Y(v);
      g.beginPath(); g.moveTo(ml, y); g.lineTo(w - mr, y); g.stroke();
      g.textAlign = 'right'; g.fillText(v.toFixed(0), ml - 4, y + 3);
    }
    g.textAlign = 'left'; g.fillText(etqX, ml, h - 3);
    series.forEach((s, i) => {
      g.strokeStyle = COL[i]; g.lineWidth = 1.6; g.beginPath();
      s.forEach((v, k) => { const x = X(xs[k]), y = Y(v); k ? g.lineTo(x, y) : g.moveTo(x, y); });
      g.stroke();
    });
  }
  function dibujarGraf() {
    if (pestana !== 'graf' || hist.length < 2) return;
    const t1 = hist[hist.length - 1].t;
    const xs = hist.map(p => p.t - t1);
    trazar($('grafica'), NOMBRES.map((_, i) => hist.map(p => (grafModo === 'q' ? p.q : p.v)[i])), xs, -30, 0, 'últimos 30 s');
  }
  async function pedirCalc() {
    if (pestana !== 'calc') return;
    try {
      const c = await (await fetch('/api/calculos', {cache: 'no-store'})).json();
      if (c.error) { $('calcTxt').textContent = 'No se pudo calcular: ' + c.error; }
      else {
        $('matT').innerHTML = c.T06.map(f => '<tr>' + f.map(v => `<td>${v.toFixed(3)}</td>`).join('') + '</tr>').join('');
        $('calcTxt').textContent = `Punta ${c.tcp_mm.map(v => v.toFixed(0)).join(', ')} mm · herramienta inclinada ${c.inclinacion_deg}°`;
        const mx = Math.max(...c.sigma, 0.001);
        $('sigmas').innerHTML = c.sigma.map((s, i) => `<div class="sg"><span>σ${i + 1}</span><div class="pista"><i style="width:${(s / mx * 100).toFixed(0)}%"></i></div><span>${s.toFixed(3)}</span></div>`).join('');
        $('sigTxt').textContent = `σmín ${c.sigma_min} · cond ${c.condicion} · det J ${c.det_J} · ${c.estado}`;
        $('matJ').innerHTML = c.J.map(f => '<tr>' + f.map(v => `<td>${v.toFixed(2)}</td>`).join('') + '</tr>').join('');
      }
    } catch (e) { /* servidor ocupado: se reintenta */ }
    setTimeout(pedirCalc, 700);
  }
  function tarjetaOp(tipo, o, sel) {
    const m = o.metricas, t = m.tiempo_c02_s, rec = m.recorrido_articular_deg;
    const hol = m.holgura_min_cajas_mesa_mm ?? m.holgura_min_mm;
    return `<button class="op" data-tipo="${tipo}" data-id="${o.id}" aria-pressed="${sel === o.id}" ${o.valida && (o.probada_en_real || !cfgLanz || cfgLanz.sin_probar) ? '' : 'disabled'} title="${o.descripcion.replace(/"/g, '&quot;')}">
      <b>${o.nombre}</b><i class="tag ${o.probada_en_real ? '' : 'no'}">${o.probada_en_real ? 'probada' : 'sin probar'}</i>
      <span>${o.criterio}</span><span>${t.toFixed(0)} s · ${rec.toFixed(0)}° · pico ${m.pico_dq_por_orden.toFixed(0)}°/orden${hol != null ? ' · holgura ' + hol.toFixed(0) + ' mm' : ''}</span></button>`;
  }
  function pintarRutas() {
    if (!rutas || !rutas.listo) { $('rutaTxt').textContent = rutas && rutas.error ? 'Error: ' + rutas.error : 'Calculando las opciones (unos segundos)…'; return; }
    $('opRecojo').innerHTML = rutas.recojo.map(o => tarjetaOp('recojo', o, rutas.seleccion.recojo)).join('');
    $('opDejado').innerHTML = rutas.dejado.map(o => tarjetaOp('dejado', o, rutas.seleccion.dejado)).join('');
    document.querySelectorAll('.op').forEach(b => b.onclick = async () => {
      const r = await (await fetch(`/api/ruta?tipo=${b.dataset.tipo}&id=${b.dataset.id}`, {method: 'POST'})).json();
      $('rutaTxt').textContent = r.ok ? 'Elegida: ' + r.msg + '. Se aplica en el próximo ciclo.' : 'No se pudo: ' + r.msg;
      cargarRutas(true);
    });
    const rec = rutas.recojo.find(o => o.id === rutas.seleccion.recojo), dej = rutas.dejado.find(o => o.id === rutas.seleccion.dejado);
    const pasos = [...(rec ? rec.pasos : []), ...(dej ? dej.pasos : [])];
    trazar($('grafRuta'), NOMBRES.map((_, i) => pasos.map(p => p[i])), pasos.map((_, k) => k), 0, Math.max(1, pasos.length - 1), `órdenes del recorrido (recojo + dejado): ${pasos.length}`);
  }
  async function cargarRutas(fuerza) {
    if (pestana !== 'rutas') return;
    try { rutas = await (await fetch('/api/rutas', {cache: 'no-store'})).json(); } catch (e) { return; }
    pintarRutas();
    if (!rutas.listo && !rutas.error) setTimeout(cargarRutas, 1500);
  }

  // ---- sondeo del estado
  async function sondear() {
    try {
      const r = await fetch('/api/estado', {cache: 'no-store'});
      pintar(await r.json());
      sinRespuesta = 0;
    } catch (e) {
      if (++sinRespuesta > 8) { const fr = $('franja'); fr.hidden = false; fr.className = 'franja error'; fr.textContent = 'Sin respuesta del servidor de la interfaz…'; }
    }
    setTimeout(sondear, 120);
  }

  // ---- cámaras (solo se piden las que están a la vista)
  let vista = '1';
  try { vista = localStorage.getItem('vistaCam') || '1'; } catch (e) { /* sin almacenamiento */ }
  function aplicarVista(v) {
    vista = v;
    try { localStorage.setItem('vistaCam', v); } catch (e) { /* ok */ }
    document.querySelectorAll('#segCam button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === v)));
    $('fig1').hidden = !v.includes('1'); $('fig2').hidden = !v.includes('2');
    $('vistas').className = 'vistas ' + (v === '12' ? 'dos' : 'uno');
  }
  document.querySelectorAll('#segCam button').forEach(b => b.onclick = () => aplicarVista(b.dataset.v));
  aplicarVista(['1', '2', '12'].includes(vista) ? vista : '1');
  function bucleCam(n) {
    const img = $('img' + n);
    const siguiente = () => setTimeout(pedir, 130);
    function pedir() {
      if (document.hidden || !vista.includes(String(n))) return setTimeout(pedir, 400);
      img.onload = siguiente; img.onerror = () => setTimeout(pedir, 1000);
      img.src = `/api/cam/${n}.jpg?t=${Date.now()}`;
    }
    pedir();
  }

  // ---- botones fijos
  async function accion(url, boton) {
    boton.disabled = true;
    try {
      const r = await fetch(url, {method: 'POST'});
      const j = await r.json();
      const fr = $('franja'); fr.hidden = false; fr.className = 'franja ' + (j.ok ? 'ok' : 'error'); fr.textContent = j.msg;
    } catch (e) {
      const fr = $('franja'); fr.hidden = false; fr.className = 'franja error'; fr.textContent = 'No se pudo enviar la orden: ' + e.message;
    }
    boton.disabled = false;
  }
  document.querySelectorAll('#segForz button').forEach(b => b.onclick = async () => {
    const r = await (await fetch('/api/forzar?modo=' + b.dataset.m, {method: 'POST'})).json();
    const fr = $('franja'); fr.hidden = false; fr.className = 'franja ' + (r.ok ? (b.dataset.m === 'camara' ? 'ok' : '') : 'error'); fr.textContent = r.msg;
  });
  $('bParar').onclick = () => accion('/api/parar', $('bParar'));
  $('bCero').onclick = () => accion('/api/cero', $('bCero'));
  document.addEventListener('keydown', e => { if (e.key === 'Escape') $('bParar').click(); });

  // ---- configuracion impuesta por el lanzador (admin)
  fetch('/api/config', {cache: 'no-store'}).then(r => r.json()).then(cfg => {
    cfgLanz = cfg;
    const v = cfg.camaras;
    document.querySelector('#segCam [data-v="1"]').hidden = v === '2';
    document.querySelector('#segCam [data-v="2"]').hidden = v === '1';
    document.querySelector('#segCam [data-v="12"]').hidden = v !== '12';
    if (!vista.split('').every(ch => v.includes(ch))) aplicarVista(v === '2' ? '2' : '1');
    document.querySelector('.ctl.forz').hidden = !cfg.forzado;
    if (rutas) pintarRutas();
  }).catch(() => {});
  mesa.listo.catch(() => { $('faseTxt').textContent = 'No se pudieron cargar los recursos de la planta.'; });
  sondear();                          // no depende de que las imágenes de la planta terminen de decodificar
  bucleCam(1); bucleCam(2);
})();
