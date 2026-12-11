> **AVISO 11-dic-2026:** nombres de salidas/entradas desactualizados. Vale la tabla de documentacion/13_HMI_INICIO_PARO_Y_NOMBRES_ACTUALES.md (Q4_CX=Q0.3, Q6_CW=Q0.5, Marcha I0.6, Seta I0.7).

# 04 · Guía del laboratorio (mesa real), desde cero

Esta guía te lleva de «llego al laboratorio» a «terminé las pruebas». Va en orden: no te saltes pasos. **Con el docente presente. Las salidas mueven motores y aire: manos y cajas fuera de la mesa antes de forzar o de dar RUN.**

IP del PLC: **192.168.125.30**. El PC debe quedar en **192.168.125.x** (por ejemplo `192.168.125.60` (la .50 es la laptop Ubuntu), máscara `255.255.255.0`, sin puerta de enlace).

---

## Parte 1 · Conectarte (de cero)

### 1.1 Cableado y red
1. Cable Ethernet del PC al PLC (o al switch de la mesa). La luz de enlace del puerto del PLC debe encenderse.
2. En Windows, abre PowerShell y escribe:
   ```powershell
   ping 192.168.125.30
   ```
   Debe decir `Respuesta desde 192.168.125.30` 4 veces. Si dice «tiempo de espera agotado»:
   - Revisa que tu adaptador Ethernet tenga IP `192.168.125.x` (Panel de control → Adaptador → Propiedades → IPv4).
   - Apaga el Wi-Fi si compite.
   - Confirma con el docente que la IP del PLC es esa.

### 1.2 Abrir el proyecto y conectar
1. Abre **TIA Portal V20** y el proyecto `Clasificacion_Cajas` (una sola instancia).
2. En el árbol: clic en `PLC_1` → barra superior **Go online** (o menú *Online → Go online*).
3. En la ventana que se abre:
   - **Type of the PG/PC interface:** `PN/IE`.
   - **PG/PC interface:** tu adaptador (por ejemplo *Realtek PCIe GbE*).
   - **Connection to interface/subnet:** `PN/IE_1`.
   - Pulsa **Start search**. Cuando aparezca el PLC con 192.168.125.30, selecciónalo y pulsa **Go online**.
4. Conectado = barra de `PLC_1` en **verde** y el modo (RUN/STOP) en el árbol.

### 1.3 Cargar tu programa (Download)
1. Clic en `PLC_1` → **Download to device** (icono de flecha hacia abajo).
2. Si aparece **Software** y **Hardware**, deja los dos. En la vista previa, **Load**.
3. Si dice que reemplazará bloques de otra persona, pregunta al docente antes (no hay respaldo del programa anterior).
4. Al terminar marca **Start all** → **Finish**. **Ojo:** el PLC pasa a RUN solo. Para la Fase A (solo lectura) ponlo en **STOP** (clic derecho en `PLC_1` → *Online & diagnostics* → botón **STOP**).

### 1.4 Tablas para trabajar
1. `PLC_1` → *Watch and force tables* → **Add new watch table** (`Mesa_Entradas`) y otra `Mesa_Salidas`. Para las salidas usa también la **Force table**.
2. En `Mesa_Entradas` escribe en la columna *Address*: `%I0.0` a `%I0.7`. Pulsa **Monitor all** (gafas). Los valores aparecen en vivo.
3. En la **Force table** escribe las salidas **con :P**: `%Q0.0:P` … `%Q0.5:P` (con `:P` fuerzas el terminal físico aunque el programa no lo pida).

---

## Parte 2 · Pruebas en la mesa

### Fase A · Entradas (solo lectura, PLC en STOP)
| # | Qué haces | Qué debes ver |
| --- | --- | --- |
| A1 | Sin tocar nada, mira `%I0.0` a `%I0.7` | Anota el estado de reposo de cada una |
| A2 | Pasa una caja por cada sensor P1 a P6 | Cambia `%I0.0` (P1) … `%I0.5` (P6), uno por sensor |
| A3 | Pulsa **marcha** (verde, NA) | `%I0.6` pasa 0 → 1 |
| A4 | Pulsa **emergencia** (seta, NC) | `%I0.7` pasa 1 → 0 |
| A5 | Pregunta al docente si la seta corta físicamente la potencia | Anota la respuesta |

**Estado ya comprobado en la visita anterior:** sensores P1–P6 ok; marcha en `%I0.6` y seta en `%I0.7` (por eso en la tabla de variables `I7_Marcha` = `%I0.6` e `I8_Emergencia` = `%I0.7`). Repítelo rápido para confirmar tras la carga.

### Fase B · Salidas (forzando, sin cajas)
Forzar: en la Force table escribe `TRUE` en la fila de `%Q0.x:P`, activa la casilla y pulsa **Start forcing** (el icono F). Para soltar: **Stop forcing**. **Siempre una a la vez**, 3 segundos, y la apagas.

| Salida | Anota qué se mueve | Sentido / nota |
| --- | --- | --- |
| `%Q0.0` | Motor cinta 1 (MA) | Hacia el extremo de descarga |
| `%Q0.1` | **Confirmar** qué cinta gira | La tabla de campo dice cinta 3 (MC), **vibra sin arrancar** |
| `%Q0.2` | **Confirmar** qué cinta gira | La tabla de campo dice cinta 2 (MB), **avanza a saltos** |
| `%Q0.3` | **Confirmar** el cilindro | Hallazgo: transfiere cinta 1 → 2 (esa es la función de **CX**) |
| `%Q0.4` | Cilindro CZ | Cinta 3 → 2 |
| `%Q0.5` | **Confirmar** el cilindro | Hallazgo: transfiere cinta 2 → 3 (esa es la función de **CW**) |

**Pendiente a decidir con esta prueba:** según lo observado, el programa tiene CW en `Q0.3` y CX en `Q0.5`, y la mesa los tiene al revés. Y dudamos de `Q0.1`/`Q0.2` para MB/MC. Cuando confirmes cuál cinta se mueve con cada una, cambia las **direcciones** en la tabla de variables del PLC (no los nombres):
- `Q4_CW` → `%Q0.5` y `Q6_CX` → `%Q0.3`.
- Si se confirma el cruce de motores: `Q2_MB` → `%Q0.2` y `Q3_MC` → `%Q0.1`.
Luego **Compile**, ponlo en STOP, **Download**, y **Stop forcing** de todo. Avísame y actualizo todas las guías con el mapa final.

**Fallas de hardware para el docente (no son del programa):** cinta 3 vibra sin arrancar (parece falta una fase), cinta 2 avanza a saltos.

**Antes de seguir:** **Stop forcing** y comprueba que la Force table quedó vacía. Un forzado que se queda activo mueve la mesa aunque cambies de programa.

### Fase C · Tiempos (mide y calibra)
1. **Cilindros:** no tienen final de carrera. Fuerza cada uno y mide con cronómetro cuánto tarda en extender y en retraer.
2. **Cintas:** con una caja, mide de MB a P6, de P6 a CW, de CW a P2 y de P2 a P1.
3. Pon los valores en el **DB `HMI`** (en línea, columna *Monitor value* / *Start value*): `T_Lectura_ms`, `T_CZ_ms`, `T_Fin_ms`, `T_Vigilancia_ms`, `T_Robot_ms`. Los otros cuatro (`T_CW`, `T_CZ_empuje`, `T_CX`, `T_Retorno`) en `DB_Ajustes`. Deja margen razonable (+30 %).
4. Anota los valores definitivos en `protocolo_pruebas.csv`.

### Fase D · Protocolo con el programa en RUN
Primero: PLC en RUN, `RB_Listo` = TRUE (forzado o por el enlace con el robot). **Sin `RB_Listo` la marcha no arranca.**

Orden: P01 marcha y lectura → P02 negra → P03 blanca → P04 no segura repetida → P05 cíclico → P06 desactivar cíclico → P08 robot no listo → P07 robot no responde → P13 caja ausente → P14 CW inhibido → P15 enclavamientos → P11 resultados simultáneos → P10 pérdida de `RB_Listo` → P09 pérdida de Ethernet → **P12 emergencia y rearme (al final)**.

Registra para cada caso: resultado observado, conformidad, fecha, responsable y evidencia (foto o video) en `protocolo_pruebas.csv`, columnas MESA.

**P07 y P09 requieren** el bloque de comunicación TCP, que **todavía no existe** (`TCON/TSEND/TRCV`). Sin él, solo puedes simularlos forzando `RB_*` a mano.

### Fase E · Robot y HMI
- Con el robot ABB y el PC Ubuntu con ROS: verifica `RB_Listo`, `RB_ResNegro`, `RB_ResBlanco`, `RB_RetiroCompleto` y `RB_FueraDeZona` con el enlace real.
- Con el KTP400 Basic: carga la HMI y prueba Marcha, Cíclico, Reconocer, alarmas y ajustes (`05D`, apartado 7.5).

---

## Antes de irte
1. **Stop forcing** y Force table vacía.
2. PLC en **STOP** y salidas apagadas (o en RUN con la mesa libre, según el docente).
3. Guardar el proyecto (**Ctrl+S**) y exportar los bloques modificados a PDF.
4. Fotos de la tabla de variables final y de los tiempos calibrados.
5. Avisar al docente de las dos fallas de cintas.

## Preguntas abiertas para el docente
- ¿La seta corta la potencia físicamente?
- ¿Qué bloque de comunicación y qué puerto/rol (cliente o servidor) se usa con el robot?
- ¿Qué funciones admite el KTP400 Basic (alarmas, gráficos, scripts)?
- ¿Se puede sobrescribir el programa que había en el PLC?
