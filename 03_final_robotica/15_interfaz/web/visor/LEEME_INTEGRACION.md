# Visor de planta para la interfaz de clasificación

La carpeta funciona sin paquetes, conexión a Internet ni compilación. Incluye la vista cenital de la celda y el ABB IRB 120 articulado. El visor recibe datos y dibuja el estado del proceso. La interfaz que lee el PLC, la visión y el robot sigue siendo la fuente de esos datos.

## Probar antes de integrar

Extraé la carpeta completa y abrí `index.html` con Chrome o Firefox. Seleccioná **Caja negra**, **Caja blanca** o **No segura** y pulsá **Iniciar prueba**. La barra de tiempo permite inspeccionar la toma, el traslado, la entrega o la recirculación. Los tiempos de estas pruebas son ilustrativos.

En **No segura**, elegí el resultado de la **Segunda lectura** antes de iniciar. La caja gris espera su primera clasificación. Si la lectura es dudosa, aparece en ámbar con un signo de interrogación. CW transfiere la caja a MC, que pasa por P3 y la posiciona frente a CZ. CZ la devuelve a MB para otra lectura sin una segunda orden de marcha. El ensayo termina en MA para una blanca o en el recipiente del ABB para una negra. El ensayo directo de blanca incluye además el retorno de prueba por CX.

También podés servir la carpeta en Ubuntu desde la terminal abierta dentro de ella.

```bash
python3 -m http.server 8000 --bind 127.0.0.1
```

Abrí [la prueba local](http://127.0.0.1:8000/) o [la vista limpia](http://127.0.0.1:8000/?solo=1&etiquetas=0). Al integrarlo en un iframe se ocultan la cabecera y los controles de prueba automáticamente. El fondo es transparente.

## Integrar en el HMI

Copiá la carpeta como `/visor/` entre los archivos estáticos de la interfaz. Usá una de las opciones siguientes. Si el HMI ya recibe los datos, reutilizá esa conexión y llamá a `actualizar` en cada lectura. El visor nunca envía órdenes de movimiento.

### A. Componente JavaScript

Los tres scripts se cargan en este orden. El contenedor necesita altura. La relación de aspecto recomendada es de 60 a 19. El plano se ajusta sin deformarse al redimensionar la ventana.

```html
<div id="mesa" style="width:100%; aspect-ratio:60/19"></div>
<p id="estadoMesa" role="status">Esperando datos</p>
<script src="/visor/recursos/abb.js"></script>
<script src="/visor/brazo.js"></script>
<script src="/visor/visor.js"></script>
<script>
  const mesa = crearVisorMesa(document.querySelector('#mesa'), {
    etiquetas: true,
    interpolacionMs: 100,
    caducidadMs: 2000,
    alEstado: estado => document.querySelector('#estadoMesa').textContent = estado,
    alError: error => console.warn(error.message)
  });

  // Llamar desde el receptor de datos del HMI con cada instantánea completa.
  function recibirEstado(datos) {
    return mesa.actualizar(datos);
  }
</script>
```

En un componente React o Vue, creá el visor una vez al montar el contenedor y llamá a `mesa.destruir()` al desmontarlo. `mesa.listo` es una promesa que se resuelve después de cargar las imágenes. `mesa.leer()` devuelve una copia de las posiciones representadas. `mesa.etiquetas(false)` oculta los identificadores.

### B. Iframe del mismo origen

Serví el HMI y el visor bajo el mismo protocolo, nombre de host y puerto. El padre debe esperar el mensaje de disponibilidad. El ejemplo conserva la última lectura si llega antes.

```html
<iframe id="vista" title="Planta de clasificación"
  style="display:block;width:100%;aspect-ratio:60/19;border:0"></iframe>
<script>
  const vista = document.getElementById('vista');
  let lista = false;
  let ultimo;
  function enviar(datos) {
    ultimo = datos;
    if (lista) vista.contentWindow.postMessage({tipo:'mesa:estado', datos}, location.origin);
  }
  window.addEventListener('message', e => {
    if (e.source !== vista.contentWindow || e.origin !== location.origin) return;
    if (e.data?.tipo === 'mesa:lista') {
      lista = true;
      if (ultimo) enviar(ultimo);
    }
    if (e.data?.tipo === 'mesa:error') console.warn(e.data.detalle);
  });
  vista.src = '/visor/index.html?etiquetas=1';
  // Invocar enviar(datos) desde la conexión del HMI.
</script>
```

También se aceptan `{tipo:'mesa:reiniciar'}` y `{tipo:'mesa:etiquetas', visible:false}`. Los mensajes entre ventanas requieren HTTP o HTTPS. En un navegador embebido que controle su propia página, abrí `index.html?solo=1` y usá `window.VisorMesa.actualizar(datos)` en el contexto de esa página.

### C. WebSocket de lectura

Si el backend ya publica una instantánea JSON por mensaje de texto, llamá a `mesa.conectar(urlWebSocket)` con la URL del servicio o a `window.VisorMesa.conectar(urlWebSocket)` en la página incluida. La conexión se reintenta cada 1,5 s al cerrarse. `mesa.desconectar()` cancela los reintentos. Para una interfaz HTTPS usá WSS.

La IP y el puerto dependen del backend de su interfaz. Si el puente existente habla TCP con el PLC, la adaptación de TCP a JSON corresponde al backend. Con una conexión ya abierta en el HMI basta la opción A o B.

## Datos que espera el visor

Cada mensaje reemplaza el estado completo. Este ejemplo representa dos cajas y el brazo en reposo.

```json
{
  "seq": 105,
  "motores": {"MA": false, "MB": true, "MC": false},
  "cilindros": {"CX": 0, "CZ": 0, "CW": 0},
  "sensores": {"P1": false, "P2": false, "P3": false, "P4": true, "P5": false, "P6": false},
  "robot": {"fase": "reposo", "avance": 0},
  "cajas": [
    {"id": "A", "color": "negra", "tramo": "MB", "avance": 0.29935},
    {"id": "B", "color": "blanca", "tramo": "MB", "avance": 0.09}
  ]
}
```

- `cajas` es obligatorio. Usá `[]` para dejar la mesa vacía. Cada caja lleva un identificador de texto único que se conserva durante el ciclo. Los estados del campo `color` son `negra`, `blanca`, `desconocida` (pendiente) y `no_segura` (lectura dudosa). El giro opcional `giroDeg` se expresa en grados antihorarios.
- `seq` es un entero creciente opcional. Si se usa, los mensajes repetidos o atrasados se descartan y `actualizar` devuelve `false`. Tras reiniciar el contador del emisor, enviá `mesa:reiniciar` o llamá a `mesa.reiniciar()`. La reconexión WebSocket restablece el contador automáticamente.
- Los motores y sensores usan booleanos. Las carreras de cilindros y el avance de una caja van de 0 a 1. Un cilindro retraído vale 0 y extendido vale 1. Los campos omitidos vuelven a reposo, apagado o cero. Un paquete inválido genera un error antes de sustituir el anterior.
- Publicá instantáneas también en reposo. Con 10 muestras por segundo podés empezar con 100 ms de interpolación. A los 2 s sin datos válidos la imagen se congela y se indica `sin señal`. En el componente, usá `alEstado` para reflejarlo en el HMI. Al volver la señal, la primera posición se aplica directamente.
- El avance de la caja lo aporta el sistema de seguimiento. Las flechas de motor indican sentido y marcha. Su velocidad gráfica es ilustrativa. Si solo hay contactos discretos, estimá el avance con el tiempo de marcha y la velocidad medida de cada tramo, detené el cálculo al parar y corregí la posición en los flancos de los sensores. Una detección de visión o encoder puede alimentar `XY` directamente.

### Tramos y coordenadas

El origen XY es el centro del tablero de las cintas. X crece hacia el ABB, Y hacia el borde superior. Las coordenadas están en milímetros y representan el centro de la caja. En los seis primeros tramos, `avance` interpola linealmente entre ambos extremos.

| Tramo | Posición inicial | Posición final |
|---|---|---|
| MB | (−779, −112) | (1055, −112) |
| CW | (1055, −112) | (1055, 112) |
| MC | (1055, 112) | (120, 112) |
| MA | (120, 112) | (−779, 112) |
| CX | (−779, 112) | (−779, −112) |
| CZ | (204, 112) | (204, −112) |
| XY | `xMm`, `yMm` | Posición explícita |
| PINZA | Sigue el punto de agarre del robot | Una caja a la vez |
| DEPOSITO | Centro del recipiente abierto | Se mantiene allí mientras siga en `cajas` |

Para una transferencia, enviá el mismo avance al cilindro y a la caja. Al retraer el vástago, mantené la caja en la vía de destino. Si se necesita recirculación por CZ, la salida está en MB con avance 0,536. Los centros de los sensores del modelo son P1, P2 y P3 en X = −669, −270 y 400 sobre Y = 112 y P4, P5 y P6 en X = −230, 398 y 840 sobre Y = −112.

### Lectura no segura en el HMI

Cuando el PLC confirme Resultado 3 o Ruta 3, representá la caja con `color: "no_segura"`. También se admiten `"nosafe"` y `"no segura"`. Mantené su identificador al pasar por CW, MC, CZ y MB. La secuencia de referencia es 21 → 31 → 32 → 40 → 41 → 50 → 51 → 10. La cuenta de recirculaciones aumenta al finalizar 51. En el visor integrado, el HMI envía cada posición y el resultado efectivo de cada nueva lectura, incluidas las recirculaciones repetidas.

Ejemplo a media carrera de CZ

```json
{"cajas":[{"id":"A","color":"no_segura","tramo":"CZ","avance":0.5}],"cilindros":{"CZ":0.5}}
```

En el modelo, la entrada a CZ desde MC corresponde a `avance = 851/935` y la salida a MB a `avance = 983/1834`.

### Brazo y entrega de la caja negra

**Con telemetría articular**, enviá `robot: {ejesDeg: [j1, j2, j3, j4, j5, j6]}` en grados y en el orden del modelo ABB. Esta opción tiene prioridad sobre las fases. La base ya está girada 180°. El punto de agarre por defecto se sitúa a 60 mm sobre el eje Z local de la brida. Ajustá `tcpMm: [x, y, z]` en las opciones del componente a la herramienta instalada. La lectura `tcpMm` de `leer()` usa XY del tablero y Z desde la base del ABB.

**Con etapas del proceso**, enviá `robot: {fase: 'trasladar', avance: 0.5}`. La trayectoria es ilustrativa. Cada fase requiere un avance de 0 a 1 que debe proporcionar el HMI. Las etapas que cambian la ubicación de la caja se coordinan del siguiente modo.

| Etapa del ABB | Tramo de la caja |
|---|---|
| `reposo` | MB mientras avanza |
| `aproximar`, `tomar` | MB con avance 1 |
| `elevar`, `trasladar`, `soltar` | PINZA desde la confirmación del agarre |
| `retirar`, `volver`, `reposo` | DEPOSITO desde la confirmación de liberación |

La caja queda visible encima del dibujo de la pinza y del pórtico para que pueda seguirse desde planta. Si se conocen varias posiciones dentro del recipiente, usá XY para las piezas descargadas. `DEPOSITO` las proyecta en el mismo punto.

## Ajustes hechos a partir de la foto

- Los dos motorreductores izquierdos MA y MB se desplazaron 130 mm hacia la izquierda, de X = −825 a −955 mm. La posición de CX se conserva en X = −779 mm. La distancia horizontal representada entre las envolventes de los motores y el soporte de CX es de 65 mm.
- Se reemplazó la placa de descarga anterior por un recipiente abierto junto al borde superior izquierdo del marco del ABB. Su tamaño provisional es de 290 × 150 mm en planta. Podés ajustar `deposito: {xMm: 1467.5, yMm: 475, anchoMm: 290, fondoMm: 150}` al crear el visor. La animación por fases usa el mismo centro.
- La caja tiene una huella de 50 × 50 mm y se tomó una altura de 85 mm para la animación. La posición del recipiente, el TCP y la trayectoria requieren contraste con el montaje físico.
- La mesa fija es una proyección ortográfica del modelo revisado. Las seis mallas del brazo se proyectan al cambiar los ejes. Los vástagos, las cajas y los indicadores se dibujan con cada actualización. El archivo `ensayo.js` contiene las pruebas de clasificación y recirculación.
