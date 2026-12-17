# GRAFCET

- [`grafcet.svg`](grafcet.svg): secuencia principal (E0 a E6).
- [`grafcet_seguridad.svg`](grafcet_seguridad.svg): emergencia y fallas.

Se abren en cualquier navegador. Para el informe, imprímelos a PDF o insértalos en Word o Overleaf. Son un **borrador**: compáralo con tu croquis de papel y corrige lo que no coincida.

| Etapa | Qué pasa | Sale cuando |
| --- | --- | --- |
| E0 Reposo | Todo detenido | Marcha, emergencia liberada y `RB_Listo` |
| E1 Transporte | MB lleva la caja; P6 inicia `T_Lectura` | Vence `T_Lectura` |
| E2 Solicitud | `PLC_CajaEnLectura`, se guarda un resultado, acuse | El ABB borra su resultado |
| E3N Negra | Espera el retiro del ABB | `RB_RetiroCompleto` y `RB_FueraDeZona` |
| E3T Transferencia | CW pasa la caja de la cinta 2 a la 3 | `T_Retorno` |
| E4D / E5D Dudosa | MC hasta P3, `T_CZ`, CZ devuelve la caja | Vuelve a E1 y lee de nuevo |
| E4B / E5B Blanca | MC y MA; MC para en P2; MA hasta P1 y `T_Fin` | Normal: retiro manual. Cíclico: E6 |
| E6 Vuelta por CX | CX devuelve la caja al inicio de la cinta 2 | Vuelve a E1 sin marcha nueva |

**Pendiente con el docente (etapa amarilla):** qué hace el PLC con una caja negra en modo cíclico. El borrador la manda por la ruta blanca y no espera el retiro.
