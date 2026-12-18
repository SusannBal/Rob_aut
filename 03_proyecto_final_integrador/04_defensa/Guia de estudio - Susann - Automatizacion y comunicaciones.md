# Guía de estudio · Automatización y comunicaciones

**PFI IMT-342 Robótica · UCB Tarija · Susann Baldiviezo Castellanos · diapositivas 1 a 6**

La guía va de lo más básico a lo más específico. Cada capítulo explica primero el concepto general y el resultado que lo sostiene. Después, en el bloque **En nuestro proyecto**, cuenta cómo lo usamos, con los números reales del 14 al 16 de diciembre. Al final hay un guion por diapositiva, preguntas probables del docente con su respuesta y una tabla de cifras.

| Diapositiva | Capítulos que la sostienen |
|---|---|
| 1 · Portada | 9 (visión general) |
| 2 · El reto | 1, 9 |
| 3 · Arquitectura | 3, 4 |
| 4 · Automatización (máquina de estados) | 1, 2, 7 |
| 5 · Enlace PLC ↔ PC | 4, 5, 6 |
| 6 · Un ciclo, mensaje por mensaje | 7, 8 |

---

## Parte I · Fundamentos

### 1. El PLC y su ciclo de exploración

Un PLC (controlador lógico programable) ejecuta su programa en un bucle sin fin llamado **ciclo de exploración** (*scan*):

1. lee todas las entradas y guarda una "foto" de ellas;
2. ejecuta el programa completo con esa foto;
3. escribe todas las salidas a la vez;
4. atiende comunicaciones y diagnósticos, y vuelve a empezar.

**Consecuencia importante.** Una señal que dura menos que un ciclo puede no verse nunca. Lo que pasa entre dos lecturas no existe para el programa. Por eso las señales entre equipos se **mantienen** hasta que el otro lado acusa recibo, en lugar de mandarse como pulsos cortos.

**Salidas a relé y fallo seguro.** En un sistema bien diseñado, "sin energía" es el estado seguro: si se corta la alimentación o la comunicación, todo vuelve a reposo.

> **En nuestro proyecto**
> - PLC Siemens S7-1200, CPU 1212C AC/DC/Relé: 8 entradas digitales y 6 salidas a relé, de las cuales 3 son las cintas (MA, MB, MC).
> - El enunciado dice que los módulos de ampliación montados no se usan.
> - Todas las señales hacia la PC se mantienen hasta el acuse (capítulo 7).
> - Ante un fallo del enlace, el PLC pone en FALSE todas las señales del robot: ese es su estado seguro.

### 2. Máquinas de estados y GRAFCET

Una **máquina de estados finita** tiene un conjunto de estados, uno activo en cada momento, y **transiciones** que se disparan cuando se cumple una condición.

El **GRAFCET** (norma IEC 60848) es la forma gráfica estándar de describir automatismos secuenciales:

- **etapas** (cuadros): pueden estar activas o inactivas; cada una tiene sus acciones asociadas;
- **transiciones** (rayas): cada una tiene una **receptividad**, que es la condición para pasarla.

**Reglas de evolución del GRAFCET**

1. **Situación inicial:** las etapas iniciales arrancan activas.
2. **Franqueamiento:** una transición se franquea si todas sus etapas anteriores están activas y su receptividad es verdadera.
3. Al franquear, se desactivan las etapas anteriores y se activan las siguientes, en simultáneo.

En una secuencia simple (sin divergencias en Y), hay exactamente una etapa activa en todo momento. Eso hace que el comportamiento sea predecible y verificable.

**Por qué una máquina de estados y no un montón de `if`.** En cada momento se sabe en qué fase está el sistema y qué eventos son válidos. Un evento inesperado no se interpreta a medias: se ignora o lleva a un estado de falla explícito.

> **En nuestro proyecto**
> - El servidor de la PC sigue esta máquina de estados, espejo del GRAFCET del PLC:
>
> `idle → leyendo → publicado → limpiando → retirando → hecho`, más `falla_robot`.
>
> | Estado | Qué significa |
> |---|---|
> | idle | esperando caja |
> | leyendo | el PLC subió *CajaEnLectura*; la PC junta votos |
> | publicado | la PC mantiene un bit de resultado |
> | limpiando | llegó *ResultadoRecibido*; la PC baja el resultado |
> | retirando | solo si es negra: el brazo trabaja y *FueraDeZona* = 0 |
> | hecho | la PC sube *RetiroCompleto* y *FueraDeZona* = 1 |
> | falla_robot | rechazo del robot, enlace caído o emergencia |
>
> - De `falla_robot` **solo se sale con una orden explícita de rearme**, porque el brazo puede haber quedado a mitad de camino.

### 3. Redes IP: direcciones, máscaras y puertos

- **Dirección IPv4:** cuatro números de 0 a 255, por ejemplo `192.168.125.30`.
- **Máscara `/24` (255.255.255.0):** los tres primeros números son la red y el último identifica al equipo. Una red /24 tiene 256 direcciones, de las que 254 sirven para equipos (se reservan la de red, `.0`, y la de difusión, `.255`).
- **Regla clave:** dos equipos se hablan directamente solo si están en la misma subred. Si no, hace falta un router.
- **Puerto:** un número de 0 a 65 535 que identifica a qué programa va un mensaje dentro del equipo. La combinación IP + puerto es un **socket**.

> **En nuestro proyecto**
>
> | Equipo | Dirección |
> |---|---|
> | IRC5 (puerto SERVICE) | 192.168.125.1 |
> | PLC S7-1200 | 192.168.125.30 |
> | PC Ubuntu | 192.168.125.50 |
> | PC Windows (RobotStudio) | 192.168.125.60 |
>
> - Todo vive en la red única `192.168.125.0/24`.
> - El puerto SERVICE del IRC5 viene de fábrica en 192.168.125.1, por eso elegimos esa subred para todos.
> - El enlace PLC–PC usa el **puerto 2000**.

### 4. TCP: conexión, flujo de bytes y por qué hay que "enmarcar"

El modelo TCP/IP tiene capas: enlace (Ethernet), red (IP), transporte (TCP o UDP) y aplicación (nuestro protocolo).

| | TCP | UDP |
|---|---|---|
| Conexión | sí, se establece antes de hablar | no |
| Entrega | garantizada y en orden, con reintentos | puede perderse o desordenarse |
| Unidad | **flujo de bytes**, sin límites de mensaje | datagramas independientes |

**Establecimiento de una conexión TCP: el saludo de tres vías.** El cliente envía SYN, el servidor responde SYN-ACK y el cliente confirma con ACK. Recién ahí fluyen datos. El **servidor** escucha en un puerto; el **cliente** inicia la conexión.

**Consecuencia del flujo de bytes.** TCP no conserva los límites de los mensajes: dos envíos de 4 bytes pueden llegar juntos como 8, o partidos en 3 + 5. La aplicación tiene que **enmarcar** (*framing*), es decir, decidir dónde empieza y termina cada mensaje. Las formas habituales son longitud fija, una cabecera conocida o un campo de longitud.

> **En nuestro proyecto**
> - El **PLC es el cliente** y la PC el servidor en el puerto 2000. Si la conexión cae, el PLC reintenta cada 2 s.
> - El enmarcado combina **longitud fija** (siempre 4 bytes) con una **cabecera** (`0x5A`). Si el receptor se desincroniza, busca el siguiente `0x5A` cuya suma cuadre.
> - En el PLC se usan los bloques de comunicación abierta (Open User Communication) dentro de `FB_Comm_PC`:
>
> | Bloque | Función |
> |---|---|
> | `TCON` | abre la conexión |
> | `TSEND` | envía |
> | `TRCV` | recibe |
> | `TDISCON` | cierra |

### 5. Detección de errores: suma XOR

La operación XOR (⊕) da 1 cuando los dos bits son distintos. Es asociativa y conmutativa, y cumple $a \oplus a = 0$.

Una **suma de control XOR** es el XOR de todos los bytes del mensaje. El receptor recalcula y compara.

> **Propiedades (paridad por columna de bits).** La suma XOR equivale a calcular la paridad de cada una de las 8 posiciones de bit por separado. Por eso:
> - **detecta siempre cualquier error de un solo bit**, y en general cualquier número impar de bits cambiados en una misma posición;
> - **no detecta** dos errores en la misma posición de bit en bytes distintos (se cancelan);
> - un CRC detecta más patrones, pero en un enlace TCP sobre Ethernet, que ya tiene su propio CRC, el XOR basta para descubrir errores de programación o de sincronización.

**Ejemplo:** con `seq = 0x07` y `bits = 0x05`,
$$\text{chk} = 0x5A \oplus 0x07 \oplus 0x05 = 0x5A \oplus 0x02 = 0x58.$$
Si en tránsito un bit de `bits` cambia (`0x05 → 0x04`), el receptor calcula $0x5A \oplus 0x07 \oplus 0x04 = 0x59 \neq 0x58$ y descarta la trama.

> **En nuestro proyecto**
>
> | Byte | Contenido |
> |---|---|
> | 0 | `0x5A`, cabecera |
> | 1 | `seq`, contador que avanza en cada trama (detecta tramas repetidas o congeladas) |
> | 2 | `bits`, las 6 señales |
> | 3 | `0x5A ⊕ seq ⊕ bits` |

### 6. Latido y vigilancia (watchdog)

Un **latido** (*heartbeat*) es un mensaje que se envía periódicamente aunque no haya nada nuevo. Si deja de llegar, el otro lado sabe que algo falló: cable, programa colgado o equipo apagado. Un **watchdog** es el temporizador que se reinicia con cada latido y dispara una acción segura si vence.

**El compromiso del umbral.** Con un umbral corto se detecta rápido, pero hay más falsas alarmas si los mensajes llegan con huecos. Con un umbral largo hay menos falsas alarmas, pero se tarda más en reaccionar. La regla práctica es que **el umbral debe superar el mayor hueco normal medido**.

> **En nuestro proyecto**
> - La misma trama de datos es el latido: se envía cada 100 ms, cambie o no un bit.
> - **El PLC vigila:** a los 500 ms sin trama válida, o con 3 sumas malas, ejecuta `TDISCON` y pone en FALSE todas las señales hacia el robot.
> - **La PC vigila con 2 s.** En la sesión real, el PLC envió una **mediana de 8,3 tramas/s**, pero en ráfagas, con **huecos de hasta 1,15 s**. Con 0,5 s habríamos tenido caídas falsas en plena operación.
> - Si la PC deja de recibir, baja *Listo* y no inicia ningún movimiento; si pasa durante un retiro, declara falla.
> - Desde la falla de las 15:21, el servidor imprime estadísticas de tramas cada 10 s para distinguir la causa.

### 7. Apretón de manos (handshake) con acuse

Para que dos sistemas que no comparten reloj se pongan de acuerdo, se usa un protocolo de **solicitud y acuse**:

1. A sube una señal y **la mantiene**;
2. B la ve, actúa y sube su acuse;
3. A ve el acuse y baja su señal;
4. B ve que A bajó y baja su acuse.

Como cada lado mantiene su señal hasta ver la respuesta, no importa que los ciclos de exploración y los periodos de envío sean distintos: **nada se pierde por tiempo**. Es el mismo principio que el "acuse de recibo" de TCP, aplicado a la lógica del proceso.

> **En nuestro proyecto**
>
> | Bit | PLC → PC | PC → PLC |
> |---|---|---|
> | 0 | CajaEnLectura | Listo (PC y brazo disponibles) |
> | 1 | ModoCiclico | ResNegro |
> | 2 | ResultadoRecibido (acuse) | ResBlanco |
> | 3 | Emergencia | ResNoSeguro |
> | 4 | — | RetiroCompleto |
> | 5 | — | FueraDeZona (cintas libres) |
>
> **Reglas:**
> - La PC publica **un solo** bit de resultado y lo mantiene hasta *ResultadoRecibido*. Si llegaran dos bits a la vez, el PLC lo trata como NO SEGURO.
> - **Enclavamiento:** con *FueraDeZona* = 0, el PLC **no mueve las cintas**, porque el brazo está dentro.

### 8. Secuencia de un ciclo con caja negra

1. El PLC detiene la caja y sube **CajaEnLectura = 1**.
2. La PC espera 0,5 s, vota durante la ventana y publica **ResNegro = 1**. Entre 1 y 2 s medidos, en 41 lecturas.
3. El PLC acusa con **ResultadoRecibido = 1**.
4. La PC baja el resultado y pone **FueraDeZona = 0**.
5. La PC habla con el robot por RWS (parte de Benjamín) y el brazo hace aproximación, bajada, pinza, traslado y vuelta.
6. La PC sube **RetiroCompleto = 1** y **FueraDeZona = 1**.
7. El PLC baja **CajaEnLectura** y las cintas reanudan.

Durante todo el ciclo las tramas siguen saliendo cada 100 ms; arriba solo se listan los **cambios** de bits.

### 9. Por qué la PC hace de puente: decisiones de integración

**¿Por qué no PROFINET directo PLC–robot?** El IRC5 de la celda no tiene la opción PROFINET, y el control externo de movimiento (EGM) nunca llegó a conectar. La PC ya es donde está la visión, así que es el puente natural, y se conservan las diez señales del enunciado y su handshake.

**¿Por qué TCP propio y no PUT/GET con Snap7?**
- Con PUT/GET la PC escribiría directamente en la memoria del PLC. Para eso hay que **habilitar en la CPU el acceso PUT/GET de interlocutores remotos**, lo que baja su protección, y los bloques de datos no pueden tener acceso optimizado.
- Con TCP propio, el **handshake vive en el programa del PLC**, que decide qué acepta y cuándo.
- El latido detecta la caída sin mensajes extra.

---

## Parte II · Tu exposición

### Guion por diapositiva

- **1 · Portada.** Qué hace la celda: la cámara decide, el PLC desvía, el robot retira las negras **sin coordenadas grabadas**. Presentas a los cuatro y sus temas. Todo sale de registros reales del 14 al 16-dic.
- **2 · El reto.**
  - La caja llega con posición y giro distintos cada vez.
  - Tapa de 52 mm y punto de 4 mm del color opuesto.
  - NEGRO → retiro; BLANCO → sigue; NO SEGURO → no se toca.
  - Cuatro disciplinas: ver, decidir, mover y unir.
- **3 · Arquitectura.**
  - Tres controladores en una red /24.
  - La PC (.50) recibe las cámaras por USB, habla con el PLC (.30) por TCP 2000 y con el IRC5 (.1) por RWS.
  - No hay PROFINET en el IRC5 y EGM no enlazó. Windows (.60) solo se usa para RobotStudio.
- **4 · Automatización.**
  - Máquina de estados espejo del GRAFCET: qué hace cada estado.
  - Quién hace qué: PLC, PC, PLC.
  - `falla_robot` congela todo hasta un rearme humano: "preferimos detenernos que reintentar a ciegas".
- **5 · Enlace PLC ↔ PC.**
  - Los 4 bytes, el XOR, el PLC como cliente con TCON, TSEND y TRCV.
  - La trama también es el latido.
  - Vigilancia de 500 ms en el PLC y de 2 s en la PC, porque se midieron huecos de 1,15 s.
  - Tabla de bits.
- **6 · Un ciclo.**
  - Recorres la secuencia.
  - Por qué TCP y no PUT/GET: no abrir la protección de la CPU.
  - Las reglas: un solo bit de resultado y FueraDeZona como enclavamiento.
  - Pasas a Alejandro.

### Preguntas probables del docente

**¿Por qué TCP y no UDP?**
UDP no garantiza entrega ni orden. Con TCP la conexión existe o no existe, el PLC sabe cuándo se cayó (estado de `TCON`) y se reconecta. La latencia de TCP en una red local es despreciable frente a los 100 ms del periodo.

**Si TCP ya garantiza la entrega, ¿para qué el checksum y la cabecera?**
TCP es un flujo de bytes: la cabecera y la longitud fija son el **enmarcado** que permite separar mensajes y resincronizar. El checksum detecta errores de nuestro lado, como un desfase de lectura o un buffer mal armado, que TCP no puede ver porque para él son bytes válidos.

**¿Qué detecta y qué no detecta el XOR?**
Detecta cualquier error de un bit y cualquier número impar de errores en una misma posición de bit. No detecta dos errores en la misma posición de bit en bytes distintos.

**¿Por qué 2 s en la PC y no 500 ms?**
Porque medimos ráfagas con huecos de hasta 1,15 s. El umbral debe superar el mayor hueco normal; si no, aparecen caídas falsas en plena operación.

**¿Qué pasa si se corta el cable en medio de un retiro?**
El PLC, a los 500 ms sin trama, cierra la conexión y pone en FALSE todo lo del robot. La PC, al dejar de recibir, declara `falla_robot` y no envía más órdenes. El brazo termina la orden articular en curso, porque **no hay watchdog en RAPID** (pendiente del Pliego). La seta cableada es la parada de seguridad.

**¿Por qué el PLC es el cliente y no el servidor?**
Así el PLC controla cuándo conectarse y reintentar (cada 2 s). Además, si la PC se reinicia, el PLC vuelve a conectar solo, sin que la PC tenga que saber nada del PLC.

**¿Por qué no PUT/GET?**
Exige habilitar el acceso PUT/GET en la protección de la CPU y que la PC escriba en la memoria del PLC. Con TCP propio, la lógica de aceptación queda en el PLC.

**¿Qué es FueraDeZona y por qué existe?**
Es un enclavamiento. Mientras el brazo está en la zona de la cinta, la PC lo pone en 0 y el PLC no puede mover las cintas. Evita que una cinta arrastre la caja que el brazo está agarrando.

**¿Qué pasa si llegan ResNegro y ResBlanco a la vez?**
El PLC lo trata como NO SEGURO y la caja recircula. La PC está programada para publicar uno solo, así que eso solo podría pasar por un error.

**¿Por qué se mantienen las señales en lugar de mandar pulsos?**
Porque el PLC trabaja por ciclos de exploración: un pulso más corto que un ciclo puede perderse. Con señal mantenida y acuse no importa la diferencia de tiempos.

### Cifras clave

| Dato | Valor |
|---|---|
| PLC | S7-1200 CPU 1212C AC/DC/Relé, 8 DI / 6 DO a relé |
| Red | 192.168.125.0/24 · IRC5 .1 · PLC .30 · PC .50 · Windows .60 |
| Puerto del enlace | TCP 2000; PLC cliente, reintento cada 2 s |
| Trama | 4 bytes: `0x5A`, `seq`, `bits`, `0x5A⊕seq⊕bits`, cada 100 ms |
| Vigilancia PLC | 500 ms o 3 sumas malas → TDISCON y señales del robot en FALSE |
| Vigilancia PC | 2 s; mediana de 8,3 tramas/s, huecos de hasta 1,15 s |
| Señales | 4 del PLC y 6 de la PC (10, las del enunciado) |
| Latencia de lectura | 1–2 s (0,5 s de espera + ventana de votos), 41 lecturas |
| Estados | idle, leyendo, publicado, limpiando, retirando, hecho, falla_robot |
