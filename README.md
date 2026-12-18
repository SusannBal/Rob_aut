<a name="inicio"></a>

<div align="center">
  <img src="01_automatizacion/01_entrega_final/05_portada/vevas.svg" width="100%" alt="VEVAS · Automatización y Robótica. Clasificación de cajas por color con el ABB IRB 120. UCB Tarija, II-2026.">
  <p>
    <a href="https://drive.google.com/drive/folders/1VkIqxSKschjMBErEfGdqFhFEB3Rt1X3q"><img src="01_automatizacion/01_entrega_final/05_portada/video.svg" alt="Ver video en Google Drive" width="137"></a>
    <a href="#automatizacion"><img src="01_automatizacion/01_entrega_final/05_portada/automatizacion.svg" alt="Automatización" width="184"></a>
    <a href="#robotica"><img src="01_automatizacion/01_entrega_final/05_portada/robotica.svg" alt="Robótica" width="132"></a>
    <a href="#indice"><img src="01_automatizacion/01_entrega_final/05_portada/indice.svg" alt="Índice" width="111"></a>
    <a href="#equipo"><img src="01_automatizacion/01_entrega_final/05_portada/equipo.svg" alt="Equipo" width="118"></a>
  </p>
</div>

<table>
  <tr>
    <td width="33%" align="center" valign="top">
      <a href="01_automatizacion/01_entrega_final/03_Informe/LaTeX/fig/image7.jpg"><img src="01_automatizacion/01_entrega_final/03_Informe/LaTeX/fig/image7.jpg" width="100%" alt="Tablero eléctrico de la mesa con el PLC y sus protecciones"></a><br>
      <b>Tablero de control</b><br><sub>Siemens S7-1200</sub>
    </td>
    <td width="33%" align="center" valign="top">
      <a href="https://drive.google.com/drive/folders/1VkIqxSKschjMBErEfGdqFhFEB3Rt1X3q"><img src="01_automatizacion/01_entrega_final/05_portada/mesa.gif" width="100%" alt="Una caja blanca avanza por la cinta hasta la estación de lectura junto al ABB"></a><br>
      <b>Mesa en marcha</b><br><sub><a href="https://drive.google.com/drive/folders/1VkIqxSKschjMBErEfGdqFhFEB3Rt1X3q">Ver demostración completa ↗</a></sub>
    </td>
    <td width="33%" align="center" valign="top">
      <a href="01_automatizacion/01_entrega_final/03_Informe/LaTeX/fig/image22.jpg"><img src="01_automatizacion/01_entrega_final/03_Informe/LaTeX/fig/image22.jpg" width="100%" alt="Robot ABB IRB 120 con pinza azul junto a la cinta de clasificación"></a><br>
      <b>Brazo de seis ejes</b><br><sub>ABB IRB 120 · IRC5</sub>
    </td>
  </tr>
</table>

**¿Qué pasa si la cámara no reconoce el color de una caja?** En nuestra mesa, un cilindro la devuelve a la cinta de entrada para que pase otra vez por la cámara. El PLC coordina las tres cintas y el robot recibe la orden de retirar las cajas negras.

<p align="center">
  <a href="01_automatizacion/01_entrega_final/03_Informe/Informe_Final_VEVAS_IMT343.pdf"><b>Informe de Automatización</b></a> &nbsp;·&nbsp;
  <a href="02_robotica/01_proyecto_vevas/04_hito3_4_control_real/01_docs/01_informe/01_Informe_Hito3_4.pdf"><b>Informe de Robótica</b></a> &nbsp;·&nbsp;
  <a href="03_proyecto_final_integrador/01_informe/Informe_final_PFI.pdf"><b>Informe del Proyecto Final Integrador</b></a> &nbsp;·&nbsp;
  <a href="#indice"><b>Todos los archivos ↓</b></a>
</p>

<a name="automatizacion"></a>

## 01 · Automatización industrial

**IMT-343** · Al detectar la caja en **P6**, el PLC detiene la cinta y pide una lectura a la computadora de la celda. La respuesta determina qué recorrido sigue la caja en modo normal.

<img src="01_automatizacion/01_entrega_final/05_portada/rutas.svg" width="100%" alt="La caja blanca llega al retiro manual. El ABB retira la negra. Si la lectura es dudosa, la caja recircula hasta la cámara.">

En el [informe final](01_automatizacion/01_entrega_final/03_Informe/Informe_Final_VEVAS_IMT343.pdf) registramos **32 casos de simulación** con el resultado esperado. En la mesa comprobamos el recorrido de la caja blanca, la recirculación, el modo cíclico, la parada de emergencia y la detección de fallas de sensores. El retiro de la caja negra y la pérdida de comunicación se validaron en simulación.

<details>
<summary><b>Ver la mesa por dentro</b> · Sensores, neumática y panel del operador</summary>

<table>
  <tr>
    <td width="33%" align="center"><a href="01_automatizacion/01_entrega_final/03_Informe/LaTeX/fig/image4.jpg"><img width="100%" src="01_automatizacion/01_entrega_final/03_Informe/LaTeX/fig/image4.jpg" alt="Sensor inductivo junto a la guía lateral"></a><br><b>Sensor inductivo</b></td>
    <td width="33%" align="center"><a href="01_automatizacion/01_entrega_final/03_Informe/LaTeX/fig/image19.jpg"><img width="100%" src="01_automatizacion/01_entrega_final/03_Informe/LaTeX/fig/image19.jpg" alt="Cilindro CX del circuito de retorno"></a><br><b>Cilindro de retorno</b></td>
    <td width="33%" align="center"><a href="01_automatizacion/01_entrega_final/03_Informe/LaTeX/fig/image21.jpg"><img width="100%" src="01_automatizacion/01_entrega_final/03_Informe/LaTeX/fig/image21.jpg" alt="Pantalla Proceso en el Siemens KTP400 Basic"></a><br><b>Panel KTP400</b></td>
  </tr>
</table>

El [panel del operador](01_automatizacion/01_entrega_final/03_Informe/LaTeX/fig/hmiv.pdf) muestra el paso activo, la última lectura y los contadores. En modo cíclico, el cilindro **CX** devuelve la caja al inicio sin que el operador tenga que pulsar marcha otra vez.

[Planos de la celda · 13 hojas](01_automatizacion/01_entrega_final/03_Informe/Planos_VEVAS_13_hojas.pdf) · [Diagrama unifilar](01_automatizacion/01_entrega_final/03_Informe/Diagrama_unifilar.png) · [Planos editables](01_automatizacion/01_entrega_final/03_Informe/Planos_SVG_editables/)

</details>

<details>
<summary><b>Seguir el intercambio de señales</b> · PLC, Ubuntu y ROS 2</summary>

1. El PLC envía una solicitud cuando la caja está detenida.
2. La PC devuelve un único resultado. El PLC lo guarda y confirma la recepción.
3. La PC borra el resultado y el PLC continúa la secuencia. Si la caja es negra, espera las señales de retiro completo y brazo fuera de la zona.

El [nodo de ROS 2](01_automatizacion/01_entrega_final/02__Nodo_ROS/LEEME.md) transporta las señales en tramas TCP de cuatro bytes. El programa de la celda se encarga de las cámaras, la pinza y el movimiento del brazo.

[Programa del PLC en SCL](01_automatizacion/01_entrega_final/03_Informe/LaTeX/fig/FB_Comm_PC.scl) · [Protocolo en Python](01_automatizacion/01_entrega_final/02__Nodo_ROS/protocolo.py) · [Puente TCP](01_automatizacion/01_entrega_final/02__Nodo_ROS/puente.py) · [Pruebas con PLC simulado](01_automatizacion/01_entrega_final/02__Nodo_ROS/test_puente.py)

</details>

[Proyecto TIA Portal V20](01_automatizacion/01_entrega_final/00_programa_tia_portal/Clasificacion_Cajas_TCP_FINALV3-SFBA_20261215_2333.zap20) · [Secuencia en SCL](01_automatizacion/01_entrega_final/03_Informe/LaTeX/fig/FB_Secuencia_SCL.scl) · [Defensa en PDF](01_automatizacion/01_entrega_final/03_Informe/Defensa%20IMT-343%20clasificaci%C3%B3n%20de%20cajas%20con%20robot%20ABB.pdf) · [↑ Inicio](#inicio)

<a name="robotica"></a>

## 02 · Robótica

**IMT-342** · Para dibujar un corazón de **40 mm**, los seis ejes del ABB tienen que coordinarse. A la izquierda se ve cómo cambia la postura del brazo. A la derecha, el trazo de la herramienta se superpone a la trayectoria de referencia.

<a href="02_robotica/01_proyecto_vevas/04_hito3_4_control_real/01_docs/04_resultados/01_sesion_evidencia/README.md"><img src="02_robotica/01_proyecto_vevas/01_docs/06_figuras/14_animacion_corazon_3d_2d.gif" width="100%" alt="Gemelo digital del ABB en movimiento y trazado de un corazón en el plano YZ"></a>

En esta [sesión de simulación](02_robotica/01_proyecto_vevas/04_hito3_4_control_real/01_docs/04_resultados/01_sesion_evidencia/resumen_corazon_yz_40mm.json), la herramienta terminó a **0,038 mm** del punto final previsto. El [registro de la trayectoria](02_robotica/01_proyecto_vevas/04_hito3_4_control_real/01_docs/04_resultados/01_sesion_evidencia/muestras_corazon_yz_40mm.csv) permite comparar la posición solicitada y la medida en cada instante.

<details>
<summary><b>Ver cómo se sincronizan los seis ejes</b> · Cinemática y perfiles de velocidad</summary>

<img src="02_robotica/01_proyecto_vevas/01_docs/06_figuras/15_animacion_hito2_pieper_lspb.gif" width="100%" alt="El robot pasa de su postura inicial a una solución de Pieper mientras se trazan los perfiles de velocidad de las seis articulaciones">

Cada eje recorre un ángulo distinto. Para que todos lleguen en **0,7746 s**, el planificador ajusta la velocidad de cada articulación. El [cuaderno del hito 2](02_robotica/01_proyecto_vevas/03_hito2_cinematica_dinamica/02_notebooks/01_Hito2_VEVAS.ipynb) desarrolla el cálculo.

</details>

<details>
<summary><b>Explorar el ABB en 3D</b> · Visor local con giro y despiece</summary>

Con Python 3 instalado, abre una terminal en la carpeta que contiene este README y ejecuta lo siguiente.

```bash
python -m http.server 8000 --bind 127.0.0.1 --directory 02_robotica/01_proyecto_vevas/02_hito1_gemelo_digital/02_visor_web
```

Abre [el visor local](http://127.0.0.1:8000/), selecciona un eje y mueve **Separar conjuntos** para ver cómo encajan las piezas. Para cerrar el servidor, pulsa `Ctrl+C`.

[Guía del visor](02_robotica/01_proyecto_vevas/02_hito1_gemelo_digital/02_visor_web/README.md) · [Comparación con RViz](02_robotica/01_proyecto_vevas/01_docs/06_figuras/10_comparacion_visor_rviz.png) · [Validación de las 501 muestras](02_robotica/01_proyecto_vevas/02_hito1_gemelo_digital/01_docs/04_resultados/01_validacion_hito1.txt)

</details>

[Proyecto VEVAS](02_robotica/01_proyecto_vevas/README.md) · [VEVAS Studio](02_robotica/01_proyecto_vevas/04_hito3_4_control_real/02_vevas_studio/README.md) · [Defensa en PDF](02_robotica/01_proyecto_vevas/04_hito3_4_control_real/01_docs/02_presentacion/02_Defensa_Grupo_VEVAS.pdf) · [↑ Inicio](#inicio)

<a name="pfi"></a>

## 03 · Proyecto Final Integrador

**IMT-342** · La cámara cenital lee cada caja en la estación de lectura, el PLC decide su ruta y el ABB IRB 120 retira las negras. La posición de la caja medida en la imagen corrige la pose de agarre, sin coordenadas pregrabadas.

El 16 de diciembre el brazo completó **cinco ciclos seguidos** de agarre y traslado. El ciclo más corto, desde la lectura hasta el retiro completo, fue de **29 s al 25 %** de la velocidad de ficha.

[Informe final del PFI](03_proyecto_final_integrador/01_informe/Informe_final_PFI.pdf) · [Robótica e integración](03_proyecto_final_integrador/02_robotica/) · [Visión artificial](03_proyecto_final_integrador/03_vision/) · [Pruebas reales del brazo](03_proyecto_final_integrador/02_robotica/pruebas_reales/) · [Pruebas reales de visión](03_proyecto_final_integrador/03_vision/pruebas_reales/) · [Datos y scripts del informe](03_proyecto_final_integrador/01_informe/) · [Material de defensa](03_proyecto_final_integrador/04_defensa/) · [↑ Inicio](#inicio)

<a name="indice"></a>

## Índice de archivos

[Planilla de componentes](01_automatizacion/02_material_del_repositorio/docs/Diagrama/Componentes_IMT343_v2.xlsx) · [Fuerza de motores](01_automatizacion/02_material_del_repositorio/docs/Diagrama/Diagrama%20Fuerza%20Motores.jpeg) · [Fuerza de pistones](01_automatizacion/02_material_del_repositorio/docs/Diagrama/Diagrama%20Fuerza%20Pistones.jpeg) · [GRAFCET editable](01_automatizacion/02_material_del_repositorio/docs/Diagrama/GRAFCET_Clasificacion_Cajas_INDAEN.drawio)

| Automatización · IMT-343 | Robótica · IMT-342 |
| --- | --- |
| [01 · Entrega final](01_automatizacion/01_entrega_final/) · [Informe](01_automatizacion/01_entrega_final/03_Informe/Informe_Final_VEVAS_IMT343.pdf) y [fuentes LaTeX](01_automatizacion/01_entrega_final/03_Informe/LaTeX/main.tex) | [01 · Documentación](02_robotica/01_proyecto_vevas/01_docs/README.md) · [Ficha de defensa](02_robotica/01_proyecto_vevas/01_docs/03_FICHA_EJECUTIVA_DEFENSA.md) |
| [02 · Desarrollo](01_automatizacion/02_material_del_repositorio/) · [Visita a INDAEN](01_automatizacion/02_material_del_repositorio/automatizacion/visita_indaen/Informe_02/01_Informe/VEVAS_INDAEN_Informe_LaTeX.pdf) y [GRAFCET](01_automatizacion/02_material_del_repositorio/automatizacion/proyecto_final/grafcet/README.md) | [02 · Gemelo digital](02_robotica/01_proyecto_vevas/02_hito1_gemelo_digital/README.md) · [Informe del hito 1](02_robotica/01_proyecto_vevas/02_hito1_gemelo_digital/01_docs/01_informe/01_Informe_Hito1_VEVAS.pdf) |
| [03 · Material de clase](01_automatizacion/03_material_de_clase/automatizacion/) · [Enunciado](01_automatizacion/02_material_del_repositorio/automatizacion/enunciados/Proyecto_Final_Clasificacion_Cajas.pdf) | [03 · Cinemática y dinámica](02_robotica/01_proyecto_vevas/03_hito2_cinematica_dinamica/README.md) · [Informe del hito 2](02_robotica/01_proyecto_vevas/03_hito2_cinematica_dinamica/01_docs/01_informe/01_Informe_Hito2.pdf) |
| [04 · Proyecto editable de TIA Portal](01_automatizacion/04_proyecto_tia_en_trabajo/) | [04 · Control con IRC5](02_robotica/01_proyecto_vevas/04_hito3_4_control_real/README.md) · [Informe de los hitos 3 y 4](02_robotica/01_proyecto_vevas/04_hito3_4_control_real/01_docs/01_informe/01_Informe_Hito3_4.pdf) |
| [05 · Respaldos y versiones anteriores](01_automatizacion/05_respaldos/) | [05 · Modelo del IRB 120 en ROS 2](02_robotica/01_proyecto_vevas/05_ros2_irb120_description/README.md) |
| [06 · Guías de estudio y pruebas](01_automatizacion/06_guias/) · [Preguntas de defensa](01_automatizacion/01_entrega_final/03_Informe/GUIA_DEFENSA/09_Banco_de_Preguntas_Defensa.md) | [06 · Galería y guiones por hito](02_robotica/01_proyecto_vevas/06_videos/README.md) |
| | [07 · Proyecto Final Integrador](03_proyecto_final_integrador/README.md) · [Informe del PFI](03_proyecto_final_integrador/01_informe/Informe_final_PFI.pdf) |

<details>
<summary><b>Consultar versiones y créditos del modelo 3D</b></summary>

La entrega de Automatización corresponde al [proyecto archivado de TIA Portal V20](01_automatizacion/01_entrega_final/00_programa_tia_portal/Clasificacion_Cajas_TCP_FINALV3-SFBA_20261215_2333.zap20) y al informe del 15 de diciembre de 2026. Las guías de desarrollo conservan notas de etapas anteriores.

El video, la grabación de clase, su audio y los respaldos RAR y HMI usan Git LFS. Si al clonar aparecen como archivos de texto, instala Git LFS y ejecuta `git lfs pull` en la raíz del repositorio.

Robótica conserva la [revisión 739a72e del proyecto VEVAS](https://github.com/FlorenciaFrigerio/pfi-vevas-irb120/tree/739a72e39d6c5633ea6d9c1b5d2590c38e2a3bc6) y su [licencia](02_robotica/01_proyecto_vevas/LICENSE).

La portada usa una vista renderizada del modelo [ABB IRB 120 Robot](https://sketchfab.com/3d-models/abb-irb-120-robot-d5c10640e6ae42eaa0b96a14f50840e0) de [bluoppVR](https://sketchfab.com/bluoppVR), bajo licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), con iluminación y encuadre propios. Las fotos y el GIF de la mesa proceden del informe y el video de VEVAS.

</details>

<a name="equipo"></a>

## Equipo VEVAS

**Susann Baldiviezo** · **Alejandro Bejarano** · **Florencia Frigerio** · **Benjamín Soruco**

Ingeniería Mecatrónica · Universidad Católica Boliviana «San Pablo» · Tarija, Bolivia · II-2026

<p align="center"><a href="#inicio">↑ Volver a la portada</a> &nbsp;·&nbsp; <a href="#automatizacion">Automatización</a> &nbsp;·&nbsp; <a href="#robotica">Robótica</a> &nbsp;·&nbsp; <a href="#pfi">Proyecto final</a> &nbsp;·&nbsp; <a href="#indice">Índice</a></p>
