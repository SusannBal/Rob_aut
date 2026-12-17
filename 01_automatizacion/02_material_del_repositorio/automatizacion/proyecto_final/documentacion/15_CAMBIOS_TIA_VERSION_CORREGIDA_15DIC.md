> **Estado (15-dic-2026):** documento aportado por el grupo. Describe una **versión corregida del proyecto que aún no está probada** en PLCSIM, en la mesa ni en el panel. Las pruebas de mesa del 15-dic corresponden a la versión anterior (`FINALV2-H`, con `FC_Habilitar_Salida` y con `FB_Secuencia` [FB1] todavía presente). Está por decidir si se usa.
>
> **A verificar antes de usarla:**
> 1. `DB_Secuencia` debe seguir con acceso **no optimizado** (sin marcar «Optimized block access») para que el KTP400 Basic lea etapa, resultado y contadores; si no, el panel mostrará `###`.
> 2. Cambiar la estructura de un DB puede exigir **parar la CPU** al cargar y pone los contadores a cero; avisar al docente. No hacer descarga completa.
> 3. Cargar PLC y HMI juntos y comprobar en el panel etapa, resultado y contadores.
> 4. La línea «`T_Robot` 60 s al arrancar y 25 s con Restaurar» no coincide con las guías (Restaurar = 15000 ms para `T_Robot`): comprobar los valores reales en el panel.
> 5. Repetir en la mesa, con el docente, E1 a E5 y la emergencia.

---
# Cambios hechos en el proyecto de TIA Portal

Proyecto IMT-343, clasificación de cajas con robot ABB. 15 de diciembre de 2026.

- **Original:** el `.zap20` del grupo.
- **Corregido:** `Clasificacion_Cajas_TCP_FINAL_corregido.zap20`.
- **Cómo se obtuvo esta lista:** comparando los bloques, variables, textos y pantallas exportados de los dos proyectos.

## Resumen

- La lógica de funcionamiento no cambió: secuencia, enclavamientos, emergencia, alarmas, salidas, tiempos y comunicación son iguales.
- En A1 se quitó lo que no se usaba y `DB_Secuencia` pasó a ser un DB global.
- En A2 se corrigieron títulos y comentarios.
- En el HMI se ordenó la pantalla Proceso y se corrigieron cinco textos de etapa.
- Compiló con 0 errores y 0 advertencias en PLC y HMI. **No está probado en PLCSIM, en la mesa ni en el panel.**

## A1. Estructura

### 1. Se eliminó `FB_Secuencia` [FB1]

Era la versión antigua de la secuencia, en Ladder. Ningún bloque la llamaba. La secuencia que mueve la mesa es `FB_Secuencia_SCL` [FB3], y no se modificó.

### 2. `DB_Secuencia` [DB14] pasó de DB de instancia a DB global

Antes era la memoria de `FB_Secuencia`, así que no se podía borrar ese bloque sin cambiar primero el DB. Ahora contiene solo los datos que se usan:

| Dato | Tipo | Significado |
|---|---|---|
| `Etapa` | Int | Etapa activa, de 0 a 99 |
| `Resultado` | Int | 0 ninguna, 1 negro, 2 blanco, 3 no seguro |
| `CntNegras` | DInt | Cajas negras contadas |
| `CntBlancas` | DInt | Cajas blancas contadas |
| `CntRecirc` | DInt | Recirculaciones contadas |

- Los nombres son los mismos de antes.
- Solo escribe en él `FB_Principal_SCL`. Lo leen el panel y las alarmas.
- **Al descargarlo, los contadores vuelven a cero.**

### 3. Se eliminaron las redes vacías

| Bloque | Red eliminada | Efecto |
|---|---|---|
| `Main` [OB1] | 8, «Reservada: sin lógica» | `FC_Diagnostico_Sensores` pasó de la red 9 a la 8 |
| `Main` [OB1] | 10, «Reservada: sin lógica» | Ninguno |
| `FC_Entradas` | La última, «Reservada: sin lógica» | Ninguno |

Orden actual de OB1:

1. `FC_Entradas`
2. `FC_Seguridad`
3. `FC_Enlace_PC` y `FB_Principal_SCL`
4. `FC_Alarmas`
5. `FC_Salidas`
6. `FC_HMI_Alarmas`
7. `FC_HMI_Animaciones`
8. `FC_Diagnostico_Sensores`

### 4. Se eliminó el archivo fuente `Enlace_TCP_PC_v7.scl`

Era una copia en texto dentro de «Archivos fuente externos». El bloque que hace la comunicación, `FB_Comm_PC`, sigue en el proyecto.

## A2. Títulos y comentarios

Nada de esta sección cambia el funcionamiento.

### Comentarios que estaban equivocados

| Dónde | Antes | Ahora |
|---|---|---|
| Variable `M_CW` | Lo copia `FC_Salidas` a `Q4_CW` | Lo copia `FC_Salidas` a `Q6_CW` |
| Variable `M_CX` | Lo copia `FC_Salidas` a `Q6_CX` | Lo copia `FC_Salidas` a `Q4_CX` |
| `FC_Cilindros_SCL` | Salidas `Q4_CW/Q5_CZ/Q6_CX` | Salidas `Q6_CW/Q5_CZ/Q4_CX` |
| `FC_Diagnostico_Sensores` | Cuenta P4, P5 y P6 | Cuenta P4, P2 y P6, que es lo que hace el código |

### Comentarios de variables

| Variable | Comentario nuevo |
|---|---|
| `I8_Emergencia` | Seta de emergencia (NC): 1 = sana, 0 = pulsada o cable cortado |
| `M_Emergencia_OK` | Imagen de I8_Emergencia: 1 = emergencia sana |
| `Q2_MB` | Salida del motor MB de la cinta 2 (hacia el robot) |
| `Q4_CX` | Electroválvula CX: devuelve la caja de la cinta 1 a la cinta 2 (modo cíclico) |
| `Q6_CW` | Electroválvula CW: pasa la caja de la cinta 2 a la cinta 3 (solo con el brazo fuera de zona) |
| `M_CW` | Mando cilindro CW (lo copia FC_Salidas a Q6_CW) |
| `M_CX` | Mando cilindro CX (lo copia FC_Salidas a Q4_CX) |
| `Prueba_Negro` | Prueba desde el HMI: simula lectura negra del robot |
| `Prueba_Blanco` | Prueba desde el HMI: simula lectura blanca del robot |
| `Prueba_NoSeguro` | Prueba desde el HMI: simula lectura no segura del robot |

### Títulos de bloques

| Bloque | Título nuevo |
|---|---|
| `Main` [OB1] | Programa principal: solo llamadas a bloques |
| `DB_Secuencia` | Estado del proceso: etapa, última lectura y contadores |
| `FB_Principal_SCL` | Coordinación de secuencia, enclavamientos y robot |
| `FB_Comm_PC` | Cliente TCP hacia la PC del robot |
| `FC_Enlace_PC` | Intercambio de señales PLC-robot por TCP |
| `FC_Cintas_SCL` | Enclavamientos de las tres cintas |
| `FC_Cilindros_SCL` | Enclavamientos de los tres cilindros |
| `FC_Diagnostico_Sensores` | Conteo de detecciones de P4, P2 y P6 |
| `FC_Entradas` | Lectura de entradas físicas a marcas M_* |

### Comentarios dentro de los bloques

- **`FC_Entradas`:** las redes de P1 a P6, emergencia y marcha explican ahora qué señal copian. Antes decían, por ejemplo, «Red 1 Sensor P2».
- **`FC_Habilitar_Salida`:** se explicó que `FC_Salidas` lo llama seis veces y que, sin `EmergenciaOK`, la salida queda en 0.
- **`FC_HMI_Alarmas`:** se quitó «Red 3 –» y «Red 4 –» de dos títulos.
- **`FB_Principal_SCL`:** se reemplazó la descripción, que nombraba bloques antiguos. Ahora también aclara para qué son las marcas `Prueba_*`.
- **`FB_Comm_PC`:** se repararon las tildes dañadas de seis comentarios, por ejemplo «conexiÃ³n» por «conexión».

## HMI

### Pantalla Proceso

- Se reubicaron los campos y textos que se superponían, y se ajustó su ancho.
- Se quitó `CampoNegras_2`, un campo numérico que mostraba `Resultado`. El resultado se sigue viendo en texto.
- Dos textos de estado pasaron de blanco a rojo: EMERGENCIA y FALLA.

### Pantalla Ajustes

- Se quitó un campo de texto vacío, `Text field_1`.

### Textos de las etapas

| Etapa | Antes | Ahora |
|---|---|---|
| 41 | Esperando P3 | Posicionando en CZ |
| 60 | Ruta blanca | MC y MA hasta P2 |
| 61 | MC se detiene en P2 | MA hasta P1 |
| 62 | MA se detiene en P1 | Posicionando en retiro |
| 70 | Retiro manual | Fin de recorrido |

## Lo que no se cambió

- `FB_Secuencia_SCL`: etapas, transiciones y contadores.
- La lógica de los enclavamientos en `FC_Cintas_SCL` y `FC_Cilindros_SCL`.
- `FC_Seguridad`, `FC_Alarmas` y `FC_Salidas`.
- Las direcciones de entradas y salidas.
- La comunicación: IP, puerto, trama y tiempos.
- Los tiempos. `T_Robot` sigue en 60 s al arrancar y en 25 s con el botón Restaurar.
- La pantalla Pruebas y las marcas `Prueba_*`.

## Si deciden usar el proyecto corregido

1. Guardar el original como respaldo.
2. Abrir el proyecto en una carpeta de ruta corta, por ejemplo `C:\TIA\`. Con una ruta muy larga, el HMI puede dar error al compilar.
3. Cargar el PLC y el HMI juntos.
4. Comprobar en el panel la etapa, el resultado y los tres contadores: son los datos que vienen de `DB_Secuencia`.
5. Revisar los tiempos en Ajustes y Recetas.
6. Repetir en la mesa, con el docente, los casos de prueba y la parada de emergencia. Los resultados del 15 de diciembre son de la versión anterior.
7. Actualizar las diapositivas, las guías y la página web. Hoy describen el proyecto original y mencionan `FB_Secuencia` y las redes vacías.

## Cómo explicarlo en la defensa

**¿Por qué quitaron `FB_Secuencia`?** Era la primera versión en Ladder y ya nadie la llamaba. La reemplazó `FB_Secuencia_SCL`.

**¿Por qué `DB_Secuencia` es ahora un DB global?** Porque solo publica datos para el panel y las alarmas. La memoria real de la secuencia está en `FB_Principal_SCL_DB`, dentro de `Sec`.

**¿Cambió el funcionamiento?** No cambió la lógica. Falta confirmarlo con pruebas en la mesa.
