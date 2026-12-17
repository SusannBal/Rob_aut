# 07 — Hallazgo: la pantalla Ajustes no leía ni escribía los tiempos (14-dic-2026)

## Síntoma
En el panel KTP400, la pantalla **Ajustes** mostraba 00000 en los tiempos y sus botones no cambiaban el PLC. **Recetas** sí leía y escribía, sobre el mismo DB `HMI` [DB2].

## Diagnóstico (pruebas en la mesa)
- Funcionaban los tags `T_CW_ms`, `T_CZe_ms`, `T_CX_ms`, `T_Ret_ms` (offsets 30–42 del DB `HMI`).
- Fallaban `T_Lectura_ms`, `T_CZ_ms`, `T_Fin_ms`, `T_Vigilancia_ms`, `T_Robot_ms` (offsets 10–26): el panel los leía como 0 y no escribía.
- Se descartó: la pantalla Ajustes, las funciones IncreaseTag/DecreaseTag/SetTag, los formatos de los campos, el rango, el escalado, la conexión HMI_Connection_1 y los atributos de las variables del DB (todos iguales a los que funcionan). El PLC solo lee esas variables (`FB_Principal_SCL`, líneas 47–54).
- Prueba decisiva: ligar un campo de Ajustes a `T_CW_ms` leyó 1500; ligarlo a un tag HMI **nuevo** que apunta a `HMI.T_Lectura_ms` leyó 2000.
- Conclusión: los cinco objetos-tag HMI originales estaban dañados o desactualizados. Las variables del PLC estaban bien.

## Arreglo (solo en el proyecto HMI, sin tocar el PLC)
Se crearon cinco tags HMI nuevos en la Default tag table, con las mismas variables del PLC:

| Tag nuevo | Variable PLC |
|---|---|
| T_LecturaN_ms | HMI.T_Lectura_ms |
| T_CZN_ms | HMI.T_CZ_ms |
| T_FinN_ms | HMI.T_Fin_ms |
| T_VigilanciaN_ms | HMI.T_Vigilancia_ms |
| T_RobotN_ms | HMI.T_Robot_ms |

En Ajustes se re-ligaron a ellos los 5 campos E/S, los 20 botones de paso y Restaurar (Change object references). Compilación: 0 errores, 1 advertencia conocida (`Text field_1` sin texto en en-US). Los tags viejos quedan sin usar; no se borraron.

## Cambios de interfaz de ese día
- Pasos de Ajustes: −500, −250, +250, +500 ms (el 14-dic se redujeron desde ±1 s/±0,5 s, que en la mesa resultaron demasiado grandes). Recetas sigue en ±100 ms. Cambio hecho en la copia local, HMI compilado (0 errores, 1 advertencia); **falta cargarlo a `HMI_1`**.
- Los 5 campos de Ajustes usan formato 99999 (igual que Recetas).

## Resultado
Tras cargar HMI_1 al panel, los cinco campos de Ajustes cambian (confirmado por la usuaria en la mesa).

## Para la defensa
Si una variable del DB funciona desde un tag y no desde otro con la misma dirección, el fallo está en el objeto-tag del HMI. Se resuelve recreando el tag, no el PLC.



> **Actualización 14-dic-2026 (tarde, pasos por fila):** en Ajustes, las filas **P6 a lectura, P3 a cilindro CZ y P1 a punto de retiro** tienen solo dos botones, **−100 y +100 ms**; el valor también se escribe tocando el campo (E/S, formato 99999). Las filas **Límite sensor/zona** y **Espera máx. robot** conservan −500/−250/+250/+500 ms. Cambio en la copia local, HMI compilado (0 errores, 1 advertencia), **pendiente de cargar a HMI_1**. Donde esta guía dice «cuatro botones por fila», leer: filas 1–3 con dos botones, filas 4–5 con cuatro. T3.1–T3.4 se aplican según la fila (±100 en 1–3; ±250/±500 en 4–5).


> **Actualización 14-dic-2026 (campos de edición):** en las filas **P6, P3 y P1** el campo original quedó solo de **salida** (muestra el valor) y se añadió **un campo de solo entrada** a su derecha, junto a los botones −100/+100, para teclear el valor (mismo tag, formato 99999). Las filas Límite sensor/zona y Espera máx. robot no cambian. HMI compilado (0 errores, 1 advertencia), **pendiente de cargar a HMI_1**. Comprobar en el panel: al tocar el campo de entrada aparece el teclado numérico y el campo de salida muestra el mismo valor.

