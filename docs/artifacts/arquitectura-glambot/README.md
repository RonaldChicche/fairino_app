# Artifact: Arquitectura Glambot FR10

Copia versionada del canvas de diseño que se publica en claude.ai. Esta carpeta es la copia durable; el artifact es privado de la cuenta del responsable.

- **Enlace:** https://claude.ai/artifact/42nHLrb2JE7nskCDeWaQ3r (para que otros lo vean hay que compartirlo desde el menú Share del artifact)
- **Versión copiada aquí:** 40, del 2026-12-26
- **Páginas:** Arquitectura en AWS (por niveles C4), Pantallas del evento (operador, invitado y panel), Entrega de videos, Pantallas de la app, Datos y Patrones y resiliencia

## Contenido

- `project/canvas.json`: índice. Lista las páginas y la posición y el tamaño de cada tablero.
- `project/*.dc.html`: un tablero por archivo. Los de `C4_*`, `Aws_*`, `Datos_*`, `Patrones_*`, `Operador`, `Invitado`, `Panel`, `Op_*`, `Inv_*` y `Pan_*` salen de los scripts de `generators/`.
- `generators/`: `build_aws.py`, `build_datos.py`, `build_patrones.py` y `build_screens.py` generan los tableros; cada uno recibe la carpeta de salida, por ejemplo `python3 build_aws.py ../project`. Los cuatro actualizan además `canvas.json`. `board_lib.py` es código común e `icons/` guarda los logos: los oficiales de AWS y los de las demás marcas.
- `Operador.dc.html`, `Invitado.dc.html` y `Panel.dc.html` son las pantallas que funcionan; cada `Op_*`, `Inv_*` y `Pan_*` las muestra en un estado o tamaño. Su código está en `generators/screens_*.py`. Usan el estilo de [`design/`](../../../design/DESIGN.md) (D54): `build_screens.py` copia sus archivos a `project/ds/`, que Git ignora.

Los `.dc.html` solo se dibujan dentro del tipo Design de Claude. En GitHub se ven como código. Para verlos hay que subirlos a un artifact de ese tipo o abrir el enlace de arriba.

## Cómo actualizarlo

1. Cambia el tablero, regenerándolo con su script o editándolo.
2. Publica los archivos cambiados en el artifact, junto con `canvas.json` si cambió el diseño del lienzo.
3. Copia aquí los archivos publicados y sube el número de versión de este README.
4. Haz el commit citando el ID de la decisión de Notion que motivó el cambio.
