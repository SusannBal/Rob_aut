# Guía 01 · Qué pide el proyecto final de clasificación de cajas

El equipo debe demostrar en la mesa que el S7-1200 controla **una caja metálica por ciclo**, que el robot (controlado por la PC Ubuntu con ROS) comunica el resultado por Ethernet y que el operador puede seguir el recorrido en el HMI. Hay dos entregas académicas distintas. La visita a INDAEN documentó la instalación y produjo una oferta. El proyecto final exige un PLC programado, la comunicación funcionando, el HMI animado y pruebas observadas. **El 20/11/2026 es la fecha de emisión del enunciado. La fecha de entrega y de demostración la fija el docente.** [Enunciado final, pp. 1, 3 y 11](../enunciados/Proyecto_Final_Clasificacion_Cajas.pdf) · [Guía de visita, pp. 3 y 9–10](../enunciados/Laboratorio_Visita_Tecnica_INDAEN.pdf)

## 1. Recorrido que debe verse en la demostración

| Momento o resultado | Qué debe ocurrir |
| --- | --- |
| Inicio | Una caja junto a MB, las tres cintas detenidas, los tres cilindros retraídos, emergencia liberada, robot listo y enlace Ethernet con la PC del robot disponible. El pulsador verde inicia el ciclo. |
| Llegada al robot | La cinta 2 (MB) pasa por P4, P5 y P6. Al detectar P6 comienza el tiempo de posicionamiento. MB se detiene frente a CW y el PLC solicita la lectura. |
| Negro en modo normal | El ABB retira la caja. El ciclo termina después de la confirmación de retiro y salida del brazo de la zona. La siguiente caja requiere otra marcha. |
| Lectura no segura | Con el brazo fuera de zona, CW transfiere de cinta 2 a 3 y retorna. MC mueve la caja hasta P3. Tras el tiempo de posicionamiento, MC se detiene y CZ devuelve la caja a la cinta 2 **entre P4 y P5**. MB lleva la caja por P5 y P6 a una nueva lectura. Repetir mientras la lectura sea dudosa. |
| Blanco en modo normal | CW transfiere la caja a cinta 3. Arrancan **MC y MA juntas**. En P3 la caja continúa con CZ retraído. En P2 se detiene MC y continúa MA. P1 inicia el tiempo de parada final. La caja queda junto a MA para retiro manual. |
| Modo cíclico | El HMI selecciona el modo y el PLC lo comunica al ABB. El robot conserva la caja en la línea. Al final de cinta 1, CX la devuelve al inicio de cinta 2 y se repite el ciclo sin otra marcha. Si se desactiva el modo durante el recorrido, la caja termina el ciclo y se detiene en el punto de retiro. |

El texto indica que el ABB no retira cajas en modo cíclico y describe la ruta por CX dentro de la rama blanca. No explicita cómo procesa el PLC un resultado **negro** recibido con ese modo activo. Para cerrar el GRAFCET, acordar con el docente la transición de ese caso y documentarla en el protocolo. [Enunciado, pp. 4–7](../enunciados/Proyecto_Final_Clasificacion_Cajas.pdf#page=4)

### Parámetros de tiempo

| Temporizador | Disparo y efecto | Valor de partida |
| --- | --- | --- |
| `T_Lectura` | P6 → seguir hasta posición de lectura → parar MB | Ajustar en la mesa |
| `T_CZ` | P3 en recirculación → posicionar frente a CZ → parar MC | Ajustar en la mesa |
| `T_Fin` | P1 → posicionar junto a MA → parar MA | Ajustar en la mesa |
| `T_CW`, `T_CZ_empuje`, `T_CX` | Duración del empuje del cilindro correspondiente | 1,5 s |
| `T_Retorno` | Espera tras el empuje para que el cilindro retroceda | 1 s |
| `T_Vigilancia` | Vigilancia por cinta desde su arranque hasta el sensor esperado | 10 s |
| `T_Robot` | Desde la solicitud de lectura hasta la respuesta | 15 s |

Son referencias iniciales. La sección 4.8 pide ajustar los temporizadores en la mesa y dejarlos configurables desde el HMI. La lista de requisitos del HMI destaca expresamente los tres tiempos de posicionamiento. Los cilindros carecen de finales de carrera conectados al PLC. La animación del HMI puede reflejar la etapa temporizada y la orden, sin presentarlas como medición de la posición real. [Enunciado, pp. 7 y 9](../enunciados/Proyecto_Final_Clasificacion_Cajas.pdf#page=7)

## 2. PLC, enlace con el ABB, HMI y seguridad

El S7-1200 CPU 1212C AC/DC/relé ejecuta el programa en TIA Portal, **en Ladder (Actualizado 4-dic: la rúbrica exige Ladder, en bloques separados)**. Sus ocho entradas digitales y seis salidas a relé corresponden a la mesa. Los tres módulos de ampliación quedan fuera de esta aplicación. Guardar etapa, modo, resultado aceptado, ruta y variables del HMI en bloques de datos (sin direcciones absolutas en la lógica). [Enunciado, pp. 3, 5 y 10](../enunciados/Proyecto_Final_Clasificacion_Cajas.pdf#page=3)

**Comunicación PLC–robot por Ethernet (Actualizado 4-dic; reemplaza PROFINET).** El robot no es un dispositivo PROFINET: lo controla una PC con Ubuntu y ROS (nodo en Python). El PLC se comunica por Ethernet con esa PC, con un protocolo que elige el grupo (TSEND_C / TCP o UDP abierto, Modbus TCP o acceso S7 desde Python). Red por cable, sin Wi-Fi ni router: PC Ubuntu/robot 192.168.125.1, PLC 192.168.125.30, HMI 192.168.125.67 (las computadoras del grupo usan otras 192.168.125.x). Equipo fijo: CPU 1212C AC/DC/relé firmware V4.6; HMI KTP400 Basic 6AV2 123-2DB03-0AX0 v17.0.0.0; TIA Portal V20 o V21 parchado. Para la entrega se registran el diagrama de red, el protocolo con IP y puerto, y las señales en un DB propio. El switch Allen-Bradley conecta el PLC, la PC Ubuntu, el HMI y la PC de ingeniería. [Resumen de la clase del 4-dic](../../../03_material_de_clase/automatizacion/extraido_clase/RESUMEN_CLASE_04DIC.md) · [Enunciado, pp. 5, 7–8 y 11](../enunciados/Proyecto_Final_Clasificacion_Cajas.pdf#page=7)

| Sentido | Señales exigidas |
| --- | --- |
| PLC → robot (PC Ubuntu/ROS) | `PLC_CajaEnLectura`, `PLC_ModoCiclico`, `PLC_ResultadoRecibido`, `PLC_Emergencia` |
| Robot (PC Ubuntu/ROS) → PLC | `RB_Listo`, `RB_ResNegro`, `RB_ResBlanco`, `RB_ResNoSeguro`, `RB_RetiroCompleto`, `RB_FueraDeZona` |

El PLC activa la solicitud con la caja detenida. El ABB responde con un único resultado. El PLC lo guarda, activa el acuse y baja la solicitud. El ABB borra su resultado y el PLC baja el acuse antes de repetir el intercambio. Dos resultados simultáneos se tratan como lectura no segura. La pérdida del enlace o de `RB_Listo` impide el arranque o detiene la mesa y genera la alarma de comunicación. Si vence `T_Robot` sin respuesta, la secuencia pasa a falla. [Enunciado, p. 8](../enunciados/Proyecto_Final_Clasificacion_Cajas.pdf#page=8)

**HMI.** Dibujar la mesa desde arriba con las tres cintas, tres cilindros, seis sensores y posición del robot. Mostrar sensores ocupados/libres, motores en marcha/detenidos, válvulas energizadas, recorrido de la caja y animación de los vástagos. Incluir etapa, última lectura, contadores de negras, blancas y recirculaciones, selector normal/cíclico, reconocimiento de fallas y ajuste de tiempos. Registrar las alarmas de emergencia, fallo de comunicación y vigilancia vencida. El docente define si se usa un panel o WinCC en simulación. El KTP400 anterior conserva un proceso de bombeo. [Enunciado, pp. 8–9](../enunciados/Proyecto_Final_Clasificacion_Cajas.pdf#page=8) · [Informe de visita, revisión 03, pp. 12–16 del PDF](../visita_indaen/Informe_02/01_Informe/VEVAS_INDAEN_Informe_LaTeX.pdf#page=12)

**Seguridad.** La emergencia tiene prioridad sobre cualquier etapa. La consigna exige contacto NC, paro de motores, desenergización de válvulas, aviso al robot y retorno a reposo. La reanudación requiere desenclavar, retirar la caja bajo las condiciones indicadas por el docente, reconocer la alarma y dar una marcha nueva. Un cilindro solo puede empujar con ambas cintas involucradas detenidas. Ninguna cinta puede arrancar con un cilindro extendido y CW necesita `RB_FueraDeZona`. El docente define el corte cableado o relé de seguridad y supervisa las pruebas con tensión y el robot. El aviso de emergencia por Ethernet es una señal de proceso. [Enunciado, pp. 1 y 9–10](../enunciados/Proyecto_Final_Clasificacion_Cajas.pdf#page=9) · [Guía de visita, pp. 3–4 y 8](../enunciados/Laboratorio_Visita_Tecnica_INDAEN.pdf#page=3)

## 3. Qué se puede reutilizar de la visita

Las páginas de la revisión 03 citadas aquí corresponden al **contador del visor PDF**. El libro Excel contiene el mismo levantamiento en las hojas `Entradas`, `Salidas`, `Inventario`, `Evidencias` y `Pendientes`. La hoja `Oferta` presupuestó trabajos futuros. [Informe de visita, revisión 03](../visita_indaen/Informe_02/01_Informe/VEVAS_INDAEN_Informe_LaTeX.pdf) · [Libro de trabajo](../visita_indaen/Informe_02/02_Excel/VEVAS_INDAEN.xlsx)

| Tema | Evidencia que ya tenemos | Qué debe comprobar o producir el equipo |
| --- | --- | --- |
| Inventario | PLC, HMI, switch, cintas, componentes eléctricos y neumáticos. Fotos y placas en Rev. 03, pp. 9–12 y 24–40. | Asociar cada foto seleccionada a su función en la mesa. Completar referencias y ubicaciones donde sean relevantes. |
| Seis sensores | I0.0–I0.3 anotados como inductivos, I0.4 como OMRON E3FB-TP11 con sufijo por precisar, e I0.5 como fotoeléctrico con reflector. El croquis original dejó en blanco el texto de I4. Rev. 03, pp. 6–7, 38 y 40. | Vincular físicamente P1–P6 a sus direcciones, anotar borneras, continuidad y estados en reposo/actuación. El libro marca los estados «No medido» en las ocho entradas. |
| Botonera | El final espera I0.6 emergencia NC e I0.7 marcha NA. El grupo registró I0.6 pulsador verde/reset e I0.7 emergencia. Rev. 03, pp. 7 y 9. | Verificar ambas entradas y el corte correspondiente con el docente. Aclarar si el verde cumple marcha o rearme y acordar cómo implementar la marcha exigida. |
| Motores | La foto rotula Q0.0 próximo al robot, Q0.1 izquierdo delantero y Q0.2 izquierdo posterior. La tabla propone MA/MB/MC en ese orden. Rev. 03, pp. 8 y 40. | Seguir el relé y el contactor de cada motor. Registrar cinta accionada y sentido observado. Contrastar Q0.0 con el plano funcional, que ubica MA en el punto de retiro. |
| Cilindros | Q0.3 izquierdo, Q0.4 central y Q0.5 junto al robot según la corrección del equipo. La foto original repite Q0.3 junto al robot. La tabla propone CW/CZ/CX en ese orden. Rev. 03, pp. 8–9 y 39. | En el enunciado CW está junto al robot y CX junto al retiro, en el extremo opuesto. Trazar válvula, relé y movimiento para resolver la discrepancia. Verificar tipo de válvula, número de bobinas y retorno. |
| Robot, red y HMI | La visita documenta el ABB IRC5 y antecedentes con RWS/EGM; el panel existente tiene un respaldo del proceso anterior. Rev. 03, pp. 12–17. | Montar el nodo ROS en la PC Ubuntu (Actualizado 4-dic: ya no PROFINET), probar el intercambio Ethernet real, identificar cómo leerá y retirará cajas, y elaborar el sinóptico nuevo. |
| Pruebas y planos | La revisión incluye fotos rotuladas y un plan de aceptación. Los planos A son anteriores, los D contienen asociaciones por confirmar y los G son borradores con discrepancias. Rev. 03, pp. 17–18, 21–23 y 41–49. | Registrar resultados en la mesa. El G-03 dibuja I0.5 como reserva, en conflicto con el registro de I0.5 como sensor reflectivo. Usar el mapa confirmado para programar y anexar los planos corregidos. |

## 4. Entregables y evaluación

El grupo presenta **un informe PDF por LMS y una demostración funcional en la mesa**. La portada incluye asignatura, título, integrantes, grupo y fecha. Seguir el orden de entregables y explicar qué acredita cada imagen. La guía de visita y su cotización aportan antecedentes; la rúbrica que califica este proyecto es la de la página 11 del enunciado final. [Entrega y rúbrica oficiales](../enunciados/Proyecto_Final_Clasificacion_Cajas.pdf#page=11)

| Orden | Entregable | Cómo cerrarlo |
| --- | --- | --- |
| 1 | Tabla de componentes de mesa y tablero | Partir de `Inventario` y añadir fotos identificadas. |
| 2 | Tablas de E/S verificadas | Incorporar continuidad y resultados funcionales. Identificar señales de red y variables internas aparte de las E/S físicas. |
| 3 | GRAFCET completo | Incluir arranque, tres resultados, recirculación, modo cíclico, emergencia y recuperación. |
| 4 | Programa PLC exportado desde TIA Portal | Comentar por segmentos y explicar transiciones, temporizadores y enclavamientos. |
| 5 | Configuración de la comunicación Ethernet (Actualizado 4-dic) | Adjuntar diagrama de red con IP, protocolo (puerto y parámetros), tabla de señales del DB y código del nodo ROS. Mostrar una solicitud y su acuse durante la demo. |
| 6 | Pantallas HMI | Capturar el sinóptico, los ajustes y las alarmas del proceso de clasificación. |
| 7 | Protocolo de pruebas | Abrir una fila por caso obligatorio: negro, blanco, no seguro, modo cíclico, emergencia y fallo de comunicación. Anotar esperado, observado y conformidad. |
| 8 | Video corto | Registrar la demostración con el recorrido de la caja y los estados relevantes. El enunciado no fija duración exacta. |
| 9 | Problemas, soluciones y conclusiones | Documentar las diferencias resueltas, la evidencia que justificó la corrección y cualquier limitación que permanezca. |

**Rúbrica oficial (Actualizado 4-dic; reemplaza la tabla anterior de 100 pts).** Total 100: 40 pts de Parte 1 (revisión previa, sobre lo entregado en el LMS) y 60 pts de Parte 2 (defensa). Entrega: **15-dic 23:59 al LMS**. Detalle en la [rúbrica oficial (PDF)](../../../03_material_de_clase/automatizacion/R%C3%BAbrica%20de%20evaluaci%C3%B3n%20del%20Proyecto%20Final%20%E2%80%93%20Gu%C3%ADa%20para%20estudiantes%20%28IMT-343%29.pdf).

| Bloque | Qué se califica | Tipo | Pts |
| --- | --- | --- | ---: |
| A. Programa del PLC | Estructura (OB1 solo llama a bloques; bloques separados para secuencia, cintas, cilindros, robot y alarmas; FB con DB de instancia, FC sin memoria), variables y nomenclatura (sin direcciones absolutas en la lógica, señales PLC_/RB_ en un DB propio), lógica de la secuencia, seguridad y enclavamientos. En Ladder. | Grupal | 16 |
| B. HMI | Sinóptico y pantallas, variables y mandos, estados y colores, animaciones, información de proceso y alarmas | Grupal | 10 |
| C. Comunicación PLC–robot (Ethernet / ROS) | Enlace Ethernet con la PC Ubuntu y handshake programado | Grupal | 4 |
| D. Informe | Formato, E/S verificadas, documentación técnica, pruebas y conclusiones | Grupal | 10 |
| E. Funcionamiento en la mesa | 5 casos de 4 pasos (negra, blanca, no segura, cíclico, emergencia) | Grupal | 20 |
| F. Preguntas individuales | 2 preguntas y 1 tarea en vivo, más dominio técnico | Individual | 40 |
| **Total** | | | **100** |

En la Parte 1 cada criterio tiene 5 indicadores: 5 de 5 = 100 %, 4 de 5 = 75 %, 2 o 3 de 5 = 50 %, 0 o 1 = 0 %.

**Primer paso del equipo.** Llevar las hojas `Entradas` y `Salidas` a la mesa y completar el contraste físico con el docente. En paralelo se puede dibujar el GRAFCET usando nombres funcionales (P1–P6, MA/MB/MC, CW/CZ/CX) y preparar los seis casos de prueba. Con el mapa confirmado, completar la asignación en TIA, ensayar el enlace con el ABB e incorporar las observaciones al informe final. [Enunciado, pp. 10–11](../enunciados/Proyecto_Final_Clasificacion_Cajas.pdf#page=10)
