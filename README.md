# Rob_aut

Proyecto común de Robótica y Automatización Industrial de la UCB Tarija. La celda de INDAEN clasifica cajas metálicas por color con una mesa de tres cintas, un PLC Siemens y un robot ABB IRB 120.

**Proyecto final · 1 de diciembre de 2026.** **Para empezar, abrir [Tus pasos](docs/guia_maestra/TUS_PASOS.md).** Para el detalle de Automatización, [la Guía 2 · Empieza aquí](automatizacion/proyecto_final/guia_02_primer_ensayo.md). Lleva paso a paso del plano de la mesa al GRAFCET, TIA Portal y el primer ensayo con una caja. La [Guía 1](automatizacion/proyecto_final/guia_01_requisitos.md) explica qué calificará el docente.

## Árbol del repositorio

- **`automatizacion/`**
  - **`enunciados/`** · [Visita técnica](automatizacion/enunciados/Laboratorio_Visita_Tecnica_INDAEN.pdf) y [proyecto final de clasificación](automatizacion/enunciados/Proyecto_Final_Clasificacion_Cajas.pdf). Son copias de los dos PDF de la carpeta de trabajo `docss/automatizacion`.
  - **`visita_indaen/`** · Informe de avance del 26 de noviembre e inventario del HMI.
    - **`Informe_02/`** · Revisión 03 de la visita del 27 de noviembre. Conserva las carpetas `01_Informe/`, `02_Excel/`, `03_Diagramas/` y `04_Respaldo-HMI/`.
  - **`proyecto_final/`** · Documentación y registros del nuevo trabajo.
    - [Guía 1 · Requisitos, rúbrica y evidencias](automatizacion/proyecto_final/guia_01_requisitos.md)
    - [Guía 2 · Del levantamiento al primer ensayo](automatizacion/proyecto_final/guia_02_primer_ensayo.md)
    - [Registro para verificar las 8 entradas y las 6 salidas](automatizacion/proyecto_final/registro_es.csv)
    - [Protocolo de pruebas para simulación y mesa](automatizacion/proyecto_final/protocolo_pruebas.csv)
- **`integracion/`** · [Contexto del ABB, diez señales PLC–robot por Ethernet y evidencias de Robótica](integracion/contexto_robotica.md). Los enlaces a VEVAS fijan la revisión `739a72e` del otro repositorio.
- **`robotica/`** · Repositorio de Robótica (VEVAS, ABB IRB 120) incorporado como submódulo Git, fijado en la revisión `739a72e`. Para traerlo: `git submodule update --init`.
- **`docs/guia_maestra/`** · [Cómo ir haciendo el proyecto](docs/guia_maestra/README.md): guías de Automatización, Robótica y su unión.
- **`docs/ideas/`** · [Integración de la mesa INDAEN y el ABB, y VEVAS portable](docs/ideas/2026-11-26.md).

El clon común está en `git_rob_auto/Rob_aut/`. La carpeta de fuentes recibidas `docss/` queda fuera de esa raíz Git. Los CSV del proyecto final se abren en Excel con separador de punto y coma. Las columnas de resultados observados quedan pendientes de ejecución.

## Visita técnica de Automatización

La versión del 27 de noviembre de 2026 (Rev. 03) reúne las ocho entradas, seis salidas rotuladas, el registro fotográfico, los planos y la oferta de Bs 2.007,50. El informe identifica I0.4 como OMRON E3FB-TP11. El anexo C recoge las comprobaciones de campo pendientes.

- [Informe técnico Rev. 03 en PDF](automatizacion/visita_indaen/Informe_02/01_Informe/VEVAS_INDAEN_Informe_LaTeX.pdf) · [Fuentes editables para Overleaf](automatizacion/visita_indaen/Informe_02/01_Informe/VEVAS_Proyecto_Overleaf.zip)
- [Planilla de entradas, salidas, oferta e inventario](automatizacion/visita_indaen/Informe_02/02_Excel/VEVAS_INDAEN.xlsx)
- [Diagramas en PDF](automatizacion/visita_indaen/Informe_02/03_Diagramas/VEVAS_INDAEN_Todos_los_Diagramas.pdf) · [Diagramas editables](automatizacion/visita_indaen/Informe_02/03_Diagramas/VVS-INDAEN_Diagramas_Electricos5.drawio)
- [Inventario HMI recibido con la Rev. 03](automatizacion/visita_indaen/Informe_02/04_Respaldo-HMI/Inventario_respaldo_HMI.csv)

**Respaldo para la USB.** La copia local de la entrega contiene `04_Respaldo-HMI/KTP400_Basic-19701126.18-50-23.psb` dentro de `Informe_02`. Tiene 105.132.189 bytes y su SHA-256 es `6B9B85C6D810E0F9A501211F7EA3D9B0E3B3BCD0EB23148120FE51B311E00716`. El inventario recibido y el informe describen dos copias anteriores. Antes de entregar, conciliar el archivo elegido para la USB con el PDF, la hoja «Respaldo HMI» y el CSV.

### Avance del 26 de noviembre

- [Informe editable en Word](automatizacion/visita_indaen/Informe_visita_INDAEN.docx)
- [Informe en PDF](automatizacion/visita_indaen/Informe_visita_INDAEN.pdf)
- [Inventario de respaldos del HMI con tamaños y huellas SHA-256](automatizacion/visita_indaen/Inventario_respaldo_HMI.csv)
