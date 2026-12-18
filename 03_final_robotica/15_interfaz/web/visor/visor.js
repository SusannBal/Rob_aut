// Visor de planta · API de lectura para la interfaz. Sin conexión automática al equipo.
(() => {
  'use strict';
  const recursos = new URL('recursos/', document.currentScript.src);
  const brazo = window.IRB120Planta;
  const depositoInicial = {xMm:1467.5, yMm:475, anchoMm:290, fondoMm:150};
  const vias = {
    MB: [-779,-112,1055,-112], CW: [1055,-112,1055,112],
    MC: [1055,112,120,112], MA: [120,112,-779,112],
    CX: [-779,112,-779,-112], CZ: [204,112,204,-112]
  };
  const sensores = {P1:[-669,112],P2:[-270,112],P3:[400,112],
                    P4:[-230,-112],P5:[398,-112],P6:[840,-112]};
  const motores = ['MA','MB','MC'], cilindros = ['CX','CZ','CW'];
  const entre = (a,b,t) => t===1 ? b : a+(b-a)*t;
  const numero = (n,min,max) => Number.isFinite(n) && n>=min && n<=max;
  function exigir(condicion,nombre) {
    if (!condicion) throw new TypeError('Dato de planta inválido · '+nombre);
  }
  function posicion(caja,dep) {
    const tramo=caja.tramo;
    if (tramo==='PINZA') return null;
    if (tramo==='DEPOSITO') return [dep.xMm,dep.yMm];
    if (tramo==='XY') {
      exigir(numero(caja.xMm,-1300,2120) && numero(caja.yMm,-500,600),'XY');
      return [caja.xMm,caja.yMm];
    }
    exigir(Object.hasOwn(vias,tramo) && numero(caja.avance,0,1),'tramo / avance');
    const [x,y,finX,finY]=vias[tramo];
    return [entre(x,finX,caja.avance),entre(y,finY,caja.avance)];
  }
  function grupo(datos,ids,esCarrera) {
    exigir(datos && typeof datos==='object' && !Array.isArray(datos),'grupo');
    for (const [id,valor] of Object.entries(datos)) {
      exigir(ids.includes(id) && (esCarrera ? numero(valor,0,1) : typeof valor==='boolean'),id);
    }
    return Object.fromEntries(ids.map(id=>[id,datos[id] ?? (esCarrera?0:false)]));
  }
  function normalizar(datos,dep) {
    exigir(datos && typeof datos==='object' && Array.isArray(datos.cajas),'cajas');
    if (datos.seq!==undefined) exigir(Number.isSafeInteger(datos.seq) && datos.seq>=0,'seq');
    const motor=grupo(datos.motores ?? {},motores,false);
    const piston=grupo(datos.cilindros ?? {},cilindros,true);
    const sensor=grupo(datos.sensores ?? {},Object.keys(sensores),false);
    const robot=datos.robot ?? {fase:'reposo',avance:0};
    let q;
    if (robot.ejesDeg!==undefined) {
      exigir(Array.isArray(robot.ejesDeg) && robot.ejesDeg.length===6 &&
             Array.from(robot.ejesDeg).every(a=>numero(a,-3600,3600)),'ejesDeg');
      q=robot.ejesDeg.slice();
    } else {
      exigir(brazo.fases.includes(robot.fase) && numero(robot.avance ?? 0,0,1),'fase / avance');
      q=brazo.porFase(robot.fase,robot.avance ?? 0,dep);
    }
    const ids=new Set();
    let enPinza=false;
    const cajas=datos.cajas.map(c=>{
      exigir(c && typeof c.id==='string' && c.id.length>0 && !ids.has(c.id),'id de caja');
      ids.add(c.id);
      const color=['nosafe','no segura'].includes(c.color) ? 'no_segura' : c.color;
      exigir(['blanca','negra','desconocida','no_segura'].includes(color),'color');
      exigir(!enPinza || c.tramo!=='PINZA','dos cajas en pinza');
      if (c.tramo==='PINZA') enPinza=true;
      if(c.giroDeg!==undefined) exigir(Number.isFinite(c.giroDeg),'giroDeg');
      return {id:c.id,color,tramo:c.tramo,xy:posicion(c,dep),giro:c.giroDeg ?? 0};
    });
    return {q,motor,piston,sensor,cajas,enPinza,medido:robot.ejesDeg!==undefined};
  }
  function mezclar(a,b,t,tcp) {
    const q=b.q.map((n,i)=>entre(a.q[i],n,t));
    const fk=brazo.cinematica(q,b.medido ? tcp : undefined);
    const piston={};
    for (const id of cilindros) piston[id]=entre(a.piston[id],b.piston[id],t);
    const cajas=b.cajas.map(c=>{
      const antes=a.cajas.find(o=>o.id===c.id);
      let xy=c.xy;
      if (c.tramo==='PINZA') xy=fk.tcp.slice(0,2);
      else if (antes?.xy) xy=c.xy.map((v,k)=>entre(antes.xy[k],v,t));
      return {...c,xy};
    });
    return {...b,q,fk,piston,cajas};
  }
  function redondo(ctx,x,y,w,h,r,color) {
    ctx.fillStyle=color;
    ctx.beginPath();
    ctx.roundRect(x,y,w,h,r);
    ctx.fill();
  }
  function pintarCilindro(ctx,id,progreso) {
    const [x,y]=vias[id];
    const signo=Math.sign(y);
    ctx.save();
    ctx.translate(x,0);
    ctx.scale(1,signo);
    const borde=-141+progreso*224;
    const grad=ctx.createLinearGradient(-7,0,7,0);
    grad.addColorStop(0,'#657984');
    grad.addColorStop(.46,'#f2f7fa');
    grad.addColorStop(1,'#566975');
    ctx.fillStyle=grad;
    ctx.fillRect(-7,-184,14,borde+184);
    redondo(ctx,-31,borde-5,62,10,2,'#253c49');
    redondo(ctx,-29,borde-5,58,3,1,progreso>.01?'#00bd99':'#647988');
    ctx.restore();
  }
  function pintarBanda(ctx,id,distancia) {
    const [x,y,xFin]=vias[id], sentido=Math.sign(xFin-x);
    ctx.save();
    ctx.translate(x,-y);
    ctx.scale(sentido,1);
    ctx.strokeStyle='rgba(74,58,28,.40)';
    ctx.lineJoin='round';ctx.lineWidth=5;
    for(let i=20+distancia%155;i<Math.abs(xFin-x)-28;i+=155) {
      if (Math.abs((x+sentido*i)-204)<58) continue;
      ctx.beginPath();
      ctx.moveTo(i-11,-14);ctx.lineTo(i+2,0);ctx.lineTo(i-11,14);
      ctx.stroke();
    }
    ctx.restore();
  }
  function pintarCaja(ctx,c,escala) {
    const [x,y]=c.xy;
    const color={negra:'#191e24',blanca:'#ffffff',desconocida:'#99a6ad',no_segura:'#ffc455'}[c.color];
    ctx.save();
    ctx.translate(x,-y);
    ctx.rotate(-c.giro*Math.PI/180);
    ctx.shadowColor='rgba(11,32,42,.35)';
    ctx.shadowBlur=6*escala;
    ctx.shadowOffsetY=3*escala;
    redondo(ctx,-25,-25,50,50,4,color);
    ctx.shadowColor='transparent';
    ctx.strokeStyle=c.color==='negra'?'#eaf2f5':'#344958';
    ctx.lineWidth=3;
    ctx.stroke();
    if(c.color==='no_segura') {
      ctx.fillStyle='#51300b';
      ctx.font='bold 42px sans-serif';
      ctx.textAlign='center';
      ctx.textBaseline='middle';
      ctx.fillText('?',0,2);
    } else {
      ctx.fillStyle=c.color==='negra'?'#3c454f':'#d3dbdf';
      ctx.fillRect(-4,-22,8,44);
    }
    if (c.tramo==='PINZA') {
      ctx.strokeStyle='#00b49b';ctx.lineWidth=5;
      for (const lado of [-1,1]) {
        ctx.beginPath();ctx.moveTo(lado*27,-30);ctx.lineTo(lado*36,-30);
        ctx.lineTo(lado*36,30);ctx.lineTo(lado*27,30);ctx.stroke();
      }
    }
    ctx.restore();
  }
  function rotulo(ctx,x,y,id,activo,tam) {
    ctx.save();
    ctx.translate(x,-y);
    ctx.scale(tam,tam);
    redondo(ctx,-27,-13,54,26,6,activo?'#006e5d':'#f7fafcf0');
    ctx.fillStyle=activo?'#a2ffdf':'#8b9ba5';
    ctx.beginPath();ctx.arc(-16,0,3.5,0,2*Math.PI);ctx.fill();
    ctx.fillStyle=activo?'#ffffff':'#273f51';
    ctx.font='600 14px system-ui, sans-serif';
    ctx.textBaseline='middle';ctx.textAlign='center';ctx.fillText(id,5,.5);
    ctx.restore();
  }
  function cargar(nombre) {
    const img=new Image();
    img.src=new URL(nombre,recursos);
    return img;
  }
  function crearVisorMesa(contenedor,opciones={}) {
    const dep={...depositoInicial,...opciones.deposito};
    const tcp=opciones.tcpMm ?? [0,0,60];
    exigir(Array.isArray(tcp) && tcp.length===3 && tcp.every(Number.isFinite),'tcpMm');
    exigir(numero(dep.anchoMm,60,500) && numero(dep.fondoMm,60,300) &&
           numero(dep.xMm,1320,1950) && numero(dep.yMm,300,550),'depósito');
    const suavizado=opciones.interpolacionMs ?? 100;
    const vencimiento=opciones.caducidadMs ?? 2000;
    exigir(numero(suavizado,0,1000) && numero(vencimiento,100,60000),'tiempos');
    const canvas=document.createElement('canvas');
    canvas.setAttribute('role','img');
    canvas.setAttribute('aria-label','Vista en planta de las cintas y el robot ABB');
    canvas.style.cssText='display:block;width:100%;height:100%';
    contenedor.append(canvas);
    const ctx=canvas.getContext('2d');
    const mesa=cargar('planta.webp'), cajaAbierta=cargar('deposito.webp');
    const dibujarRobot=brazo.crearRender();
    let ancho=0,alto=0,dpr=1,escala=1,etiquetas=opciones.etiquetas ?? true;
    let inicializado=false,destruido=false,animacion=0,ultimo=0,caduca=0,orden=-1;
    let estado='esperando',desde=normalizar({cajas:[]},dep),destino=desde;
    let llegada=0,duracion=0;
    const recorrido={MA:0,MB:0,MC:0};
    function avisar(nuevo) {
      if (estado===nuevo) return;
      estado=nuevo;
      opciones.alEstado?.(estado);
      canvas.dispatchEvent(new CustomEvent('mesa:estado',{bubbles:true,detail:estado}));
    }
    function muestra(ahora) {
      const t=duracion===0 ? 1 : Math.min(1,Math.max(0,(ahora-llegada)/duracion));
      return mezclar(desde,destino,t,tcp);
    }
    function dibujar(t) {
      animacion=0;
      if(!inicializado || destruido || !ancho || !alto) return;
      const s=muestra(t);
      const dt=Math.max(0,Math.min(100,t-ultimo));
      ultimo=t;
      ctx.resetTransform();
      ctx.clearRect(0,0,canvas.width,canvas.height);
      ctx.setTransform(escala,0,0,escala,canvas.width/2-410*escala,canvas.height/2+70*escala);
      ctx.imageSmoothingQuality='high';
      ctx.save();
      ctx.shadowColor='rgba(24,48,65,.17)';ctx.shadowBlur=17*escala;
      ctx.shadowOffsetY=9*escala;
      ctx.drawImage(mesa,-1390,-640,3600,1140);
      ctx.drawImage(cajaAbierta,dep.xMm-dep.anchoMm*150/290,-dep.yMm-dep.fondoMm*80/150,
                    dep.anchoMm*300/290,dep.fondoMm*160/150);
      ctx.restore();
      let enMarcha=false;
      for(const id of motores) if (s.motor[id]) {
        if(estado==='activo') {
          recorrido[id]+=dt*.32;
          enMarcha=true;
        }
        pintarBanda(ctx,id,recorrido[id]);
      }
      for(const id of cilindros) pintarCilindro(ctx,id,s.piston[id]);
      for(const [id,[x,y]] of Object.entries(sensores)) {
        if(s.sensor[id]) {
          ctx.fillStyle='#00ae8f50';ctx.fillRect(x-5,-y-46,10,92);
          ctx.fillStyle='#00e5a3';ctx.beginPath();ctx.arc(x,-y-Math.sign(y)*72,10,0,Math.PI*2);ctx.fill();
        }
      }
      dibujarRobot(ctx,s.q,s.fk,escala,s.enPinza);
      // Símbolos en la capa superior para conservar la lectura bajo el pórtico y la muñeca.
      for(const c of s.cajas) pintarCaja(ctx,c,escala);
      if(etiquetas) {
        const tam=Math.max(1.45,Math.min(2.65,dpr/escala*.84));
        for(const [id,[x,y]] of Object.entries(sensores)) rotulo(ctx,x,Math.sign(y)*298,id,s.sensor[id],tam);
        rotulo(ctx,-1110,205,'MA',s.motor.MA,tam);
        rotulo(ctx,-1110,-205,'MB',s.motor.MB,tam);
        rotulo(ctx,943,321,'MC',s.motor.MC,tam);
        rotulo(ctx,-779,459,'CX',s.piston.CX>.001,tam);
        rotulo(ctx,204,459,'CZ',s.piston.CZ>.001,tam);
        rotulo(ctx,1055,-448,'CW',s.piston.CW>.001,tam);
      }
      if(enMarcha || t<llegada+duracion) solicitar();
    }
    function solicitar() {
      if(!animacion && !destruido) animacion=requestAnimationFrame(dibujar);
    }
    function ajustar() {
      ancho=contenedor.clientWidth; alto=contenedor.clientHeight;
      dpr=Math.min(2,window.devicePixelRatio||1);
      canvas.width=Math.round(ancho*dpr);canvas.height=Math.round(alto*dpr);
      escala=Math.min(canvas.width/3600,canvas.height/1140);
      solicitar();
    }
    const observador=new ResizeObserver(ajustar);
    observador.observe(contenedor);
    ajustar();
    const listo=Promise.all([mesa.decode(),cajaAbierta.decode()]).then(()=>{
      inicializado=true;
      solicitar();
    }).catch(error=>{avisar('error');throw error});
    function actualizar(datos) {
      if (destruido) return false;
      const nueva=normalizar(datos,dep);
      if(datos.seq!==undefined && datos.seq<=orden) return false;
      if(datos.seq!==undefined) orden=datos.seq;
      const ahora=performance.now();
      desde=muestra(ahora);
      destino=nueva;
      duracion=estado==='activo'?suavizado:0;
      llegada=ahora;
      if(estado!=='activo') ultimo=ahora;
      avisar('activo');
      clearTimeout(caduca);
      caduca=setTimeout(()=>congelar('sin señal'),vencimiento);
      solicitar();
      return true;
    }
    function congelar(motivo='sin señal') {
      clearTimeout(caduca);
      destino=desde=muestra(performance.now());
      duracion=0;
      avisar(motivo);solicitar();
    }
    function reiniciar() {
      orden=-1;
      destino=desde=normalizar({cajas:[]},dep);
      congelar('esperando');
    }
    let socket=null, reintentar=0;
    function desconectar() {
      clearTimeout(reintentar);
      if(socket) {
        socket.onclose=socket.onopen=socket.onmessage=null;
        socket.close();socket=null;
      }
      congelar();
    }
    function conectar(url) {
      const direccion=new URL(url,location.href);
      exigir(['ws:','wss:'].includes(direccion.protocol),'WebSocket');
      desconectar();
      function abrir() {
        if(destruido) return;
        socket=new WebSocket(direccion);
        socket.onopen=()=>{orden=-1;avisar('esperando')};
        socket.onmessage=e=>{
          try {actualizar(JSON.parse(e.data))}
          catch(error) {opciones.alError?.(error)}
        };
        socket.onclose=()=>{
          congelar();
          reintentar=setTimeout(abrir,1500);
        };
      }
      abrir();
    }
    function destruir() {
      destruido=true;desconectar();observador.disconnect();
      cancelAnimationFrame(animacion);canvas.remove();
    }
    function leer() {
      const s=muestra(performance.now());
      return {estado,seq:orden,ejesDeg:s.q,tcpMm:s.fk.tcp,cilindros:s.piston,
        cajas:s.cajas.map(c=>({id:c.id,tramo:c.tramo,color:c.color,xMm:c.xy[0],yMm:c.xy[1]}))};
    }
    return {listo,actualizar,leer,reiniciar,conectar,desconectar,destruir,
            etiquetas(valor){etiquetas=Boolean(valor);solicitar()}};
  }
  window.crearVisorMesa=crearVisorMesa;
})();
