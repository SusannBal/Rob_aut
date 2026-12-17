# 02 · Pruebas realizadas y validadas en PLCSIM (6-dic-2026)

## Cómo se hicieron

- **PLC simulado**: PLCSIM V20, `Instance_1`, S7-1200, IP 192.168.125.30. Programa cargado desde TIA Portal.
- **Observación**: en TIA, `Watch table_1` en modo online (Ctrl+T) con `Etapa`, `AlarmaActiva`, `Q0.0` a `Q0.5`, bits de `DB_Robot` y `DB_Secuencia`.
- **Estímulos**:
  - Entradas físicas (`I0.x`: sensores P1 a P6, emergencia `I0.6`): casillas de la **SimTable de PLCSIM** (TIA no puede forzar el proceso de imagen de entradas).
  - Bits de HMI (`HMI_Marcha`, `HMI_Ciclico`, `HMI_Reconocer`) y del robot (`RB_*`): columna *Modify value* de la tabla de TIA, seguida de *Modify now*.
- **Tiempos**: `T_Vigilancia` y `T_Robot` se pusieron en `T#1M` online en `DB_Ajustes` para tener tiempo de operar a mano. No se guardan en el programa.
- **Flancos**: `HMI_Marcha`, `HMI_Reconocer` y los sensores necesitan bajar y subir; mantenidos en TRUE no repiten.

## Resultados

| N.º | Prueba | Cómo se hizo | Resultado observado | Estado |
| --- | --- | --- | --- | --- |
| 1 | Emergencia al arrancar | `I0.6` = FALSE en SimTable | `Etapa` = 98, `AlarmaActiva` = TRUE | Validada |
| 2 | Reconocer con emergencia sana | `I0.6` = TRUE, pulso en `HMI_Reconocer` | 98 → 0, alarma limpia | Validada |
| 3 | Marcha | `RB_Listo` = TRUE, pulso en `HMI_Marcha` | 0 → 10 | Validada |
| 4 | Lectura en P6 | pulso en P6 | 10 → 11 → 20, MB (`Q0.1`) activo en 10 | Validada |
| 5 | Resultado blanco | `RB_ResBlanco` en 20, luego FALSE | 21 → 31 → 60 | Validada |
| 6 | Ciclo blanco completo | tiempos en 1 min, `RB_ResBlanco`, luego P2 y P1 | 10, 11, 20, 21, 31, 32, 60, 61, 62, 70, 0; MA (`Q0.0`) activa en 61 | Validada |
| 7 | Ciclo negro normal | `RB_ResNegro`, luego `RB_RetiroCompleto` y `RB_FueraDeZona` | 10, 11, 20, 21, 30, 0 | Validada |
| 8 | Resultado no seguro | `RB_ResBlanco` y `RB_ResNegro` a la vez; luego ambos FALSE; luego P3 | 20, 21, 40 (MC activo); con P3 CZ (`Q0.4`) en 50 y vuelve a 10 | Validada |
| 9 | Modo cíclico | `HMI_Ciclico` = TRUE, negra, luego P2 y P1 | 21, 60 (la negra sigue la ruta blanca), CX (`Q0.5`) en 71, vuelve a 10 sin marcha nueva | Validada |
| 10 | Falla por robot que no responde | marcha y P6, sin respuesta del robot | `T_Robot` vence → 99 + `AlarmaActiva` | Validada |
| 11 | Alarma de vigilancia | no dar P6 en etapa 10 | `T_Vigilancia` vence → 99 + `AlarmaActiva` | Validada |
| 12 | Reconocer falla | `RB_Listo` = TRUE, pulso en `HMI_Reconocer` | 99 → 0 | Validada |

## Observaciones de método

- Si el pulso de `HMI_Reconocer` se deja en TRUE, sigue borrando alarmas: hay que bajarlo.
- En la tabla de TIA, tras editar una celda hay que pulsar *Modify now* antes de editar la siguiente; la edición se hace con doble clic.
- Los cambios online de tiempos se pierden al volver a cargar el bloque.
- La conexión TIA↔PLCSIM se cae a veces; se reconecta y se repite el paso.
- Los resultados están en `tia/DISENO_REPARTO_SECUENCIA.md` (sección «Pruebas en PLCSIM») y siguen sin sellar en `protocolo_pruebas.csv`.
