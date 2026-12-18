(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const J = {'Content-Type': 'application/json'};
  const PASOS = [['llegar', 'Ir al regalo', 'pose inicial → 5 cm antes (juntas) → últimos 5 cm en recta, pinza abierta'],
                 ['cerrar', 'Cerrar pinza', 'agarra el regalo (DO7 = 1)'],
                 ['alzar', 'Alzar 5 cm', 'avanza hacia donde apunta la pinza, a la misma altura'],
                 ['volver', 'Volver a pose inicial', 'sube J3 con J5 sincronizado y gira a [0,0,0,0,0,0]'],
                 ['dejar', 'Llevar a la pose de dejado', 'retrae J2/J3, gira J1 109°, extiende · pinza horizontal'],
                 ['abrir', 'Abrir pinza (soltar)', 'suelta el regalo (DO7 = 0)'],
                 ['volver', 'Volver a pose inicial', 'la misma ruta del dejado al revés']];
  const LUGAR = {pose_inicial_regalo: 'pose inicial regalo', regalo: 'en el regalo', alzado: 'regalo alzado', dejado: 'pose de dejado', inicio_retraido: 'inicio retraído'};
  let est = null, nEv = 0, pidiendo = false, tFranja = 0;

  function franja(t, tipo) { const f = $('franja'); f.textContent = t; f.className = 'franja ' + (tipo || ''); f.hidden = false; tFranja = Date.now(); }
  function chip(id, txt, nivel) { const e = $(id); e.lastChild.textContent = txt; e.className = 'chip ' + nivel; }

  function pintarPasos() {
    const ol = $('pasos'); ol.innerHTML = '';
    PASOS.forEach(([a, nombre, desc], i) => {
      const p = est.planes[a], li = document.createElement('li');
      const enCurso = est.ocupado === a, sug = !est.ocupado && est.siguiente === a;
      li.className = (enCurso ? 'encurso' : '') + (sug ? ' actual' : '');
      const t = p.t_s ? ` · ~${p.t_s} s` : '';
      li.innerHTML = `<span class="n">${i + 1}</span><div><b>${nombre}</b><span>${(p.posible || est.ocupado) ? desc + t : p.motivo}</span></div>`;
      const b = document.createElement('button'); b.className = 'btn'; b.textContent = enCurso ? 'en curso…' : 'Ejecutar';
      b.disabled = !p.posible || !!est.ocupado; b.onclick = () => pedir(a);
      li.appendChild(b); ol.appendChild(li);
    });
    const s = est.siguiente, bs = $('bSiguiente');
    bs.disabled = !s || !!est.ocupado || !est.planes[s]?.posible;
    bs.textContent = est.ocupado ? `En curso: ${est.planes[est.ocupado]?.nombre || est.ocupado}` : (s ? `Siguiente: ${est.planes[s].nombre}` : '—');
    bs.onclick = () => s && pedir(s);
    const [i, n] = est.progreso;
    $('prog').hidden = !est.ocupado || !n; $('progIn').style.width = n ? `${100 * i / n}%` : '0';
    $('nProg').textContent = est.ocupado && n ? `orden ${i} de ${n}` : '';
  }

  function pedir(accion) {
    const p = est.planes[accion];
    $('dlgTit').textContent = p.nombre;
    $('dlgTxt').textContent = p.motivo + (p.ordenes ? ` · ${p.ordenes} órdenes, ~${p.t_s} s` : '');
    const checks = est.modo === 'real'
      ? ['Docente presente y mano en la seta', 'Zona libre' + (accion === 'dejar' ? ' (J1 gira hasta 109° hacia la izquierda de la mesa)' : '') + (accion === 'volver' && est.donde === 'alzado' ? ' (la punta sale ~16 cm hacia afuera y sube)' : ''),
         ...(accion === 'abrir' ? ['El regalo está apoyado o se puede soltar'] : [])]
      : [est.modo === 'seco' ? 'EN SECO: el brazo real NO se mueve' : 'SIMULADO: nada conectado'];
    $('dlgChecks').innerHTML = checks.map(c => `<li>${c}</li>`).join('');
    $('dlgSi').textContent = est.modo === 'real' ? 'Mover el brazo' : 'Ejecutar';
    const d = $('dlg');
    d.onclose = async () => {
      if (d.returnValue !== 'si') return;
      const r = await (await fetch('/api/accion', {method: 'POST', headers: J, body: JSON.stringify({accion, confirmado: true})})).json();
      franja(r.msg, r.ok ? 'ok' : 'error');
    };
    d.returnValue = ''; d.showModal();
  }

  function dibujar() {
    const pts = est.cadena, aros = est.aros;
    for (const [id, vista] of [['cvArriba', 'arriba'], ['cvLado', 'lado']]) {
      const cv = $(id), g = cv.getContext('2d'), W = cv.width, H = cv.height;
      const css = getComputedStyle(document.documentElement);
      g.clearRect(0, 0, W, H);
      const esc = vista === 'arriba' ? W / 1500 : W / 900;
      const P = vista === 'arriba' ? p => [W / 2 - p[1] * esc, H / 2 - p[0] * esc]
                                   : p => [40 + Math.hypot(p[0], p[1]) * esc, H - 30 - p[2] * esc];
      if (vista === 'arriba') {
        g.fillStyle = css.getPropertyValue('--aro');
        for (const [x0, y0, x1, y1] of aros) { const a = P([x1, y1]), b = P([x0, y0]); g.fillRect(a[0], a[1], b[0] - a[0], b[1] - a[1]); }
        g.strokeStyle = css.getPropertyValue('--borde'); g.setLineDash([4, 4]); g.beginPath(); g.arc(W / 2, H / 2, 580 * esc, 0, 7); g.stroke(); g.setLineDash([]);
      } else {
        g.strokeStyle = css.getPropertyValue('--aro'); g.lineWidth = 2; g.beginPath(); g.moveTo(0, H - 30); g.lineTo(W, H - 30); g.stroke();
        g.fillStyle = css.getPropertyValue('--aro'); const y190 = H - 30 - 190 * esc, y140 = H - 30 - 140 * esc; g.fillRect(0, y190, W, y140 - y190);
      }
      g.strokeStyle = css.getPropertyValue('--brazo'); g.lineWidth = 6; g.lineCap = g.lineJoin = 'round'; g.beginPath();
      pts.forEach((p, i) => { const [x, y] = P(p); i ? g.lineTo(x, y) : g.moveTo(x, y); }); g.stroke();
      g.fillStyle = css.getPropertyValue('--texto'); pts.forEach(p => { const [x, y] = P(p); g.beginPath(); g.arc(x, y, 3, 0, 7); g.fill(); });
      const [xp, yp] = P(pts[pts.length - 1]); g.fillStyle = est.pinza ? css.getPropertyValue('--error') : css.getPropertyValue('--ok'); g.beginPath(); g.arc(xp, yp, 6, 0, 7); g.fill();
    }
  }

  function pintar() {
    chip('chModo', {real: 'Brazo REAL', seco: 'En seco', simulado: 'Simulado'}[est.modo], est.modo === 'real' ? 'error' : 'ok');
    chip('chLugar', est.donde ? LUGAR[est.donde] : 'fuera de la secuencia', est.donde ? 'ok' : 'aviso');
    chip('chPinza', est.pinza ? 'pinza CERRADA' : 'pinza abierta', est.pinza ? 'aviso' : 'ok');
    const h = est.horizontal_err; chip('chHoriz', `pinza ${h >= 0 ? '+' : ''}${h}° de la horizontal`, Math.abs(h) <= 3 ? 'ok' : 'aviso');
    est.q.forEach((v, i) => { $('j' + i).textContent = v.toFixed(2); });
    $('dPunta').textContent = est.punta.map(v => v.toFixed(0)).join(' · ');
    $('dHoriz').textContent = `${h >= 0 ? '+' : ''}${h}° (q2+q3+q5 = ${est.pitch_q235}°)`;
    $('dSigma').textContent = est.sigma_min == null ? '—' : est.sigma_min.toFixed(3) + (est.sigma_min < 0.05 ? ' · muñeca/codo cerca de singularidad' : '');
    $('dVel').textContent = est.velocidad ? `${est.velocidad} % de la ficha` : 'la del módulo';
    $('nDonde').textContent = est.error_lectura ? 'sin lectura del robot: ' + est.error_lectura : '';
    pintarPasos(); dibujar();
    const ul = $('eventos');
    for (const e of est.eventos) {
      const li = document.createElement('li'); li.className = e.nivel; li.innerHTML = `<time>${e.t}</time><span></span>`; li.lastChild.textContent = e.txt; ul.prepend(li);
      nEv = Math.max(nEv, e.n);
    }
    if (Date.now() - tFranja > 8000) $('franja').hidden = true;
  }

  async function sondear() {
    if (pidiendo) return; pidiendo = true;
    try { est = await (await fetch('/api/estado?desde=' + nEv, {cache: 'no-store'})).json(); pintar(); }
    catch (e) { chip('chModo', 'panel sin respuesta', 'error'); }
    finally { pidiendo = false; }
  }
  async function parar() { const r = await (await fetch('/api/parar', {method: 'POST', headers: J, body: '{}'})).json(); franja(r.msg, r.ok ? 'ok' : 'error'); }
  $('bParar').onclick = parar;
  document.addEventListener('keydown', e => { if (e.key === 'Escape') parar(); });
  sondear(); setInterval(sondear, 300);
})();
