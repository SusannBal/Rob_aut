# 04 · Informe y defensa

Tres partes: **A** el informe (10 pts de la revisión previa), **B** el banco de preguntas y tareas en vivo (40 pts individuales), **C** los checklists de la defensa y de la entrega. Marca las casillas al avanzar.

> Aviso: las preguntas y tareas de la Parte B son **suposiciones mías** a partir de la rúbrica y de los ejemplos del docente («dónde se controla el encendido de los motores», «cómo ves las IP», «dónde está la parada de emergencia»). **No son del docente.** Sirven para practicar. La rúbrica dice que son 6 preguntas y 6 tareas por área y que se sortean con dado.

---

# PARTE A · El informe

## A.0 Reglas que no se negocian

- [ ] Solo cuenta lo que está en el LMS (informe PDF + proyecto TIA archivado + video). Lo que no está entregado no se califica.
- [ ] No se aceptan fotos o capturas sin explicación técnica. Cada figura lleva número, título y 2 o 3 líneas de «qué se ve y por qué importa».
- [ ] Orden de capítulos = orden del enunciado §9.1. No lo reordenes.
- [ ] Un criterio de la rúbrica vale solo si cumples sus 5 indicadores **por completo**; a medias no cuenta. Revisa cada capítulo contra la tabla de abajo.

## A.1 Esqueleto capítulo por capítulo

| Cap. | Contenido (enunciado §9.1) | Qué debe verse (indicador de la rúbrica) |
| --- | --- | --- |
| 0 | **Carátula**: asignatura IMT-343, título, integrantes, grupo, fecha | D1(1) completa |
| 1 | **Componentes** de la mesa y del tablero, con fotos | D2(1) tabla con fotos |
| 2 | **Tabla de entradas** y **tabla de salidas** verificadas | D2(2)(3)(4) completas, con continuidad o prueba funcional en cada fila |
| 3 | **Señales de intercambio** PLC_… / RB_… y variables internas | D2(5) |
| 4 | **GRAFCET** y descripción escrita de la secuencia (negra, no segura, blanca, cíclico, emergencia) | D3(1) |
| 5 | **Programa exportado** y comentado por segmentos | D3(2) |
| 6 | **Red**: diagrama con IP y configuración de la conexión PLC–PC del robot | D3(3), C1 |
| 7 | **Pantallas del HMI**, cada una explicada | D3(4) |
| 8 | **Video** de la demostración (enlace o nombre del archivo, duración, qué muestra) | D3(5) |
| 9 | **Protocolo de pruebas**: los casos, con esperado / observado / conformidad | D4(1)(2) |
| 10 | **Problemas** encontrados, causa y solución | D4(3)(4) |
| 11 | **Conclusiones** técnicas propias | D4(5) |

Nota: el enunciado §9.1 habla de PROFINET y la rúbrica de Ethernet con PC Ubuntu/ROS. Describe lo que **realmente** usaste (protocolo, IP, puerto) y menciona el enunciado solo para ubicar el capítulo.

### Qué escribir en cada capítulo

- [ ] **Cap. 1.** Una fila por componente: nombre, función, marca/modelo (CPU 1212C AC/DC/Rly 6ES7 212-1BE40-0XB0 FW V4.6; KTP400 Basic 6AV2 123-2DB03-0AX0 v17.0.0.0), foto propia, ubicación. Foto con regla o rótulo visible.
- [ ] **Cap. 2.** Columnas sugeridas: dirección PLC, símbolo (nombre en TIA), dispositivo, borne, tipo de contacto (NA/NC), continuidad (valor o «sí/no»), prueba funcional (bit en reposo / bit en acción), fecha, quién verificó. Parte de [registro_es.csv](../../../automatizacion/proyecto_final/registro_es.csv).
- [ ] **Cap. 3.** Tabla con nombre, dirección, sentido (PLC→robot o robot→PLC), significado. Incluye PLC_CajaEnLectura, PLC_ModoCiclico, PLC_ResultadoRecibido, PLC_Emergencia, RB_Listo, RB_ResNegro, RB_ResBlanco, RB_ResNoSeguro, RB_RetiroCompleto, RB_FueraDeZona.
- [ ] **Cap. 4.** Un párrafo por camino (negra, no segura, blanca, cíclico, emergencia) con los nombres de los pasos del GRAFCET. Un solo paso activo a la vez.
- [ ] **Cap. 5.** Exporta (impresión a PDF o PDF desde TIA) y añade al margen un comentario breve por bloque: «OB1 solo llama», «FB_Secuencia: pasos», etc. Cada segmento con título y comentario también dentro de TIA.
- [ ] **Cap. 6.** Captura de la vista de redes + dibujo propio: PC Ubuntu/robot 192.168.125.1, PLC .30, HMI .67, todos en el mismo switch, máscara 255.255.255.0. Protocolo, IP destino, puerto, bloque usado (por ejemplo TSEND_C si lo eligen) y qué hace el nodo ROS.
- [ ] **Cap. 7.** Una captura por pantalla (Proceso, Ajustes, Alarmas, mínimo). Debajo: qué muestra, qué botones hay, qué variable controla cada uno, el código verde/gris/rojo.
- [ ] **Cap. 9.** Los casos del protocolo: negra, blanca, no segura, cíclico, desactivar cíclico en recorrido, emergencia, falla de comunicación. La rúbrica D4(1) dice «6 casos»; el enunciado §9.1 lista 6, la defensa tiene 5. Entrega los 6 del enunciado.
- [ ] **Cap. 11.** Mínimo 5 conclusiones **tuyas**: qué aprendieron, qué cambiarían, qué límite tiene el diseño. Nada copiado del enunciado.

**Cómo sé que salió bien:** cada fila de la tabla anterior tiene una página del PDF, y para cada indicador de D1 a D4 puedo señalar dónde se cumple.

## A.2 Cómo verificar las E/S en el laboratorio

Aplica la regla del enunciado §7.3: **nadie energiza, desconecta ni modifica potencia, protecciones, contactores o alimentación sin autorización del docente.** El aire se corta antes de tocar un cilindro.

### Paso 1 · Continuidad (tablero DESENERGIZADO)

- [ ] Pide al docente confirmar que el tablero está sin energía y con el aire cortado.
- [ ] Multímetro en continuidad (símbolo de pitido). Prueba las puntas entre sí: debe pitar.
- [ ] Para cada fila de [registro_es.csv](../../../automatizacion/proyecto_final/registro_es.csv): coloca una punta en el borne del PLC y otra en el extremo del dispositivo o en la bornera de paso.
- [ ] Anota: extremos medidos, resultado (pita / no pita, o valor en ohmios), tipo de contacto (NA/NC), y una foto del borne con el rótulo.
- [ ] Para la **seta**: debe haber continuidad en reposo (NC). Oprímela: debe cortar. Para el pulsador verde (NA): lo contrario.

### Paso 2 · Prueba funcional (SOLO con autorización del docente)

- [ ] Con el docente presente, mesa energizada y zona libre. PC con TIA en línea y tabla de observación con las entradas y salidas.
- [ ] **Entradas:** pasa una caja (o un objeto metálico) frente a cada sensor y mira cuál bit cambia. Anota «en reposo = 0 / en acción = 1». Haz lo mismo con el pulsador verde y la seta.
- [ ] **Salidas:** fuerza **una sola** a la vez con el docente mirando: MA, MB, MC (cinta que gira y en qué sentido), CW, CZ, CX (cilindro que sale). Anota qué se movió y hacia dónde. Suelta el forzado al terminar.
- [ ] Si la dirección real no coincide con tu hipótesis (hay filas «Discrepancia» en [tabla_variables.csv](../../../automatizacion/proyecto_final/tia/tabla_variables.csv)), **corrige el nombre en TIA** y anótalo en la bitácora.

### Qué anotar siempre

| Dato | Ejemplo |
| --- | --- |
| Dirección y símbolo | I0.6 · Emergencia_NC |
| Evidencia | foto IMG_0123 + captura de tabla de observación |
| Resultado | continuidad: sí (0,3 ohm); funcional: 1 en reposo, 0 al pulsar |
| Fecha, quién, quién autorizó | 2026-12-0X, Susann, docente |

**Cómo sé que salió bien:** ninguna fila de entradas ni de salidas queda en «Pendiente» y cada una tiene al menos un resultado propio (D2(4)).

## A.3 Cómo llenar el protocolo (esperado / observado / conformidad)

Archivo base: [protocolo_pruebas.csv](../../../automatizacion/proyecto_final/protocolo_pruebas.csv). Hay filas `-SIM` (PLCSIM) y `-MESA`. Llena las `-SIM` en casa y repite en la mesa.

- [ ] **Esperado:** ya está escrito; léelo antes de probar. No lo cambies después de ver el resultado.
- [ ] **Observado:** lo que realmente pasó, en frases cortas y en orden («MB paró en P6; PLC_CajaEnLectura = 1; robot respondió negro tras 3 s»). Si no coincide, escríbelo igual, aunque sea feo.
- [ ] **Conformidad:** «Sí» solo si todo lo esperado ocurrió. Si algo falló: «No» y número del problema en la bitácora (ej. P-07).
- [ ] **Evidencia:** nombre del archivo de captura o video (ej. `P03_MESA_obs.png`), tiempo en el video.
- [ ] Fecha y responsable en cada fila.
- [ ] Un caso «No» también vale: lo importante es que tenga causa y solución (D4(3)(4)).

**Cómo sé que salió bien:** cada caso tiene observado distinto de «igual al esperado» copiado y pegado, y cada «No» apunta a un problema resuelto.

## A.4 Bitácora de problemas (desde hoy)

Un cuaderno o una hoja; una fila por problema, escrita **en el momento**, no a última hora.

| N.º | Fecha | Qué pasó (síntoma) | Causa | Qué hice | ¿Resuelto? | Evidencia |
| --- | --- | --- | --- | --- | --- | --- |
| P-01 | | «Error al compilar FB_Secuencia» | | | | captura |

- [ ] Anota **cada error de compilación** y cómo lo corregiste (esto es el A4 de [TUS_PASOS.md](../TUS_PASOS.md)).
- [ ] Anota discrepancias de direcciones, fallas de comunicación, cambios de firmware, forzados que olvidaste soltar.
- [ ] Distingue síntoma, causa real y solución. «Reinicié y funcionó» no es causa.
- [ ] Al final, pasa las filas al Cap. 10 y escribe las conclusiones del Cap. 11 mirando lo que más se repite.

**Cómo sé que salió bien:** tengo al menos 5 problemas reales con causa y solución, y cada uno tiene evidencia.

---

# PARTE B · Banco de preguntas y tareas en vivo PROBABLES

Recordatorio: **suposiciones mías, no del docente.** Responde siempre **mostrándolo en tu proyecto** (F1 vale 14 pts solo si lo muestras). Nadie ayuda al compañero. Una repregunta por ítem.

Tiempos: pregunta 2 min, tarea 4 min, cruzada 1 min. Si la mesa no funciona, la tarea se hace en PLCSIM.

## Área 1 · Programación del PLC

**Preguntas**

1. ¿Qué hay en OB1? → Solo llamadas a bloques, sin lógica del proceso. Muéstralo.
2. ¿Dónde se controla el encendido de los motores? → En el bloque de cintas (o en el FB de secuencia donde se asignan MA, MB, MC). Abro el bloque y señalo el segmento «Motores».
3. ¿Diferencia entre FB y FC? → El FB tiene memoria (DB de instancia, guarda pasos/temporizadores); el FC no.
4. ¿Por qué no hay direcciones absolutas en la lógica? → Uso símbolos de la tabla de variables; es más legible y el cambio de dirección se hace en un solo lugar.
5. ¿Dónde están los tiempos y cómo se cambian? → En DB_Ajustes; se editan desde el HMI (pantalla Ajustes) y se leen de ahí.
6. ¿Cómo sabes que hay un solo paso activo? → La secuencia es una variable de paso (número) o bits excluyentes; solo uno vale a la vez. Lo muestro en línea.

**Tareas en vivo (< 4 min)**

1. **Cambiar un tiempo.** Abrir DB_Ajustes → clic en el valor del tiempo (ej. T_Lectura) → escribir nuevo valor (ej. T#3s) → Compilar (Ctrl+B) → Cargar (Ctrl+L) → ver en línea (gafas) que el valor cambió. También: en la columna «Valor de arranque» y «Valor de observación».
2. **Agregar un contador.** En el bloque de la secuencia, arrastrar CTU desde el árbol «Instrucciones básicas → Contadores» a un segmento nuevo → asignar DB de instancia (Aceptar) → CU = bit que quieres contar (flanco), R = botón de reset, PV = 5 → Q a una variable nueva → compilar. Ponerle título y comentario al segmento.
3. **Localizar dónde se programa algo.** Árbol del proyecto → Bloques de programa → abrir OB1 → seguir la llamada → abrir el bloque → usar «Búsqueda cruzada» (clic derecho sobre la variable → Referencias cruzadas, Mayús+F11) para ver todos los lugares donde se usa MB.

## Área 2 · Funcionamiento del sistema y seguridad

**Preguntas**

1. ¿Qué pasa al pulsar la seta? → Apagan motores y electroválvulas, se activa PLC_Emergencia, la secuencia vuelve a reposo; no rearranca sola al desenclavar.
2. ¿Por qué la seta es NC? → Un cable cortado se lee igual que seta pulsada y detiene; con NA no detectaría el corte.
3. Menciona dos enclavamientos (§7.2). → Ningún cilindro empuja con la cinta de origen o destino en marcha; ninguna cinta arranca con un cilindro extendido; CW solo con RB_FueraDeZona; solo un bit de resultado válido.
4. ¿Qué son T_Vigilancia y T_Robot? → Tiempos máximos: si la caja no llega al sensor esperado (o el robot no responde), el sistema se detiene en falla con alarma.
5. ¿Qué hace el modo cíclico? → La caja blanca da vuelta completa, CX la reinyecta al inicio de la cinta 2 y MB reinicia sin otro pulso de marcha, hasta que se desactiva.
6. ¿Dónde está la parada de emergencia? → Entrada %I0.6 (verificar según tu tabla): «Emergencia_NC». La muestro en la tabla de variables y en la lógica.

**Tareas en vivo**

1. **Localizar la seta.** Tabla de variables → buscar Emergencia_NC → clic derecho → Referencias cruzadas → abrir el segmento donde se usa → explicar el efecto.
2. **Forzar una señal en la tabla de observación.** Árbol → Tablas de observación → Agregar nueva → escribir `Marcha` o `PLC_CajaEnLectura` en «Nombre» → «Observar todo» (gafas) → clic derecho sobre la fila → «Modificar a 1» (rayito). Soltar el forzado al final y decir qué pasó. En la mesa solo con el docente.
3. **Simular emergencia en PLCSIM.** Usar HMI_ParoSim (solo PLCSIM, nunca en la mesa) y mostrar que MA, MB, MC bajan a 0 y PLC_Emergencia sube a 1.

## Área 3 · HMI

**Preguntas**

1. ¿Qué pantallas tienes y cómo navegas? → Proceso, Ajustes, Alarmas; plantilla con título, fecha/hora y botones que llevan a cada una y de vuelta.
2. ¿Qué significa verde, gris, rojo? → Verde activo, gris detenido, rojo falla.
3. ¿Cómo se anima un cilindro? → Animación de movimiento del vástago ligada al bit de salida (CW, CZ, CX); se mueve al salir y vuelve al entrar.
4. ¿Por qué el HMI no escribe en %I? → Una entrada física no se escribe; uso un bit de DB/memoria y lo combino con OR con la entrada física.
5. ¿Cómo evitas valores absurdos en los ajustes? → Campo E/S con unidad y límites mínimo y máximo.
6. ¿Dónde ves las alarmas y cómo se acusan? → Pantalla Alarmas con visor; botón de reconocimiento (HMI_Reconocer). Texto «Equipo: causa».

**Tareas en vivo**

1. **Cambiar un color en el HMI.** Abrir la pantalla → seleccionar el objeto (ej. motor MA) → Propiedades → Animaciones → Apariencia → cambiar color del rango 1 (clic en el color → elegir) → compilar HMI (Ctrl+B) → probar en simulación. Cuidado: no rompas el código verde/gris/rojo; vuelve a dejarlo si solo era demostración.
2. **Ver/cambiar la variable de un botón.** Seleccionar botón → Propiedades → Eventos → Pulsar → ver la función (SetBit/ResetBit). Mostrar la variable HMI_Marcha en «Variables HMI».
3. **Cambiar el límite de un campo de tiempo.** Campo E/S → Propiedades → General → Valores límite, o en la variable HMI → Límites. Poner mínimo y máximo, compilar.

## Área 4 · Comunicación PLC–robot (Ethernet / ROS)

**Preguntas**

1. ¿Qué IP tiene cada equipo? → Robot (PC Ubuntu) 192.168.125.1, PLC .30, HMI .67, todos por cable al mismo switch, máscara 255.255.255.0.
2. ¿Qué protocolo usaron y por qué? → (Responde con lo tuyo; el docente mencionó TSEND_C, que envía por Ethernet con IP y puerto del receptor.) Puerto abierto en la PC.
3. ¿Qué es el handshake? → PLC_CajaEnLectura (solicitud) → el robot lee y responde un bit RB_Res… → el PLC guarda el resultado y activa PLC_ResultadoRecibido y apaga PLC_CajaEnLectura → la PC borra el resultado → se apaga PLC_ResultadoRecibido.
4. ¿Qué pasa si dos bits de resultado llegan a la vez? → Se considera «no seguro» (recirculación).
5. ¿Cómo detectas pérdida de comunicación? → Señal de vida o estado de la conexión; junto con RB_Listo inactivo impide el arranque o detiene con alarma.
6. ¿Qué hace el nodo ROS? → Lee y escribe esas señales, con el código comentado y entregado.

**Tareas en vivo**

1. **Ver la IP del PLC.** Árbol → Dispositivos y redes → Vista de redes → clic en el PLC → Propiedades → General → Interfaz PROFINET [X1] → Direcciones Ethernet. Mostrar 192.168.125.30. Para la IP real en línea: «Online y diagnóstico» → Funciones → Asignar dirección IP.
2. **Mostrar el DB de intercambio.** Abrir el DB (con PLC_ y RB_) → «Observar» (gafas) → mostrar RB_Listo. Cambiar un bit RB_ simulado y mostrar qué hace.
3. **Cambiar la IP o el puerto de destino.** En la instrucción de comunicación (por ejemplo TSEND_C): propiedades → Configuración de la conexión → editar IP socio y puerto → compilar y cargar. Anotar que la PC debe usar el mismo puerto.

## Área 5 · Integración y diagnóstico de fallas (puede salir en la cruzada)

**Preguntas**

1. «La cinta MB no arranca.» ¿Qué revisas? → Emergencia sana (%I0.6 = 1 NC), marcha dada, RB_Listo, cilindro retraído, sin falla pendiente, y el segmento del motor en línea (verde/rojo).
2. «El HMI muestra la cinta verde pero no gira.» → Relé/contactor, salida %Q, fuente; ver si el bit de salida está en 1 en la tabla.
3. «El robot no responde.» → Cable y IP (ping a 192.168.125.1), puerto, RB_Listo, T_Robot vencido con alarma.
4. «Un sensor no cuenta.» → Tipo PNP, alimentación, bit en la tabla, ajuste de distancia.
5. ¿Cómo relacionas tablero, programa y HMI para una señal? → Sensor físico → borne → %I → símbolo en tabla → lógica → variable HMI → color en pantalla.
6. ¿Primer paso ante una falla? → Observar en línea qué bit/paso/alarma está activo y comparar con el GRAFCET.

**Tareas en vivo**

1. **Diagnosticar en línea.** Conectar en línea (Online → Establecer conexión), abrir el bloque con la secuencia, ver el paso activo y la condición que falta (línea verde/azul discontinua).
2. **Forzar una entrada y seguir su efecto.** Tabla de observación: pasar P6 a 1 → ver T_Lectura y PLC_CajaEnLectura → soltar.
3. **Búfer de diagnóstico.** Online y diagnóstico → Diagnóstico → Búfer de diagnóstico: leer el último evento.

**Cómo sé que salió bien:** cada pregunta la contesto en menos de 2 min mostrando mi proyecto, y cada tarea la repito dos veces con cronómetro < 4 min.

## B.1 Entrenamiento con tiempo

- [ ] Haz 5 tareas por área, cronometradas. Anota el tiempo en una tabla.
- [ ] Practica sin ayuda de los compañeros: la regla dice que si uno interviene, ese ítem vale como máximo Regular.
- [ ] Vocabulario correcto: «temporizador», «contador», «DB de instancia», «salida», «flanco», «NC». Habla en orden y respeta el tiempo (F4 = 4 pts).

---

# PARTE C · Checklists

## C.1 Día de la defensa (8 minutos de conexión y carga)

**Antes de salir de casa**

- [ ] 2 computadoras cargadas con cargador: una con **Ubuntu** (nodo ROS), otra con **TIA Portal V20 parchado**.
- [ ] 2 cables de red Ethernet, un switch pequeño, adaptador USB-Ethernet si falta puerto.
- [ ] Proyecto TIA abierto, compilado sin errores. PLCSIM disponible por si la mesa falla.
- [ ] Copia del proyecto en pendrive y en la nube. Impresos: tabla de E/S, GRAFCET, plan de laboratorio.
- [ ] Papel y lápiz para los sorteos y anotaciones.

**En el laboratorio (los 8 minutos)**

- [ ] IP del laptop con TIA en 192.168.125.x **distinta** de .1, .30 y .67 (ej. .100); máscara 255.255.255.0.
- [ ] IP de la PC Ubuntu del robot = 192.168.125.1 según el equipo del laboratorio (si es la tuya, ajústala).
- [ ] Cable Ethernet a la red de la mesa; Wi-Fi apagado.
- [ ] Hacer ping al PLC (.30) y a la HMI (.67).
- [ ] Firmware del PLC = **V4.6** (propiedades del dispositivo); HMI KTP400 imagen **v17.0.0.0**.
- [ ] Proyecto abierto; **Cargar** PLC y HMI. Poner el PLC en RUN.
- [ ] Tabla de observación lista (Marcha, Emergencia_NC, P1…P6, MA, MB, MC, CW, CZ, CX, PLC_/RB_).
- [ ] Nodo ROS en marcha, enlace con el PLC y RB_Listo = 1.
- [ ] Mesa lista: aire conectado (con aviso al docente), seta desenclavada, cilindros retraídos, una caja en la cinta 2.
- [ ] Plan B: si algo falla ajeno al grupo (robot, red, aire, tablero), pedir al docente la comprobación.

**Durante los 5 casos (20 min)**

- [ ] Quien opere es sorteado con dado y explica lo que ocurre.
- [ ] Pedir la corrección de 5 minutos solo **una vez** en toda la defensa.
- [ ] Emergencia: detención total y no rearrancar solo no admiten «con ayuda».

**Cómo sé que salió bien:** en 8 minutos tengo PLC y HMI cargados, ping en verde, nodo ROS conectado y la mesa lista.

## C.2 Entrega al LMS (antes del 15-dic, 23:59)

- [ ] **Proyecto TIA archivado** (PLC + HMI): Proyecto → Archivar… → tipo `.zap20` (V20) o `.zap21` (V21), comprimido. Compruébalo: abre el `.zap` en otra carpeta y compila.
- [ ] **PDF del informe** con los 12 capítulos, figuras y tablas numeradas.
- [ ] **Video** de la demostración (formato común, tamaño soportado por el LMS).
- [ ] **Nodo ROS Python** con comentarios (`.py` o carpeta comprimida).
- [ ] Nombres claros: `IMT343_GrupoX_proyecto.zap20`, `..._informe.pdf`, `..._video.mp4`, `..._nodo_ros.py`.
- [ ] Todos los integrantes figuran en la carátula y revisaron el PDF.
- [ ] Verificar en el LMS que los archivos se suben y abren; subir antes de las 20:00 del día 15.

### Cuenta regresiva (hoy es 4-dic; quedan 11 días)

| Día | Fecha | Tarea |
| --- | --- | --- |
| 11 | vie 4-dic | Leer este archivo; empezar bitácora; revisar TIA y GRAFCET |
| 10 | sáb 5 | Compilar bloques; primer ensayo en PLCSIM |
| 9 | dom 6 | Casos negra, blanca, no segura en PLCSIM; protocolo `-SIM` |
| 8 | lun 7 | Laboratorio: continuidad y prueba funcional (con docente); fotos |
| 7 | mar 8 | HMI: pantallas, animaciones, ajustes, alarmas |
| 6 | mié 9 | Comunicación con la PC Ubuntu y nodo ROS; handshake |
| 5 | jue 10 | Pruebas en la mesa; llenar protocolo `-MESA` |
| 4 | vie 11 | Video; capturas finales; redactar informe |
| 3 | sáb 12 | Redacción y revisión cruzada del informe |
| 2 | dom 13 | Practicar preguntas y tareas en vivo (Parte B) |
| 1 | lun 14 | Archivar proyecto, generar PDF, probar `.zap` |
| 0 | mar 15 | Subir todo antes de las 20:00; margen hasta las 23:59 |

La fecha de defensa **no está confirmada** en la clase del 4-dic: pregúntasela al docente o mírala en el LMS y anótala aquí: ______.

**Cómo sé que salió bien:** en el LMS veo los 4 archivos subidos, abro cada uno desde allí y todos funcionan.
