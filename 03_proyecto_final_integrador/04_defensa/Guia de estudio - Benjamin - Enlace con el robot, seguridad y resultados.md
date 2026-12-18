# Guía de estudio · Enlace con el robot, seguridad y resultados

**PFI IMT-342 Robótica · UCB Tarija · Benjamín Soruco Guzmán · diapositivas 19 a 24**

La guía va de lo más básico a lo más específico. Cada capítulo explica el concepto, el resultado que lo sostiene y, en **En nuestro proyecto**, cómo lo usamos, con los números reales del 16 de diciembre. Al final hay un guion, preguntas probables del docente y una tabla de cifras.

| Diapositiva | Capítulos que la sostienen |
|---|---|
| 19 · Enlace PC ↔ robot (RWS) | 1, 2, 3 |
| 20 · Seguridad | 4, 5 |
| 21 · Ciclos reales | 6, 7 |
| 22 · Fallas y correcciones | 8 |
| 23 · Indicadores del Pliego | 7, 9 |
| 24 · Conclusiones | todos |

---

## Parte I · Fundamentos

### 1. HTTP y servicios REST

**HTTP** es un protocolo de **pedido y respuesta** sobre TCP: el cliente pide y el servidor responde. Cada pedido tiene un **método**, una **ruta** y, opcionalmente, un cuerpo:

| Método | Uso típico |
|---|---|
| GET | leer un recurso, sin cambiar nada |
| POST | enviar datos o ejecutar una acción |

La respuesta trae un **código de estado**:

| Código | Significado |
|---|---|
| 200 / 204 | correcto (204: sin contenido) |
| 401 | falta autenticarse |
| 403 | autenticado, pero sin permiso para esa acción |
| 404 | no existe |

Un servicio **REST** expone cada cosa (una variable, una señal) como un **recurso con su propia ruta**, que se lee con GET y se cambia con POST.

**HTTP no tiene estado.** Cada pedido es independiente: el servidor no "recuerda" el anterior. Por eso, si hace falta orden o confirmación, se agregan en la aplicación (capítulo 3).

### 2. Autenticación digest

En la autenticación **básica**, la contraseña viaja casi en claro (solo codificada en Base64). En la **digest**:

1. el servidor responde **401** con un número aleatorio de un solo uso (*nonce*);
2. el cliente calcula un resumen criptográfico (hash) que combina usuario, contraseña, nonce y pedido: $HA_1=H(\text{usuario}:\text{dominio}:\text{clave})$, $HA_2=H(\text{método}:\text{ruta})$ y $\text{respuesta}=H(HA_1:\text{nonce}:\dots:HA_2)$;
3. el servidor hace la misma cuenta y compara.

**La contraseña nunca viaja**, y una respuesta capturada no sirve para otro nonce.

### 3. RAPID y el protocolo de órdenes con contador

**RAPID** es el lenguaje del controlador ABB IRC5. Conceptos que usamos:

- **Módulo:** archivo de código cargado en el controlador.
- **Variable `PERS` (persistente):** conserva su valor aunque se detenga el programa, es global y se puede leer y escribir desde fuera por RWS. Es el "buzón" entre la PC y el robot.
- **`MoveAbsJ`:** movimiento a una posición articular absoluta.
  - **`\T`** impone la duración del movimiento.
  - **`fine`:** el robot se detiene exactamente en el punto.
  - **`z1`:** pasa a 1 mm del punto sin detenerse (movimiento continuo).
- **Bucle de sondeo (*polling*):** el programa revisa periódicamente si hay algo nuevo.

**Protocolo con números de secuencia.** Para mandar órdenes por un canal sin estado:

1. la PC escribe la orden y **luego** incrementa su contador `vvPcSeq`;
2. el robot ejecuta solo si `vvPcSeq ≠ vvRbSeq` (hay una orden nueva);
3. el robot copia el contador en `vvRbSeq` y reporta un código.

Así **cada orden se ejecuta una sola vez** (idempotencia): leer dos veces la misma orden no la repite.

> **En nuestro proyecto**
> - Variables `PERS` del módulo `VevasServidor` (archivo `VEVAS_RWS.mod`):
>
> | Variable | Escribe | Significado |
> |---|---|---|
> | `vvPcTarget` | PC | objetivo articular (6 juntas) |
> | `vvPcSeq` | PC | número de orden |
> | `vvPcZona` | PC | fine / z1 |
> | `vvPcVel` | PC | escala f de 0,1 a 1 |
> | `vvRbSeq` | RAPID | última orden atendida |
> | `vvRbCodigo` | RAPID | 1 moviendo · 3 punto de paso · 2 llegó · negativo = rechazo |
>
> - El bucle RAPID revisa cada **20 ms**.
> - **Órdenes viejas descartadas:** al arrancar, el RAPID hace `vvRbSeq := vvPcSeq`. Una orden escrita antes de dar PLAY nunca se ejecuta.
> - HTTP con **digest** al IRC5 (192.168.125.1).
> - La pinza también va por RWS: `POST …/iosystem/signals/DeviceNet/d652/DO7?action=set`, con lectura de verificación después.
> - Vimos un **403** real al intentar fijar la velocidad con el robot en manual: el controlador solo acepta esas escrituras en AUTO.
>
> **¿Por qué RWS?** El IRC5 no tiene PROFINET y EGM nunca enlazó. RWS viene con RobotWare y deja el **control del movimiento en el controlador**: la PC dice adónde ir y el IRC5 decide cómo, con sus propios límites y frenos.

### 4. Seguridad en robótica industrial

**Normas de referencia**
- **ISO 10218-1**: requisitos de seguridad del robot industrial.
- **IEC 60204-1**: equipo eléctrico de máquinas y categorías de parada.

**Categorías de parada (IEC 60204-1)**

| Categoría | Qué hace |
|---|---|
| 0 | corta la potencia de inmediato (parada no controlada) |
| 1 | frena de forma controlada y luego corta la potencia |
| 2 | frena de forma controlada y mantiene la potencia |

**Modos del robot ABB**
- **Manual (reducido):** velocidad de la herramienta limitada a 250 mm/s; se usa para enseñar, con el dispositivo de habilitación.
- **Automático:** velocidad programada; nadie debe estar dentro del área.

**Principios de diseño**
- **Fallo seguro:** ante una falla, el sistema queda en el estado menos peligroso.
- **Defensa en profundidad:** varias barreras independientes, para que si una falla quede otra.
- **La parada de emergencia** (la seta) es **cableada**, no depende del software.

### 5. Huellas criptográficas (SHA-256)

Una **función hash** convierte cualquier archivo en una huella de tamaño fijo; SHA-256 da 256 bits (64 caracteres hexadecimales). Propiedades:

- **determinista:** el mismo archivo da siempre la misma huella;
- **efecto avalancha:** cambiar un solo bit cambia la huella por completo;
- **resistencia a colisiones:** en la práctica es imposible encontrar dos archivos distintos con la misma huella.

Por eso la huella sirve para comprobar que **el archivo probado es el mismo que se está ejecutando**.

> **En nuestro proyecto: cinco condiciones el mismo día**
> 1. **GO del día** firmado por el docente: lista de verificación de 11 puntos y tope de velocidad (50 % el 16-dic).
> 2. **Evidencia C02** ligada a la **huella SHA-256 del módulo instalado**: si alguien cambia una línea del RAPID, la huella cambia y la evidencia deja de valer.
> 3. Selector en **AUTO**.
> 4. **Docente presente.**
> 5. Una persona con la **mano en la seta**.
>
> **Defensas de software antes de mover:**
> - el plan entero se valida contra límites y saltos antes de enviar nada;
> - sin solución de IK → NO SEGURO y la caja recircula (dos veces el 16-dic, con la caja en u ≈ 297–300 px);
> - la cámara 2 aborta el retiro si la caja desaparece;
> - cualquier falla → `falla_robot`, con rearme manual;
> - la velocidad se subió por escalones (15, 20 y 25 %), validando cada uno con ciclos completos;
> - pausas de 3 s y 2 s para que la persona de la seta vea cada fase.
>
> **Lo que falta, dicho claro.** No hay **watchdog en RAPID**: si la PC calla más de 500 ms, el robot termina la orden en curso en lugar de detenerse. La latencia de parada inferior a 15 ms no se midió. La seta cableada es la única parada de seguridad.

### 6. Ajuste de un modelo a datos: linealizar y mínimos cuadrados

El tiempo de un ciclo tiene una parte fija (pausas, pinza, comunicaciones) y una parte de movimiento, inversamente proporcional a la velocidad:
$$t(v)=a+\frac{b}{v}.$$
No es lineal en $v$, pero sí en $x=1/v$: $t=a+b\,x$. Se ajusta una recta por **mínimos cuadrados**, eligiendo $a$ y $b$ que minimizan $\sum(t_i-a-bx_i)^2$.

**Coeficiente de determinación:**
$$R^2=1-\frac{\sum(t_i-\hat t_i)^2}{\sum(t_i-\bar t)^2}.$$
Es la fracción de la variación de los datos que explica el modelo: 1 es un ajuste perfecto y 0 es no explicar nada.

**Interpolar frente a extrapolar.** Predecir dentro del rango medido es confiable. Fuera de él (por ejemplo, al 50 % cuando se midió entre 15 y 25 %) es una estimación que hay que confirmar.

> **En nuestro proyecto: ciclos reales del 16-dic (lectura NEGRO → retiro OK)**
>
> | Hora | v | Caja [px] | (Δx; Δy) mm | t medido | t del ajuste |
> |---|---|---|---|---|---|
> | 15:34 | 20 % | (309, 244) | (17,2; 0,5) | 35 s | 34,1 s |
> | 16:22 | 15 % | (304, 231) | (17,8; −5,5) | 42 s | 42,1 s |
> | 16:24 | 15 % | (303, 232) | (18,5; −5,1) | 42 s | 42,1 s |
> | 16:28 | 25 % | (307, 232) | (16,4; −5,1) | 29 s | 29,2 s |
> | 16:31 | 25 % | (304, 231) | (17,8; −5,5) | 29 s | 29,2 s |
>
> $$t_{\text{ciclo}}(v)=9{,}9+\frac{483}{v}\ \text{s},\qquad R^2=0{,}994.$$
>
> - **Parte fija, 9,9 s:** 5 s de pausas deliberadas; el resto es pinza y acuses por RWS.
> - **Al 50 % (extrapolado):** $9{,}9+483/50\approx19{,}6$ s.
> - Cada caja estuvo en un píxel distinto y el robot se desplazó lo que la cámara indicó: **no hay coordenadas grabadas**.

### 7. Cuántos ensayos hacen falta: la regla de tres

Con pocos ensayos, una tasa de éxito "perfecta" dice poco.

> **Regla de tres (intervalo de confianza del 95 %).** Si en $n$ ensayos independientes hubo **cero fallas**, la tasa real de fallas es, con 95 % de confianza, menor que aproximadamente $3/n$.

| Ensayos sin falla | Cota superior de fallas (95 %) |
|---|---|
| 5 | 60 % |
| 10 | 30 % |
| 30 | 10 % |

**Interpretación honesta.** Nuestro 5/5 tras las correcciones es un buen resultado, pero estadísticamente todavía es compatible con tasas de falla altas. Por eso el Pliego pide 10 ciclos seguidos (KPI-3) y por eso lo marcamos como **parcial**. Incluso 10/10 solo acota las fallas por debajo de ~30 % con 95 % de confianza: para afirmar "> 90 %" con rigor harían falta unos 30 ciclos sin fallas.

### 8. Análisis de fallas

El método que seguimos para cada falla:

1. **Qué pasó**, según los registros;
2. **por qué**: la causa raíz, o lo que no se puede saber con los datos disponibles;
3. **qué se cambió**;
4. **cómo se verificó** el cambio.

> **En nuestro proyecto**
>
> **15:21, al 20 %, ruta directa, bajada de 35 mm.**
> - Ya en la pose de soltar, el PLC marcó emergencia o el enlace cayó.
> - El servidor declaró `falla_robot` y el brazo quedó detenido con la caja agarrada; hubo que rearmar a mano.
> - Con ese registro no se puede distinguir cuál de las dos causas fue.
> - **Cambio:** el servidor imprime estadísticas de tramas cada 10 s.
>
> **15:27, al 20 %.**
> - Caja en u = (300, 238), a 21 mm de la referencia.
> - El Newton sin amortiguar divergió a **q₂ = 15 404°**, y el plan se rechazó por límites **antes de enviarse**: el robot no se movió.
> - **Cambio:** Levenberg–Marquardt y prueba de viabilidad que convierte "inalcanzable" en NO SEGURO.
>
> **Calibración (16-dic).**
> - La pinza quedaba unos 2 cm al costado del punto: la calibración de q₁ y q₂ había cambiado respecto de la enseñanza.
> - **Cambio:** poses corregidas en **J1 +2,01°** y **J2 +0,80°**, más **+2,3°** en J1 para las dos poses sobre la caja.
>
> **Resultado:** 7 intentos, 5 "retiro OK"; tras las correcciones, **5 de 5**. Dos cajas fuera de alcance recircularon como NO SEGURO en lugar de dejar el brazo a mitad de camino.
>
> **Idea para remarcar:** en los tres casos el sistema **se detuvo seguro**. Ningún error terminó en un movimiento inesperado.

### 9. Indicadores del Pliego y qué falta para 8 s

> **En nuestro proyecto**
>
> | Requisito | Medido | Estado |
> |---|---|---|
> | Sin coordenadas fijas | recojo desplazado por la cámara, 5/5 | Verificado |
> | Autoenfoque apagado | foco manual y exposición fija (45) | Verificado |
> | Módulo RAPID y máquina de estados | `VEVAS_RWS.mod` y servidor con estados | Verificado |
> | KPI-3: > 90 % en 10 | 5/5 tras correcciones (5/7 en total) | Parcial |
> | Pieper propio | coincide con la IK usada a 10⁻¹³° | Parcial |
> | DLT + SVD propia | implementada; generaliza peor que el afín | Parcial |
> | KPI-2: ciclo < 8 s | 29 s al 25 %; 19,6 s al 50 % (modelo) | No cumple |
> | ROS | se usó RWS directo y TCP | No cumple |
> | KPI-1: ΔE < 1,5 mm | sin Vernier; modelo con 3,1 mm dejando una fuera | No ejecutado |
> | KPI-4: parada < 15 ms | watchdog RAPID no implementado | No ejecutado |
> | camera_info.yaml, RMSE < 0,5 px | sin calibración intrínseca | No ejecutado |
>
> **¿Qué falta para 8 s?** El modelo permite responderlo con números:
> - al 50 % (tope del GO), recojo + ruta enseñada suman **8,1 s** de movimiento; con la ruta directa, **5,5 s**;
> - a eso se suman la lectura (1–2 s), la pinza y los acuses (3–4 s) y las dos pausas de 5 s, hoy deliberadas;
> - sin pausas, con ruta directa y al 50 %, el ciclo estimado es de **10–11 s**.
>
> Para bajar de 8 s haría falta además **solapar la lectura con el regreso del brazo** y **reducir los acuses por RWS**. Es alcanzable, pero no con la arquitectura de seguridad actual, y no lo afirmamos sin medirlo.

---

## Parte II · Tu exposición

### Guion por diapositiva

- **19 · RWS.**
  - Por qué RWS: no hay PROFINET y EGM no enlazó.
  - Tabla de variables PERS y el bucle de 20 ms con MoveAbsJ \T.
  - El truco de seguridad `vvRbSeq := vvPcSeq` al arrancar.
  - Digest y movimiento continuo con z1 (1,98 frente a 1,90 s).
- **20 · Seguridad.**
  - Las cinco condiciones; por qué la huella SHA-256 (el módulo probado es el que corre).
  - Defensas de software.
  - Lo que falta: watchdog y latencia de parada, y que la seta cableada es la única parada.
- **21 · Ciclos.**
  - 7 intentos y 5/5 tras las correcciones.
  - Cada caja en otro píxel, sin coordenadas fijas; velocidad por escalones.
  - Ajuste t = 9,9 + 483/v con R² = 0,994 y qué es la parte fija.
  - El modelo de Alejandro acierta cada tramo con 1 s de diferencia.
- **22 · Fallas.** Las tres fallas con qué pasó, por qué, qué cambió y cómo se verificó. En los tres casos el sistema se detuvo seguro.
- **23 · Indicadores.**
  - Verificados, parciales, no cumplidos y no ejecutados, sin maquillar.
  - Qué falta para 8 s, con números.
- **24 · Conclusiones.**
  - Una idea por área; el principio "ante la duda, se detiene".
  - Siguientes pasos y "gracias, quedamos atentos a sus preguntas".

### Preguntas probables del docente

**¿Por qué RWS y no EGM o PROFINET?**
El IRC5 no tiene PROFINET y EGM nunca enlazó. RWS viene con RobotWare, es estándar (HTTP) y deja la interpolación y los límites en el controlador.

**¿RWS no es lento para controlar un robot?**
No lo usamos para controlar en tiempo real, sino para mandar **objetivos**. El controlador interpola internamente. El bucle RAPID revisa cada 20 ms, y con puntos de paso z1 logramos 8 puntos en 1,98 s frente a 1,90 teóricos.

**¿Qué pasa si una orden se escribe dos veces o queda una vieja?**
El protocolo con contadores ejecuta cada número de orden una sola vez. Al arrancar, el RAPID iguala su contador al de la PC, así que una orden vieja nunca se ejecuta.

**¿Qué pasa si la PC se cuelga en medio de un movimiento?**
El robot termina la orden articular en curso y se queda quieto, porque no llega otra. No hay watchdog en RAPID que lo detenga antes: es un pendiente del Pliego. La protección hoy es la seta cableada, con una persona con la mano en ella.

**¿Para qué la huella SHA-256?**
Para que la evidencia C02 corresponda exactamente al módulo instalado. Si alguien cambia una línea del RAPID, la huella cambia y la evidencia deja de valer.

**5/5 es 100 %, ¿por qué dicen "parcial"?**
Porque 5 ensayos sin fallas solo acotan la tasa de fallas por debajo de ~60 % con 95 % de confianza (regla de tres). El Pliego pide 10 seguidos; incluso así, la cota sería ~30 %.

**¿Cómo obtuvieron t = 9,9 + 483/v?**
Linealizando con x = 1/v y ajustando una recta por mínimos cuadrados a los cinco ciclos. R² = 0,994. La parte fija no depende de la velocidad: pausas, pinza y acuses.

**¿Es confiable la predicción de 19,6 s al 50 %?**
Es una extrapolación: medimos entre 15 y 25 %. El modelo de tiempo por tramo la respalda, pero hay que medirla.

**¿Por qué no llegan a 8 s?**
Porque hoy hay 10 s de pausas deliberadas y acuses por seguridad, y la ruta más rápida todavía no está validada. Sin pausas, con ruta directa y al 50 %, estimamos 10–11 s. Bajar de 8 exige solapar la lectura con el regreso y reducir acuses.

**¿Qué fue la falla de las 15:21?**
El PLC marcó emergencia o se cayó el enlace en la pose de soltar. El servidor declaró falla y el brazo quedó detenido con la caja. El registro no permite distinguir la causa, así que agregamos estadísticas de tramas cada 10 s.

**¿Por qué no usaron ROS?**
La integración se hizo con RWS directo y TCP propio, que eran las vías disponibles con este IRC5 y este PLC. Está marcado como no cumplido en la tabla de indicadores.

### Cifras clave

| Dato | Valor |
|---|---|
| RWS | HTTP con digest al IRC5 192.168.125.1; bucle RAPID de 20 ms |
| Códigos | 1 moviendo · 3 punto de paso · 2 llegó · negativo = rechazo |
| Streaming | 8 puntos en 1,98 s frente a 1,90 s |
| Seguridad | GO de 11 puntos, tope 50 %; C02 + SHA-256; AUTO; docente; seta |
| C02 | 10,18–10,49 °/s; pico/media 1,04 |
| Ciclos | 7 intentos, 5 OK; 5/5 tras correcciones; 35, 42, 42, 29, 29 s |
| Ajuste | t = 9,9 + 483/v, R² = 0,994; 19,6 s al 50 % |
| Modelo al 25 % | 2,7 / 1,0 / 9,5 / 5,7 s frente a 4 / 2 / 10 / 6 s |
| Fallas | 15:21 enlace o emergencia; 15:27 Newton → 15 404°; calibración J1 +2,01°, J2 +0,80° (+2,3° J1) |
| Fuera de alcance | 2 cajas, u ≈ 297–300 px → NO SEGURO |
| 8 s | movimiento 8,1 s (enseñada) / 5,5 s (directa) al 50 %; sin pausas 10–11 s |
| Regla de tres | 0/5 fallas → < 60 %; 0/10 → < 30 % (95 %) |
