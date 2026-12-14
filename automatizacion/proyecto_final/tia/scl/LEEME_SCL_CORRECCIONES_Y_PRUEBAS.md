# SCL de la secuencia: que se corrigio y que probar

Se mantiene el enunciado 4.8: valvulas **monoestables**, sin finales de carrera, cilindros por tiempo. Nada se cambio de eso.

## v0.3 (13-dic-2026): correcciones de `FB_Secuencia_SCL` (referencia: `Clasificacion_Cajas_TCP_20261213_2252.zap20`)

Cambios (la interfaz no cambia; `FB_Principal_SCL`, `FC_Cintas_SCL` y `FC_Cilindros_SCL` no se tocaron):
1. `#EtapaAnt := #Etapa;` se guarda justo despues de `#tVig(...)` (antes al final): `tVig` se reinicia en 60 -> 61.
2. Etapa 98: con `Falla_*` pendiente vuelve a 99 (no se borran); etapa 0 exige ninguna falla para arrancar.
3. Etapa 11: MB no se ordena en el scan en que vence `tLect`. Etapa 20: solo evalua resultados si la solicitud ya se publico. `PLC_CajaEnLectura` se publica un scan despues de entrar a 20, solo con `nRes = 0`, y se auto-retiene.
4. Documentado: el empuje rechazado de CZ/CX no es alcanzable; CW lo cubre `tVig`.
La version anterior esta en `respaldo_20261213_antes_correccion/`. Compilacion completa: 0 errores, 50 advertencias (analizadas en `guias_laboratorio/05_INFORME_AUDITORIA_PLC_HMI.md`, 14.1).
Nota: el comentario `ASUNCION` de la etapa 21 (negra en ciclico sigue la ruta blanca) quedo confirmado por el docente el 14-dic; el texto del comentario aun no se actualizo para no desalinear el fuente del bloque cargado.
## Archivos (carpeta `tia/scl/`)
| Archivo | Que hace |
| --- | --- |
| `FB_Secuencia_SCL.scl` | Maquina de estados completa (etapas 0..99), temporizadores, fallas. Reemplaza FB_Tiempos, FC_Fallas, FC_Fase1/2/3 y FC_Ordenes del Ladder. |
| `FC_Cintas_SCL.scl` | Enclavamientos de MA/MB/MC. |
| `FC_Cilindros_SCL.scl` | Enclavamientos de CW/CZ/CX (CW exige RB_FueraDeZona). |
| `../DB_Ajustes.scl` | Tiempos (sin cambios). |

Siguen en Ladder: FC_Entradas, FC_Seguridad, FC_Alarmas, FC_Salidas. Conectar en OB1:
`FB_Secuencia_SCL` -> `FC_Cintas_SCL` / `FC_Cilindros_SCL` -> `FC_Salidas`. Las salidas `Falla_*` alimentan FC_Alarmas (antes `AlarmaVigilancia/Comunicacion`).

## Que corregi respecto de `FB_Secuencia.scl` (borrador)
1. **Vigilancia**: el temporizador seguia contando al pasar de etapa 60 a 61 y podia dar falla falsa con la caja avanzando bien. Ahora se reinicia en cada cambio de etapa.
2. **Blancas en ciclico**: antes solo contaba en modo normal. Ahora cuenta en ambos (enunciado sec. 6 pide contadores de negras, blancas y recirculaciones sin distinguir modo; el borrador contaba solo en normal).
3. **Modo ciclico fijado al pedir la lectura** (`CicloGuardado`): si el operador cambia el selector entre la lectura y el acuse, la caja negra ya no toma la rama equivocada (era el supuesto 11 de DISENO_LADDER).
4. **Fallas separadas** (`Falla_Vigilancia`, `Falla_Robot`, `Falla_Enlace`) en vez de dos alarmas mezcladas.
5. **Rearme de emergencia y falla** limpian `Resultado`, para no arrastrar una lectura vieja.
6. **Etapas con nombre** (constantes `E_*`) y comentarios por etapa; mismo comportamiento del resto.
7. Los enclavamientos (cinta vs cilindro) salieron a FC_Cintas/FC_Cilindros, donde se auditan.

## Estado en TIA (2026-12-09)
Importados con "External source files > Generate blocks from source" y compilados en PLC_1: FB_Secuencia_SCL (FB3), FC_Cintas_SCL (FC17), FC_Cilindros_SCL (FC16). 0 errores; FB_Secuencia_SCL da 37 advertencias que el panel no detalla (pendiente de revisar). Todavia NO conectado en OB1 ni probado en PLCSIM.
Importante: el modo ciclico se lee en vivo en la etapa 70 (enunciado 4.7: si se desactiva durante el recorrido, la caja termina el ciclo y se detiene en el retiro); PLC_ModoCiclico usa el valor fijado solo mientras el robot lee o retira.

## Tiempos desde Ajustes y Recetas del HMI

`FB_Principal_SCL` copia ahora los cinco tiempos de Ajustes (`T_Lectura_ms`, `T_CZ_ms`, `T_Fin_ms`, `T_Vigilancia_ms`, `T_Robot_ms`) a `DB_Ajustes`, limitando sus rangos antes de convertirlos a `TIME`. Los valores iniciales de `DB_Ajustes` se alinean con los valores iniciales del DB `HMI`: 2000, 1000, 4600, 25000 y 15000 ms. Los cuatro tiempos de cilindros siguen entrando por el mapeo existente.

## Como ajustar T_CW, T_CZ_empuje, T_CX y T_Retorno
1. Mesa despejada y docente presente. Go online; abrir DB_Ajustes y la tabla de observacion (o la pantalla Ajustes del HMI).
2. Con la secuencia en marcha, poner T_CW = 1,5 s (valor inicial del enunciado) y mirar el vastago de CW: si no llega a empujar la caja a la cinta 3, subir de a 0,25 s; si empuja de mas, bajar.
3. Igual con T_CZ_empuje y T_CX.
4. T_Retorno: dejar 1 s y comprobar que el vastago ya volvio antes de arrancar la cinta; si no, subir. Anotar los valores finales en el informe.
5. Los tres de posicionamiento (T_Lectura, T_CZ, T_Fin) se ajustan mirando donde se detiene la caja respecto de CW, CZ y MA.

## Pruebas (PLCSIM antes de la mesa)
1. Reposo: Etapa = 0, ninguna salida. Marcha sin RB_Listo no arranca.
2. Blanco: marcha, P6, esperar T_Lectura, RB_ResBlanco; ver etapas 10,11,20,21,31,32,60,61,62,70,0 y CntBlancas = 1.
3. Negro normal: RB_ResNegro; etapa 30; subir RB_RetiroCompleto y RB_FueraDeZona; CntNegras = 1.
4. No seguro: RB_ResNoSeguro; etapas 31,32,40,41,50,51,10; CntRecirc = 1.
5. Dos resultados a la vez: debe tratarse como no seguro.
6. Ciclico: blanco termina en 70 -> 71 -> 72 -> 10 (CX); negro no espera retiro.
7. Cambiar el selector ciclico entre etapa 20 y 21: la ruta no debe cambiar.
8. CW con RB_FueraDeZona = 0: M_CW no se activa y a los T_Vigilancia pasa a etapa 99.
9. Vigilancia: no dar P6 en etapa 10 durante T_Vigilancia; debe ir a 99 con Falla_Vigilancia; reconocer la limpia.
10. Robot mudo: no responder en etapa 20; a T_Robot, 99 con Falla_Robot.
11. Bajar RB_Listo en marcha: 99 con Falla_Enlace. Emergencia en cualquier etapa: 98 y todas las salidas en 0.
12. Enclavamiento: forzar MB_Orden y CX_Orden juntos; no debe energizarse ninguno de los dos mandos de cinta/cilindro a la vez.

## En la mesa (con el docente)
- Confirmar que la valvula es monoestable (cae al quitar energia).
- Ajustar T_CW, T_CZ_empuje, T_CX y T_Retorno hasta que el cilindro termine el recorrido y retorne antes de la siguiente etapa.
- Verificar direcciones I/Q (MAPA_ES_VERIFICADO.md), en particular CW/CX cruzados y emergencia I0.6/I0.7.

