# Curso de Ladder desde cero (en PLCSIM, sin tocar la mesa)

Este curso es para ti, que nunca abriste TIA Portal. Son 9 lecciones cortas (L0 a L8). Cada una dura unos 20-30 minutos y se practica **solo en el simulador PLCSIM**, así que no puedes romper nada. Al terminar habrás construido en pequeño las mismas piezas del proyecto: marcha, motor, temporizador, contador, secuencia por pasos, bloque de cinta reutilizable y emergencia.

Palabras que usaré y que conviene tener claras desde ya:
- **Ladder (KOP)**: lenguaje gráfico. Dibujas una "escalera": contactos a la izquierda (condiciones) y bobinas a la derecha (resultados).
- **Segmento (Network)**: cada renglón de la escalera. Se evalúa de izquierda a derecha.
- **Bloque**: un trozo de programa con nombre (OB, FC, FB). **DB**: un bloque de datos (una "libreta" donde se guardan valores).
- **PLCSIM**: un PLC virtual dentro de tu laptop. Se comporta como la CPU real.

Regla de oro del curso: **nunca escribas %I0.0 o %Q0.1 dentro de la lógica**. Primero declaras el nombre en la tabla de variables y en los segmentos solo usas el nombre (así lo pide la rúbrica A2).

---

## L0. Crear el proyecto, compilar, simular y monitorizar

**Objetivo:** tener un proyecto con la CPU exacta, una tabla de variables, el OB1, y ver una bobina encenderse en PLCSIM.

**Pasos**
1. Abre TIA Portal V20. En la pantalla de inicio: **Crear proyecto nuevo**. Nombre: `Curso_Ladder`; ruta: una carpeta tuya (por ejemplo `Documentos\UCB\...\TIA`). Clic en **Crear**.
2. Clic en **Primeros pasos > Configurar un dispositivo** (o, en la vista del proyecto, **Agregar dispositivo** en el árbol).
3. Pulsa **Controladores > SIMATIC S7-1200 > CPU > CPU 1212C AC/DC/Rly > 6ES7 212-1BE40-0XB0**.
4. En la lista de versiones (campo **Versión**) elige **V4.6**. Verifica que el número de pedido sea exactamente `6ES7 212-1BE40-0XB0`. Deja marcada la casilla **Abrir vista de dispositivos** y pulsa **Agregar**.
5. En la vista de dispositivos, clic sobre la CPU. En la ventana inferior **Propiedades > General > Interfaz PROFINET [X1] > Direcciones Ethernet** pon la IP `192.168.125.30` y máscara `255.255.255.0` (la IP real de la mesa; en PLCSIM no estorba).
6. Clic en **Propiedades > General > Marcas de sistema y de ciclo** y marca **Activar el uso de byte de marcas de ciclo** (útil luego para parpadeos). Es opcional.
7. En el árbol del proyecto: **PLC_1 > Variables PLC > Tabla de variables estándar [..]** (doble clic). Escribe estas filas (columna Nombre, Tipo, Dirección):
   - `Marcha` Bool `%I0.7` (pulsador verde NA)
   - `MB` Bool `%Q0.1` (motor cinta 2)
   - `P6` Bool `%I0.5` (sensor de lectura)
   Atención: el estado real de I0.6/I0.7 aún tiene una discrepancia en `tabla_variables.csv`; para el curso da igual.
8. Árbol: **PLC_1 > Bloques de programa > OB Main [OB1]** (doble clic). Se abre el editor de Ladder, con "Segmento 1" vacío.
9. Arrastra desde **Instrucciones (panel derecho) > Operaciones lógicas con bits** un **Contacto NA** al segmento; luego una **Bobina de asignación**. Cierra la línea para que el contacto y la bobina queden unidos.
10. Sobre el contacto escribe `Marcha` (o haz doble clic en `<???>` y elige de la lista). Sobre la bobina `MB`.
11. Compilar: clic derecho en **PLC_1 > Compilar > Hardware y software (solo cambios)**. (Atajo: Ctrl+B tras seleccionar PLC_1.)
12. Iniciar PLCSIM: selecciona PLC_1 y pulsa **Iniciar simulación** (icono del monitor con la "S" en la barra superior, o **Online > Simulación > Iniciar**). Si aparece un aviso de que "se deshabilita el soporte para el resto de las aplicaciones", acepta.
13. En la ventana de **Carga avanzada**: **Tipo de interfaz PG/PC = PN/IE**, **Interfaz PG/PC = PLCSIM**. Pulsa **Iniciar búsqueda**; cuando aparezca tu CPU pulsa **Cargar**, luego **Cargar** de nuevo y **Finalizar**. Marca "Arrancar todo" si se ofrece.
14. En PLCSIM (ventana pequeña) comprueba que RUN/STOP esté en **RUN** (verde). Si está en STOP, pulsa **RUN**.
15. De vuelta en TIA, abre OB1 y pulsa **Observar (gafas)** en la barra del editor. Las líneas se ponen verdes cuando conducen.
16. Para forzar la entrada: en PLCSIM crea una **Tabla SIM** (menú del proyecto SIM > **Nuevo proyecto** > "Tabla SIM 1"), escribe la dirección `%I0.7` o su nombre y marca la casilla de **Bit**. Verás `MB` encender en OB1.

**Cómo comprobar:** al marcar el bit `Marcha` en PLCSIM, el segmento se pone verde y `MB` (Q0.1) se enciende. Al desmarcar, se apaga.

**Error típico:** olvidar **Cargar** tras modificar. Si el programa "no hace caso" a tu cambio, casi siempre compilaste pero no cargaste otra vez.

**Autocontrol**
1. ¿Cuál es el número de pedido y el firmware de la CPU de la mesa? (6ES7 212-1BE40-0XB0, V4.6.)
2. ¿Qué diferencia hay entre "compilar" y "cargar"?

**Cómo sé que salió bien:** compila con 0 errores, PLCSIM en RUN, y las gafas muestran verde al activar Marcha.

---

## L1. Contacto NA, contacto NC y bobina (motor MB con pulsador)

**Objetivo:** entender que un contacto NA "deja pasar" cuando su variable vale 1, y un NC cuando vale 0.

**Pasos**
1. En OB1, Segmento 1: **Marcha** (NA) en serie con **MB** (bobina). Ya lo tienes de L0.
2. Clic derecho sobre el título del segmento > **Propiedades** (o doble clic en "Segmento 1") y escribe el título `Motor MB con pulsador` y el comentario `MB gira mientras se mantiene Marcha`. Haz esto en TODOS los segmentos del curso (rúbrica A2).
3. Agrega la variable `P6` (Bool, %I0.5). Inserta un **Contacto NC** (es el NA con una barra: clic derecho sobre el contacto > o arrástralo de la lista) en serie: `Marcha` -> `/P6` -> `MB`. Así MB se detiene cuando el sensor ve la caja.
4. Compila, carga, observa.

**Cómo comprobar en PLCSIM:** Marcha=1 y P6=0: MB=1. Pon P6=1: MB=0. Quita Marcha: MB=0.

**Error típico:** poner NA donde querías NC. Recuerda: NA = "quiero que sea 1", NC = "quiero que sea 0".

**Autocontrol**
1. Si el sensor P6 está desconectado (siempre 0), ¿qué hará el contacto NC de P6?
2. ¿Por qué la bobina de MB solo puede escribirse en UN segmento del programa?

**Cómo sé que salió bien:** MB sigue a Marcha solo mientras P6 es 0.

---

## L2. Enclavamiento: autorretención y SET/RESET

**Objetivo:** que la marcha funcione con un pulso (como el pulsador verde) y el motor quede encendido solo.

**Pasos (versión A, autorretención)**
1. Crea la variable `Parar` (Bool, %M10.0) para simular un paro.
2. Segmento nuevo: `Marcha` en paralelo con `MB` (el contacto de la propia salida), luego `/Parar` en serie, luego la bobina `MB`. Para hacer el paralelo: arrastra un contacto NA debajo de `Marcha` y úsalo con el ícono de **rama abierta** (flecha) para unir al final.
3. Quita el segmento viejo de L1 de MB (si no, habría dos bobinas MB).

**Pasos (versión B, SET/RESET)**
1. Segmento 1: `Marcha` -> bobina **SET** (`S`) sobre `MB`.
2. Segmento 2: `Parar` o `P6` -> bobina **RESET** (`R`) sobre `MB`.
3. Regla del ciclo: si los dos están activos a la vez, gana el segmento que está **más abajo** (se ejecuta último). Pon el RESET abajo: así "parar manda" (seguridad).

**Cómo comprobar en PLCSIM:** pulsa y suelta Marcha: MB queda encendido. Activa Parar: se apaga. Con Parar=1, intenta Marcha: no debe arrancar.

**Error típico:** poner SET debajo del RESET; el motor arranca aunque se mande parar.

**Autocontrol**
1. ¿Cuál es la diferencia entre autorretención y SET/RESET? (en la autorretención, parar gana por la forma del circuito; en SET/RESET, por el orden.)
2. ¿Qué pasa con una salida memorizada con SET si el PLC pasa a STOP y vuelve a RUN?

**Cómo sé que salió bien:** un solo pulso de Marcha mantiene MB; Parar siempre lo detiene.

---

## L3. Temporizador TON (T_Lectura tras P6)

**Objetivo:** esperar un tiempo antes de actuar (la caja debe quedar quieta en el punto de lectura antes de que el robot lea el color).

**Pasos**
1. Variables: `T_Lectura` en un DB global (ver paso 2) tipo `Time`, valor inicial `T#2s`. Más adelante el nombre pasará a ser dato de configuración.
2. Árbol: **Agregar nuevo bloque > Bloque de datos (DB)** nombre `DB_Parametros`, tipo **Global DB**. Dentro agrega `T_Lectura` Time `T#2s` y `T_Vigilancia` Time `T#30s`.
3. En OB1 nuevo segmento: arrastra **Temporizadores > TON** (acepta "Opciones de llamada": **Bloque de datos de instancia** con nombre `DB_tLectura`; es obligatorio, TIA lo pide solo).
4. Conecta: entrada **IN** <- `P6`; **PT** <- `"DB_Parametros".T_Lectura`. Salida **Q** -> bobina `LecturaLista` (Bool, %M10.1).
5. Compila y carga.

**Cómo comprobar en PLCSIM:** pon P6=1: ET (tiempo transcurrido) sube hasta 2 s y entonces `LecturaLista` pasa a 1. Pon P6=0: todo vuelve a 0 al instante.

**Error típico:** que IN dure menos que PT (la caja se mueve y el sensor parpadea): el TON se reinicia y Q nunca llega. Por eso en la mesa se usa IN sostenido por el paso de la secuencia.

**Autocontrol**
1. ¿Cuándo se pone en 1 la salida Q de un TON?
2. ¿Qué es T_Vigilancia y por qué cada paso con movimiento debe tener una?

**Cómo sé que salió bien:** `LecturaLista` se enciende ~2 s después de P6 y se apaga al soltar P6.

---

## L4. Contador CTU (recirculaciones de la caja)

**Objetivo:** contar cuántas veces vuelve a pasar una caja "no segura" (recirculación) y limitar a un máximo.

**Pasos**
1. Variables: `RecircSuma` (Bool, %M10.2, pulso de +1), `RecircReset` (Bool, %M10.3), `MaxRecirc` (Int en `DB_Parametros`, valor 3).
2. En OB1 nuevo segmento: **Contadores > CTU** (instancia `DB_cRecirc`, tipo Int).
3. Conecta **CU** <- `RecircSuma`; **R** <- `RecircReset`; **PV** <- `"DB_Parametros".MaxRecirc`. Salida **Q** -> `RecircMaxima` (Bool, %M10.4). **CV** déjalo con una variable `RecircCuenta` (Int).
4. Detalle importante: CU cuenta en **flanco de subida** (de 0 a 1), no mientras esté en 1. No necesitas sacar un flanco aparte.

**Cómo comprobar en PLCSIM:** en la tabla SIM pulsa y suelta `RecircSuma` 3 veces; `CV` pasa de 0 a 3 y `Q` se vuelve 1. Activa `RecircReset`: vuelve a 0.

**Error típico:** dejar el contador sin variable en CV y luego no saber el valor; o dejar R activo (el contador queda clavado en 0).

**Autocontrol**
1. ¿Cuenta un CTU mientras CU está en 1 o solo cuando cambia de 0 a 1?
2. ¿Qué pasa con la cuenta si se apaga y se enciende el PLC? (los datos del DB de instancia se pierden si no son retentivos).

**Cómo sé que salió bien:** tras 3 flancos, Q=1; con Reset, CV=0.

---

## L5. Comparadores y MOVE con la variable Etapa (tipo Int)

**Objetivo:** guardar "en qué paso voy" en un número y preguntar por él. Es la base de la secuencia.

**Pasos**
1. Variable `Etapa` (Int, %MW20). Convención del proyecto: 0 = reposo, 10 = E1 transporte a P6, 11 = posicionando (ver `FB_Secuencia.scl`).
2. Segmento A (escribir): `Marcha` (NA) -> **MOVE** (**Funciones básicas > Operaciones de transferencia > MOVE**): **IN** = `10`, **OUT1** = `Etapa`. Atención: MOVE sin condición escribe en cada ciclo; por eso aquí lleva el contacto delante.
3. Segmento B (preguntar): **Comparar > ==** (clic en el contacto "== " de la lista de comparadores; ajusta el tipo a **Int**): `Etapa` == `10` -> bobina `E1_Activa` (Bool, %M10.5).
4. Segmento C: comparador `>=` : `Etapa` >= `10` -> `Etapa_Mayor10` (Bool, %M10.6).
5. Compila, carga, observa. Para ver el valor: en la vista de observación, `Etapa` muestra su número junto al bloque.

**Cómo comprobar en PLCSIM:** pulsa Marcha: `Etapa` = 10 y `E1_Activa` = 1. En la tabla SIM escribe `Etapa` = 0 (clic en "Valor de modificación" y **Modificar ahora**): `E1_Activa` = 0.

**Error típico:** comparar tipos distintos (Int con DInt/Time) y ver "operandos incompatibles". Usa siempre Int con Int.

**Autocontrol**
1. ¿Por qué se usa un Int y no un Bool por cada paso? (menos variables y es imposible estar en dos pasos a la vez).
2. ¿Qué hace MOVE si no tiene contacto delante?

**Cómo sé que salió bien:** `E1_Activa` es 1 solo cuando Etapa vale 10.

---

## L6. Secuencia por pasos con un solo paso activo (mini-secuencia de 3 pasos)

**Objetivo:** programar marcha -> MB hasta P6 -> espera T_Lectura. Misma idea que el proyecto (rúbrica A3).

**Los 3 pasos (Etapa)**
- 0 reposo. Si `Marcha`: pasa a 10.
- 10 transporte: MB = 1. Cuando `P6`: pasa a 11.
- 11 posicionando: MB = 0; temporizador T_Lectura. Cuando `Q`: pasa a 0 (fin de la mini-secuencia; aquí pediríamos color al robot).

**Pasos**
1. Crea un **FC** nuevo: **Agregar nuevo bloque > Función (FC)**, nombre `FC_Mini_Secuencia`, lenguaje **KOP**. (Empieza con FC para practicar; en el proyecto será un FB porque hay temporizadores.)
2. Segmento 1 "Transiciones": tres líneas, cada una con comparador de `Etapa` y contacto de la condición, y un MOVE con el número siguiente:
   - `Etapa == 0` y `Marcha` -> MOVE 10 a `Etapa`.
   - `Etapa == 10` y `P6` -> MOVE 11 a `Etapa`.
   - `Etapa == 11` y `LecturaLista` -> MOVE 0 a `Etapa`.
3. Segmento 2 "Salidas": `Etapa == 10` -> bobina `MB`. (MB solo en el paso 10.) 
4. Segmento 3 "Temporizador": TON con **IN** = (`Etapa == 11`), **PT** = `T_Lectura`, **Q** -> `LecturaLista`.
5. Cuidado: el PLC evalúa de arriba abajo y `Etapa` ya cambió en esa misma pasada, así que un paso podría saltar al siguiente en un solo ciclo. Evítalo escribiendo las líneas en orden inverso: primero la de `Etapa == 11`, luego la de 10 y al final la de 0.
6. En **OB1** solo agrega la llamada: arrastra `FC_Mini_Secuencia` al Segmento 1 de OB1 (OB1 no debe tener lógica propia, rúbrica A1).

**Cómo comprobar en PLCSIM:** Marcha=1 (pulso): `Etapa`=10 y MB=1. P6=1: `Etapa`=11, MB=0. Tras 2 s: `Etapa`=0. En ningún momento hay dos comparaciones verdaderas a la vez. Pon `Etapa` a 99: no debe pasar nada (reposo seguro; luego en el proyecto se pasa a falla).

**Error típico:** dejar activos dos pasos (usar Bool por paso y olvidar apagar el anterior) o escribir MB en dos segmentos.

**Autocontrol**
1. Explica con tus palabras por qué solo un paso puede estar activo.
2. ¿Qué evento hace salir del paso 10? ¿Y si P6 nunca llega? (T_Vigilancia).

**Cómo sé que salió bien:** la secuencia 0 -> 10 -> 11 -> 0 se ve en `Etapa` sin saltos.

---

## L7. FC, FB y DB de instancia: un FB_Cinta usado 3 veces (MA, MB, MC)

**Objetivo:** escribir la lógica de una cinta UNA vez y reutilizarla tres veces (rúbrica A1: sin código copiado).

**Diferencias (memoriza)**
- **FC**: sin memoria propia. Cada llamada empieza "limpia". Sirve para cálculos o lógica sin temporizadores.
- **FB**: con memoria. Cada llamada usa su propio **DB de instancia** (un bloque de datos asociado) donde guarda sus variables internas y temporizadores.
- **DB global**: datos compartidos por todos (parámetros, estados). No contiene lógica.

**Pasos**
1. **Agregar nuevo bloque > Bloque de función (FB)**, nombre `FB_Cinta`, KOP.
2. En la interfaz del FB (tabla de arriba del editor) declara:
   - **Input**: `Orden` (Bool), `Paro` (Bool, emergencia o falla).
   - **Output**: `Motor` (Bool), `EnMarcha` (Bool).
   - **Static** (memoria propia): `Marcado` (Bool). Aquí es donde cada instancia guarda lo suyo.
3. Segmento "Cinta": `Orden` (NA) -> `Paro` (NC) -> bobina `Motor`. Segundo segmento: `Motor` -> `EnMarcha`.
4. Crea un **Cintas [FC4]** (o una zona del bloque de cintas) y arrastra `FB_Cinta` **tres veces**. En cada llamada TIA pregunta por el DB de instancia: nombres `DB_Cinta_MA`, `DB_Cinta_MB`, `DB_Cinta_MC`.
5. Conecta parámetros: `Orden` <- `Orden_MA` (Bool de la secuencia), `Motor` -> `MA`; igual para MB y MC con sus ordenes. `Paro` <- `Paro_General` (Bool) en las tres.
6. En OB1 solo la llamada a `Cintas`.

**Cómo comprobar en PLCSIM:** pon `Orden_MA`=1: solo `MA` se enciende. `Orden_MB`=1: solo MB. `Paro_General`=1: las tres se apagan. En el árbol verás 3 DB de instancia nuevos (cada cinta con su memoria).

**Error típico:** copiar y pegar el FB tres veces con nombres distintos (viola A1). Un solo FB, tres instancias.

**Autocontrol**
1. ¿Qué es un DB de instancia y por qué hay uno por cada llamada del FB?
2. Si cambias la lógica de la cinta, ¿cuántos bloques editas? (uno).

**Cómo sé que salió bien:** tres cintas independientes con una sola lógica.

---

## L8. Emergencia NC

**Objetivo:** que el paro de emergencia sea seguro aunque se corte un cable (rúbrica A4).

**Idea clave:** la seta es **NC** (normalmente cerrada). Sana: la entrada vale **1**. Accionada o cable roto: vale **0**. En la lógica: `Emergencia_NC` en NA significa "todo sano". La emergencia es `NOT Emergencia_NC`.

**Pasos**
1. Variable `Emergencia_NC` (Bool, %I0.6; ver discrepancia anotada en `tabla_variables.csv` hasta confirmar con la mesa).
2. Segmento "Emergencia general": contacto **NC** `Emergencia_NC` -> bobina `Paro_General` (Bool). Cuando la seta se presiona, la entrada pasa a 0 y `Paro_General`=1.
3. Usa `Paro_General` en: el contacto NC de `Paro` de las 3 cintas (L7), y para forzar `Etapa` a 0 con MOVE: `Paro_General` -> MOVE 0 a `Etapa` (poner este segmento DESPUÉS de la secuencia para que gane).
4. Rearme: tras soltar la seta, no debe arrancar solo. Pide `Marcha` para volver a empezar (la secuencia está en Etapa 0).

**Cómo comprobar en PLCSIM:** en la tabla SIM `Emergencia_NC` empieza en **1** (sana; si está en 0 el programa cree que está presionada). Ponla a 0 durante la marcha: MA, MB y MC caen a 0 y `Etapa`=0. Devuélvela a 1: nada arranca hasta pulsar `Marcha`.

**Error típico:** programar la seta como NA (cuando se corta el cable no pasa nada: peligroso) o olvidar poner la entrada a 1 en PLCSIM y creer que "no funciona".

**Autocontrol**
1. ¿Qué valor lee el PLC si la seta NC está accionada? ¿Y con un cable roto? (0 y 0).
2. ¿Por qué la emergencia no es solo un software sino también debe cortar potencia en la mesa real? (el PLC no es un dispositivo de seguridad certificado).

**Cómo sé que salió bien:** presionar la seta apaga todo y no se reanuda sola.

---

## Tabla final: lección -> criterio de la rúbrica

| Lección | Qué practicas | Criterio de la rúbrica |
|---|---|---|
| L0 | Proyecto con CPU exacta, OB1, compilar y cargar | A1 (estructura), hardware fijo del enunciado |
| L1 | Contactos y bobinas con nombres, títulos y comentarios | A2 (símbolos, comentarios) |
| L2 | Enclavamiento y prioridad del paro | A4 (enclavamientos) |
| L3 | TON y T_Lectura / T_Vigilancia en DB de parámetros | A4 (T_Vigilancia, T_Robot), A1 (DB ordenados) |
| L4 | CTU y límite de recirculaciones | A3/A4 (lógica de caso "no segura") |
| L5 | Etapa Int, comparadores y MOVE | A3 (secuencia por pasos) |
| L6 | Secuencia 0-10-11 con un solo paso activo | A3 (un solo paso activo), A1 (OB1 solo llama) |
| L7 | FB_Cinta x3 con DB de instancia | A1 (FB con DB de instancia, sin código copiado) |
| L8 | Seta NC y Paro_General | A4 (seta NC, enclavamientos) |
