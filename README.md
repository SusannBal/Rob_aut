# Rob_aut

Proyecto común de Robótica y Automatización Industrial de la UCB Tarija. La celda de INDAEN clasifica cajas metálicas por color con una mesa de tres cintas, un PLC Siemens y un robot ABB IRB 120.

La guía reúne el recorrido de cada caja, el papel de la Raspberry Pi, la propuesta de VEVAS portable y el orden de las primeras pruebas. [Guía de integración del 26 de noviembre de 2026](docs/ideas/2026-11-26.md)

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
