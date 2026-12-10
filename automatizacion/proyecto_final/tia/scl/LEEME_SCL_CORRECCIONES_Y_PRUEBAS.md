# SCL de la secuencia: que se corrigio y que probar

Se mantiene el enunciado 4.8: valvulas **monoestables**, sin finales de carrera, cilindros por tiempo. Nada se cambio de eso.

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
2. **Blancas en ciclico**: antes solo contaba en modo normal. Ahora cuenta en ambos (enunciado 5.5: contador de cajas blancas). Confirmar con el docente.
3. **Modo ciclico fijado al pedir la lectura** (`CicloGuardado`): si el operador cambia el selector entre la lectura y el acuse, la caja negra ya no toma la rama equivocada (era el supuesto 11 de DISENO_LADDER).
4. **Fallas separadas** (`Falla_Vigilancia`, `Falla_Robot`, `Falla_Enlace`) en vez de dos alarmas mezcladas.
5. **Rearme de emergencia y falla** limpian `Resultado`, para no arrastrar una lectura vieja.
6. **Etapas con nombre** (constantes `E_*`) y comentarios por etapa; mismo comportamiento del resto.
7. Los enclavamientos (cinta vs cilindro) salieron a FC_Cintas/FC_Cilindros, donde se auditan.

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
