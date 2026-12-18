(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const J = {'Content-Type': 'application/json'};
  const DESC_REGALO = {real: 'El brazo REAL se mueve. Requiere el IRC5 y el GO de hoy.', seco: 'Lee el brazo real pero NO lo mueve.', simulado: 'No necesita nada conectado.'};
  const DESC = {real: 'El brazo REAL se mueve. Requiere PLC e IRC5.', seco: 'El brazo no se mueve: recorre todo el ciclo en seco.', simulado: 'No necesita nada conectado.'};
  let cfg = null, est = {corriendo: false}, det = null, ultimoN = 0, camAbierta = false, guardando = 0;

  // ---------------------------------------------------------------- configuracion <-> controles
  function leerControles() {
    const sel = id => [...$(id).querySelectorAll('button')].find(b => b.getAttribute('aria-pressed') === 'true')?.dataset.v;
    return {
      secuencia: sel('segSec') || 'cajas', modo: sel('segModo'), plc: sel('segPlc'), cam1: sel('segCam1') === 'true', cam2: sel('segCam2') === 'true',
      velocidad: $('inVel').value === '' ? null : Number($('inVel').value), x_sim: Number($('selX').value),
      recojo: $('selRecojo').value, dejado: $('selDejado').value, puerto_interfaz: Number($('inPuerto').value),
      interfaz_camaras: sel('segVis'), interfaz_forzado: $('ckForzado').checked, interfaz_sin_probar: $('ckSinProbar').checked, interfaz_abrir: $('ckAbrir').checked
    };
  }
  function pintarSeg(id, valor) { $(id).querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === String(valor)))); }
  function aplicarControles(c) {
    cfg = c;
    pintarSeg('segSec', c.secuencia || 'cajas'); pintarSeg('segModo', c.modo); pintarSeg('segPlc', c.plc); pintarSeg('segCam1', c.cam1); pintarSeg('segCam2', c.cam2); pintarSeg('segVis', c.interfaz_camaras);
    $('inVel').value = c.velocidad ?? ''; $('selX').value = String(c.x_sim); $('selRecojo').value = c.recojo; $('selDejado').value = c.dejado; $('inPuerto').value = c.puerto_interfaz;
    $('ckForzado').checked = c.interfaz_forzado; $('ckSinProbar').checked = c.interfaz_sin_probar; $('ckAbrir').checked = c.interfaz_abrir;
    visibilidad();
  }
  function visibilidad() {
    const m = leerControles().modo, corr = est.corriendo, reg = leerControles().secuencia === 'regalo';
    $('modoDesc').textContent = reg ? DESC_REGALO[m] : DESC[m];
    $('secDesc').textContent = reg ? 'Recoge el regalo, lo alza, vuelve y lo deja. Sin cámara ni PLC.' : 'Clasificación de cajas negro/blanco con el PLC.';
    const mostrar = (c, v) => { document.querySelector(`.campo[data-c="${c}"]`).hidden = !v; };
    mostrar('plc', !reg && m !== 'simulado'); mostrar('cam1', !reg && m !== 'simulado'); mostrar('cam2', !reg && m !== 'simulado'); mostrar('vel', m === 'real'); mostrar('xsim', !reg && m === 'simulado');
    mostrar('recojo', !reg); mostrar('dejado', !reg);
    for (const el of [$('tPermite'), $('cPermite'), ...document.querySelectorAll('.tarjeta.camara')]) el.style.display = reg ? 'none' : '';
    document.querySelectorAll('.tarjeta:has(#campos), .tarjeta:has(#segModo)').forEach(t => t.classList.toggle('bloqueado', corr));
    $('bIniciar').hidden = corr; $('bDetener').hidden = !corr;
    $('bIniciar').disabled = !!(det && det.bloqueado);
    const chM = $('chModo'); chM.lastChild.textContent = {real: 'Brazo real', seco: 'En seco', simulado: 'Simulado'}[m]; chM.className = 'chip ' + (m === 'real' ? 'error' : 'ok');
  }
  async function guardar() {
    const mi = ++guardando;
    const c = leerControles();
    try {
      const r = await (await fetch('/api/config', {method: 'POST', headers: J, body: JSON.stringify(c)})).json();
      if (mi === guardando && r.ok) { cfg = r.config; if (r.config.modo === 'simulado') pintarSeg('segPlc', 'simulado'); }
      else if (!r.ok) franja(r.msg, 'error');
    } catch (e) { /* servidor ocupado */ }
    visibilidad(); sondearDeteccion();
  }
  function enlazar() {
    for (const id of ['segSec', 'segModo', 'segPlc', 'segCam1', 'segCam2', 'segVis']) {
      $(id).querySelectorAll('button').forEach(b => b.onclick = () => { pintarSeg(id, b.dataset.v); guardar(); });
    }
    for (const id of ['inVel', 'selX', 'selRecojo', 'selDejado', 'inPuerto', 'ckForzado', 'ckSinProbar', 'ckAbrir']) $(id).onchange = guardar;
  }

  // ---------------------------------------------------------------- avisos
  let tFranja = 0;
  function franja(t, tipo) {
    const f = $('franja'); f.hidden = !t; f.textContent = t || ''; f.className = 'franja ' + (tipo || '');
    clearTimeout(tFranja); if (t && tipo !== 'error') tFranja = setTimeout(() => { f.hidden = true; }, 6000);
  }
  function chip(id, texto, nivel) { const e = $(id); e.lastChild.textContent = texto; e.className = 'chip ' + nivel; }
  const dur = s => { s = Math.floor(s); const m = Math.floor(s / 60); return m ? `${m} min ${s % 60} s` : `${s} s`; };

  // ---------------------------------------------------------------- detección
  function pintarDeteccion(d) {
    det = d;
    const lista = $('deteccion');
    lista.innerHTML = d.items.map(i => `<li class="${i.estado}"><i></i><b>${i.nombre}</b><span>${i.requerido && i.estado !== 'na' ? '<span class="tag req">requerido</span>' : ''}</span>
      <span class="det"></span>${i.accion && i.accion.liberar ? `<button class="btn mini-b" data-liberar="${i.accion.liberar}">Liberar</button>` : ''}</li>`).join('');
    [...lista.children].forEach((li, n) => { li.querySelector('.det').textContent = d.items[n].detalle; });
    lista.querySelectorAll('[data-liberar]').forEach(b => b.onclick = async () => {
      const r = await (await fetch('/api/liberar', {method: 'POST', headers: J, body: JSON.stringify({puerto: Number(b.dataset.liberar)})})).json();
      franja(r.msg, r.ok ? 'ok' : 'error'); sondearDeteccion();
    });
    const falt = d.items.filter(i => i.requerido && i.estado === 'error'), alert_ = d.items.filter(i => i.estado === 'alerta');
    $('detInfo').textContent = falt.length ? `falta lo requerido (${falt.length})` : alert_.length ? `${alert_.length} alerta(s) opcional(es)` : 'todo en orden';
    chip('chReq', falt.length ? 'Falta ' + falt.map(i => i.nombre.split(' ')[0]).join(' y ') : alert_.length ? alert_.length + ' alerta(s)' : 'Requisitos OK', falt.length ? 'error' : alert_.length ? 'aviso' : 'ok');
    visibilidad();
  }
  let sondeandoDet = false;
  async function sondearDeteccion() {
    if (sondeandoDet) return;
    sondeandoDet = true;
    try { pintarDeteccion(await (await fetch('/api/deteccion', {cache: 'no-store'})).json()); } catch (e) { $('detInfo').textContent = 'sin respuesta'; }
    sondeandoDet = false;
  }

  // ---------------------------------------------------------------- estado y registros
  const clase = t => /ERROR|FALLA|Traceback|rechaz|NO se pudo|SystemExit/i.test(t) ? 'er' : /AVISO|ATENCION|SIN /i.test(t) ? 'av' : '';
  async function sondearEstado() {
    try {
      const e = await (await fetch('/api/estado?desde=' + ultimoN, {cache: 'no-store'})).json();
      const cambio = e.corriendo !== est.corriendo;
      est = e;
      if (e.n < ultimoN) { $('log').textContent = ''; ultimoN = 0; }
      const log = $('log'), abajo = log.scrollTop + log.clientHeight >= log.scrollHeight - 30;
      for (const l of e.lineas) {
        const s = document.createElement('span'); s.className = l.o === 'lanzador' ? 'lz' : clase(l.x); s.textContent = `${l.t} ${l.x}\n`; log.append(s);
        ultimoN = l.i;
      }
      while (log.childElementCount > 2000) log.firstChild.remove();
      if ($('ckAuto').checked && (abajo || e.lineas.length)) log.scrollTop = log.scrollHeight;
      chip('chEstado', e.deteniendo ? 'Deteniendo…' : e.corriendo ? `Corriendo · ${dur(e.segundos)}` : e.salida ? (e.salida.pedido ? 'Detenido' : `Terminó (código ${e.salida.codigo})`) : 'Detenido',
        e.deteniendo ? 'aviso' : e.corriendo ? 'ok' : (e.salida && !e.salida.pedido && e.salida.codigo !== 0 ? 'error' : ''));
      $('bAbrir').disabled = !e.panel; $('bParar').disabled = !e.corriendo; $('bCero').disabled = !e.corriendo;
      $('regInfo').textContent = e.corriendo ? `pid ${e.pid}` : '';
      if (cambio) { visibilidad(); if (e.corriendo) { cerrarCamUI(); } sondearDeteccion(); }
      $('bCam').disabled = e.corriendo; if (e.corriendo) $('camNota').textContent = 'la cámara la usa el servidor: mírala en la interfaz';
    } catch (er) { chip('chEstado', 'Sin respuesta del lanzador', 'error'); }
    setTimeout(sondearEstado, 700);
  }

  // ---------------------------------------------------------------- cámara 1 (ArUco)
  function cerrarCamUI() { camAbierta = false; $('imgCam').hidden = true; $('bCam').textContent = 'Ver cámara'; $('bRecal').disabled = true; $('camEstado').textContent = '—'; $('camEstado').className = 'camestado'; }
  async function accionCam(accion) {
    const r = await (await fetch('/api/camara', {method: 'POST', headers: J, body: JSON.stringify({accion})})).json();
    franja(r.msg, r.ok ? 'ok' : 'error');
    return r;
  }
  $('bCam').onclick = async () => {
    if (camAbierta) { await accionCam('cerrar'); cerrarCamUI(); sondearDeteccion(); return; }
    const r = await accionCam('abrir');
    if (r.ok) { camAbierta = true; $('imgCam').hidden = false; $('bCam').textContent = 'Cerrar cámara'; $('bRecal').disabled = false; bucleCam(); estadoCam(); sondearDeteccion(); }
  };
  $('bRecal').onclick = async () => {
    $('bRecal').disabled = true; $('camEstado').textContent = 'calibrando… no muevas nada';
    await accionCam('recalibrar'); $('bRecal').disabled = false; estadoCam(); sondearDeteccion();
  };
  function bucleCam() {
    const img = $('imgCam');
    const sig = () => { if (camAbierta) setTimeout(pedir, 140); };
    function pedir() { if (!camAbierta) return; if (document.hidden) return setTimeout(pedir, 500); img.onload = sig; img.onerror = () => setTimeout(pedir, 1000); img.src = '/api/cam1.jpg?t=' + Date.now(); }
    pedir();
  }
  async function estadoCam() {
    if (!camAbierta) return;
    try {
      const e = await (await fetch('/api/cam1_estado', {cache: 'no-store'})).json();
      const el = $('camEstado');
      if (!e.abierta) { cerrarCamUI(); return; }
      if (e.error) { el.textContent = e.error; el.className = 'camestado alerta'; }
      else if (e.sin_imagen) { el.textContent = 'esperando imagen…'; el.className = 'camestado'; }
      else if (e.sin_referencia) { el.textContent = 'sin referencia guardada: pulsa Recalibrar con los marcadores visibles'; el.className = 'camestado alerta'; }
      else if (e.movida) { el.textContent = `CÁMARA MOVIDA (${e.mov_medio} px): ajústala hasta que coincidan o recalibra`; el.className = 'camestado alerta'; }
      else if (e.vistos < 3) { el.textContent = `solo se ven ${e.vistos}/${e.ref} marcadores ArUco`; el.className = 'camestado alerta'; }
      else { el.textContent = `ArUco ${e.vistos}/${e.ref} en su sitio (${e.mov_medio} px)`; el.className = 'camestado ok'; }
    } catch (er) { /* reintenta */ }
    setTimeout(estadoCam, 1000);
  }

  // ---------------------------------------------------------------- confirmación e inicio
  function cerrarModal() { $('velo').hidden = true; }
  $('bIniciar').onclick = async () => {
    const c = leerControles();
    let r;
    try { r = await (await fetch('/api/resumen', {method: 'POST', headers: J, body: JSON.stringify(c)})).json(); } catch (e) { franja('no se pudo preparar la confirmación', 'error'); return; }
    if (!r.ok) { franja(r.msg, 'error'); return; }
    const s = r.resumen;
    $('mFilas').innerHTML = s.filas.map(() => '<tr><td></td><td></td></tr>').join('');
    [...$('mFilas').rows].forEach((tr, i) => { tr.cells[0].textContent = s.filas[i][0]; tr.cells[1].textContent = s.filas[i][1]; });
    $('mReal').hidden = !s.aviso_real; $('mReal').textContent = s.aviso_real || '';
    const al = $('mAlertas');
    al.hidden = !s.alertas.length;
    al.innerHTML = '<b>Alertas (no impiden iniciar)</b><ul></ul>';
    s.alertas.forEach(a => { const li = document.createElement('li'); li.textContent = `${a.nombre}: ${a.detalle}`; al.querySelector('ul').append(li); });
    $('mOk').disabled = s.requeridos.length > 0;
    $('velo').hidden = false; $('mOk').focus();
  };
  $('mCancelar').onclick = cerrarModal;
  $('velo').onclick = e => { if (e.target === $('velo')) cerrarModal(); };
  document.addEventListener('keydown', e => { if (e.key === 'Escape') cerrarModal(); });
  $('mOk').onclick = async () => {
    $('mOk').disabled = true;
    try {
      const r = await (await fetch('/api/iniciar', {method: 'POST', headers: J, body: JSON.stringify({config: leerControles(), confirmado: true})})).json();
      cerrarModal();
      if (r.ok) { cerrarCamUI(); franja('Iniciado', 'ok'); } else franja(r.msg, 'error');
    } catch (e) { franja('no se pudo iniciar', 'error'); }
    $('mOk').disabled = false;
  };
  $('bDetener').onclick = async () => { $('bDetener').disabled = true; await fetch('/api/detener', {method: 'POST', headers: J, body: '{}'}); setTimeout(() => { $('bDetener').disabled = false; }, 1500); };
  $('bAbrir').onclick = () => { if (est.config_activa) window.open('http://127.0.0.1:' + est.config_activa.puerto_interfaz, '_blank', 'noopener'); };
  $('bParar').onclick = async () => { const r = await (await fetch('/api/parar', {method: 'POST', headers: J, body: '{}'})).json(); franja(r.msg, r.ok ? 'ok' : 'error'); };
  $('bCero').onclick = async () => { const r = await (await fetch('/api/cero', {method: 'POST', headers: J, body: '{}'})).json(); franja(r.msg, r.ok ? 'ok' : 'error'); };
  $('bLimpiar').onclick = async () => { await fetch('/api/limpiar', {method: 'POST', headers: J, body: '{}'}); $('log').textContent = ''; };

  // ---------------------------------------------------------------- arranque
  fetch('/api/config').then(r => r.json()).then(c => { aplicarControles(c); enlazar(); sondearEstado(); sondearDeteccion(); setInterval(sondearDeteccion, 4000); });
})();
