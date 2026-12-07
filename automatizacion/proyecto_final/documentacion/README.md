# Documentación del proyecto · Clasificación de cajas

Índice y árbol del proyecto (UCB Tarija, Automatización, 8.º semestre).

```
automatizacion/
├── enunciados/                  Enunciado del proyecto y guía de la visita
├── visita_indaen/               Informe de la visita técnica y respaldo de la HMI
└── proyecto_final/
    ├── guia_01_requisitos.md        Requisitos del enunciado
    ├── guia_02_primer_ensayo.md     Primer ensayo en simulación
    ├── PLAN_LABORATORIO.md          Una página para llevar a la mesa
    ├── protocolo_pruebas.csv        Casos P01 a P15 (SIM y MESA) para registrar resultados
    ├── registro_es.csv              Registro de entradas y salidas
    ├── documentacion/               ← ESTA CARPETA
    │   ├── README.md                         Índice y árbol
    │   ├── 01_FUNCIONAMIENTO_DEL_PROCESO.md  Cómo funciona y qué se hizo
    │   ├── 02_PRUEBAS_REALIZADAS_PLCSIM.md   Pruebas validadas y cómo se hicieron
    │   ├── 03_PRUEBAS_PENDIENTES_SIMULACION.md  Qué falta en PLCSIM, en orden
    │   ├── 04_PRUEBAS_PENDIENTES_LABORATORIO.md Qué probar en la mesa real
    │   ├── 05_GUIA_HMI.md                    Guía HMI: índice, mapa de TIA y rúbrica B1–B5
    │   ├── 05A_HMI_PLC_DB_Y_FC.md            HMI parte A: DB HMI, 4.ª alarma, 3 FC nuevos
    │   ├── 05B_HMI_PROYECTO_Y_VARIABLES.md   HMI parte B: panel, variables, listas de textos
    │   ├── 05C_HMI_PLANTILLA_Y_PROCESO.md    HMI parte C: plantilla y pantalla Proceso
    │   ├── 05D_HMI_RESTO_DE_PANTALLAS.md     HMI parte D: Ajustes, Recetas, Alarmas, Curvas, Usuario, tema, simulación
    │   └── 06_CATALOGO_BLOQUES_Y_DB.md       Todos los FC, FB y DB con su interfaz
    ├── grafcet/                     GRAFCET principal y de seguridad (SVG)
    ├── hmi/                         Maqueta del sinóptico (SVG) y notas
    │   └── referencias/             PNG/SVG de referencia (oscuro y claro), iconos sol/luna, generar_mockups.py
    ├── comunicacion/                Simulador del robot (PC Ubuntu, Python)
    └── tia/                         Proyecto TIA Portal
        ├── README.md, CONVENCIONES_SUSANN.md
        ├── DISENO_LADDER.md / DISENO_FC_IO.md / DISENO_COMUNICACION.md / DISENO_REPARTO_SECUENCIA.md
        ├── MAPA_ES_VERIFICADO.md, SOLUCION_PLCSIM_CPUcommon.md, EVIDENCIA_PRACTICOS.md
        ├── tabla_variables.csv, tags_import_TIA.xlsx
        ├── DB_Ajustes.scl, FB_Secuencia.scl, FB_ABB_Sim.scl
        ├── FC_Fase1_Lectura.xml / .pdf
        └── exportados_tia/          PDF de bloques exportados de TIA
```

## Orden de lectura recomendado
1. `01` para entender el programa.
2. `02` para ver lo ya validado.
3. `03` y `04` como lista de trabajo (simulación y laboratorio).
4. `05` cuando empieces la HMI y `06` como catálogo de bloques y DB.
