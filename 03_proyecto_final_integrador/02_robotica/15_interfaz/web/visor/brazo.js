// Geometría del IRB 120 del gemelo. Todas las distancias de esta capa están en mm.
// Los puntos de animación solo se usan para ilustrar fases cuando faltan los ejes.
(() => {
  'use strict';
  const rad = Math.PI / 180;
  const baseX = 1567.5; // respecto al centro del tablero
  const largoHerramienta = 60;
  const multiplicar = (a, b) => {
    const c = Array(9);
    for (let i = 0; i < 9; i += 3) {
      for (let j = 0; j < 3; j++) {
        c[i+j] = a[i]*b[j] + a[i+1]*b[j+3] + a[i+2]*b[j+6];
      }
    }
    return c;
  };
  function desplazar(p, m, [x, y, z]) {
    return [p[0]+m[0]*x+m[1]*y+m[2]*z,
            p[1]+m[3]*x+m[4]*y+m[5]*z,
            p[2]+m[6]*x+m[7]*y+m[8]*z];
  }
  function decodificar(base64, Tipo) {
    const datos = Uint8Array.from(atob(base64), c => c.charCodeAt(0));
    return new Tipo(datos.buffer);
  }
  const piezas = window.MALLAS_IRB120.map(p => ({
    xyz: p.xyz, base: p.base,
    vertices: Float32Array.from(decodificar(p.vertices, Int16Array), x => x / 50),
    caras: decodificar(p.caras, Uint16Array),
    normales: decodificar(p.normales, Int8Array)
  }));

  // El montaje original invierte 180° la base en torno a Z.
  function cinematica(grados, tcp = [0, 0, largoHerramienta]) {
    let rot = [-1,0,0, 0,-1,0, 0,0,1];
    let origen = [baseX,0,0];
    const poses = piezas.map((pieza, i) => {
      origen = desplazar(origen, rot, pieza.xyz);
      const a = grados[i]*rad, c = Math.cos(a), s = Math.sin(a);
      rot = multiplicar(multiplicar(rot, pieza.base), [c,-s,0, s,c,0, 0,0,1]);
      return {origen, rot};
    });
    const brida = desplazar(origen, rot, [0,0,72]);
    const herramienta = multiplicar(rot, [-1,0,0, 0,-1,0, 0,0,1]);
    return {poses, tcp: desplazar(brida, herramienta, tcp), brida, herramienta};
  }

  const fases = ['reposo', 'aproximar', 'tomar', 'elevar', 'trasladar', 'soltar', 'retirar', 'volver'];
  function porFase(fase, avance, deposito) {
    const inicio = [-320,-55,449];
    const encima = [-512.5,-112,393.3];
    const toma = [-512.5,-112,341.3];
    const alto = [deposito.xMm-baseX,deposito.yMm,406];
    const entrega = [alto[0],alto[1],271];
    const medio = [-272,235,451];
    const replegado = [-340,-61,452];
    const ruta = {
      reposo: [inicio,inicio],
      aproximar: [inicio,[-430,-96,446],encima],
      tomar: [encima,toma],
      elevar: [toma,encima],
      trasladar: [encima,replegado,medio,alto],
      soltar: [alto,entrega],
      retirar: [entrega,alto],
      volver: [alto,medio,replegado,inicio]
    }[fase];
    const paso = avance*(ruta.length-1);
    const i = Math.min(Math.floor(paso),ruta.length-2);
    const [x,y,z] = ruta[i].map((v,k) => v + (ruta[i+1][k]-v)*(paso-i));
    // Solución en el plano radial con la herramienta vertical, solo para visualización.
    const r = Math.hypot(x,y), h = z + 72 + largoHerramienta - 290;
    const antebrazo = Math.hypot(70,302);
    const coseno = (r*r + h*h - 270**2 - antebrazo**2)/(540*antebrazo);
    const angulo = Math.acos(Math.max(-1,Math.min(1,coseno)));
    const j1 = Math.atan2(-y,-x)/rad;
    const j2 = (Math.atan2(r,h) - Math.atan2(antebrazo*Math.sin(angulo),270+antebrazo*Math.cos(angulo)))/rad;
    const j3 = (angulo - Math.atan2(302,70))/rad;
    return [j1,j2,j3,0,90-j2-j3,j1];
  }

  // Proyección ortográfica de las mallas originales con búfer de profundidad.
  // Se recalcula únicamente si cambia una articulación, la pinza o la escala.
  function prisma(ancho, fondo, alto) {
    const vertices = [], caras = [], normales = [];
    for (let i=0;i<8;i++) {
      vertices.push((i&1 ? 1 : -1)*ancho/2, (i&2 ? 1 : -1)*fondo/2, (i&4 ? 1 : -1)*alto/2);
    }
    const lados = [
      [[0,1,3,2],[0,0,-127]], [[4,5,7,6],[0,0,127]],
      [[0,4,6,2],[-127,0,0]], [[1,5,7,3],[127,0,0]],
      [[0,4,5,1],[0,-127,0]], [[2,6,7,3],[0,127,0]]
    ];
    for (const [[a,b,c,d],n] of lados) {
      caras.push(a,b,c,a,c,d);
      normales.push(...n,...n);
    }
    return {vertices,caras,normales};
  }
  const palma = prisma(80,40,34), dedo = prisma(8,30,48);
  function crearRender() {
    const lienzo = document.createElement('canvas');
    const ctx = lienzo.getContext('2d');
    const buffers = piezas.map(p => new Float32Array(p.vertices.length));
    const prof = new Float32Array(960*960);
    const tinta = ctx.createImageData(960,960);
    let firma, zona;
    function rasterizar(fk, escala, cerrada) {
      const objetos = piezas.map((p,i) => ({...p,...fk.poses[i],puntos:buffers[i],material:i===5?1:0}));
      function herramienta(pieza, desplazamiento) {
        objetos.push({...pieza, rot:fk.herramienta, origen:desplazar(fk.brida,fk.herramienta,desplazamiento),
          puntos:new Float32Array(pieza.vertices.length), material:1});
      }
      herramienta(palma, [0,0,17]);
      for (const signo of [-1,1]) herramienta(dedo,[signo*(cerrada?29:34),0,58]);
      let minX=Infinity,minY=Infinity,maxX=-Infinity,maxY=-Infinity;
      for (const {vertices:v, puntos:p, rot:m, origen:o} of objetos) {
        for(let k=0;k<v.length;k+=3) {
          const x=v[k], y=v[k+1], z=v[k+2];
          const u=o[0]+m[0]*x+m[1]*y+m[2]*z;
          const w=-(o[1]+m[3]*x+m[4]*y+m[5]*z);
          p[k]=u; p[k+1]=w; p[k+2]=o[2]+m[6]*x+m[7]*y+m[8]*z;
          if (u<minX) minX=u;
          if (w<minY) minY=w;
          if (u>maxX) maxX=u;
          if (w>maxY) maxY=w;
        }
      }
      minX-=3; minY-=3;
      const zoom=Math.min(Math.max(escala*2,0.8),953/Math.max(maxX-minX,maxY-minY));
      const ancho=Math.ceil((maxX-minX+3)*zoom), alto=Math.ceil((maxY-minY+3)*zoom);
      prof.fill(-Infinity,0,ancho*alto);
      const pix=tinta.data;
      pix.fill(0,0,960*4*alto);
      for(const {caras:f, puntos:p, normales:n, rot:m, material} of objetos) {
        for(let k=0;k<p.length;k+=3) {
          p[k]=(p[k]-minX)*zoom;
          p[k+1]=(p[k+1]-minY)*zoom;
        }
        for(let k=0;k<f.length;k+=3) {
          const nx=n[k], ny=n[k+1], nz=n[k+2];
          const normalZ=(m[6]*nx+m[7]*ny+m[8]*nz)/127;
          if (normalZ<=0) continue;
          const normalX=(m[0]*nx+m[1]*ny+m[2]*nz)/127;
          const normalY=(m[3]*nx+m[4]*ny+m[5]*nz)/127;
          const sol=Math.max(0,-.43*normalX+.56*normalY+.707*normalZ);
          const gris=material ? 39+59*sol : 111+103*sol+49*normalZ;
          const a=3*f[k], b=3*f[k+1], c=3*f[k+2];
          const ax=p[a], ay=p[a+1], az=p[a+2];
          const bx=p[b]-ax, by=p[b+1]-ay, bz=p[b+2]-az;
          const cx=p[c]-ax, cy=p[c+1]-ay, cz=p[c+2]-az;
          const det=bx*cy-by*cx;
          if(Math.abs(det)<1e-7) continue;
          const l=Math.ceil(Math.min(ax,p[b],p[c])), r=Math.floor(Math.max(ax,p[b],p[c]));
          const t=Math.ceil(Math.min(ay,p[b+1],p[c+1])), d=Math.floor(Math.max(ay,p[b+1],p[c+1]));
          for(let y=t;y<=d;y++) {
            const dy=y-ay;
            for(let x=l;x<=r;x++) {
              const dx=x-ax;
              const u=(dx*cy-dy*cx)/det, v=(dy*bx-dx*by)/det;
              if(u<-.00001 || v<-.00001 || u+v>1.00001) continue;
              const z=az+u*bz+v*cz, idx=y*ancho+x;
              if(z<=prof[idx]) continue;
              prof[idx]=z;
              const j=(y*960+x)*4;
              pix[j]=gris-6; pix[j+1]=gris; pix[j+2]=gris+(material?11:2); pix[j+3]=255;
            }
          }
        }
      }
      // Resalta las aristas entre cuerpos a distintas alturas.
      for(let y=1;y<alto-1;y++) for(let x=1;x<ancho-1;x++) {
        const i=y*ancho+x,z=prof[i];
        if(z===-Infinity)continue;
        const vecino=Math.max(prof[i+1],prof[i-1],prof[i+ancho],prof[i-ancho]);
        if(vecino>z+10) {
          const j=4*(y*960+x);
          for(let c=0;c<3;c++) pix[j+c]*=.70;
        }
      }
      if(lienzo.width!==960) lienzo.width=lienzo.height=960;
      ctx.putImageData(tinta,0,0,0,0,ancho,alto);
      return {x:minX,y:minY,ancho,alto,zoom};
    }
    return function pintar(ctxMesa, ejes, fk, escala, cerrada) {
      const clave=[...ejes,escala,cerrada].join(',');
      if(clave!==firma) {
        zona=rasterizar(fk,escala,cerrada);
        firma=clave;
      }
      const {x,y,ancho,alto,zoom}=zona;
      ctxMesa.save();
      ctxMesa.shadowBlur=16*escala;
      ctxMesa.shadowColor='rgba(14,30,42,.40)';
      ctxMesa.shadowOffsetX=8*escala;
      ctxMesa.shadowOffsetY=12*escala;
      ctxMesa.drawImage(lienzo,0,0,ancho,alto,x,y,ancho/zoom,alto/zoom);
      ctxMesa.restore();
    };
  }
  window.IRB120Planta = {fases, cinematica, porFase, crearRender};
})();
