# Artifact: Datzon Eventos

Sistema de diseño de las pantallas del evento: operador (tablet o computadora), invitado (celular) y panel de administración. Copia versionada del artifact (D29).

- **Enlace:** https://claude.ai/artifact/LrersEkZ6VgjwJb97Y3c6M (privado; se comparte desde su menú Share)
- **Reglas de uso:** [`project/README.md`](project/README.md). Es lo primero que debe leer quien construya una pantalla.

## Contenido

- `project/tokens.json`: los valores, con su uso. `project/tokens.css` sale de ahí.
- `project/components/bundle.css`: los componentes, en CSS puro. Cada carpeta trae su guía y un ejemplo.
- `project/fonts/`: Michroma, Geist y JetBrains Mono, de licencia libre (OFL). Se sirven desde el edge porque la tablet trabaja sin internet.
- `project/assets/Logos/`: el isotipo y el logo de Datzon.
- `generators/build_tokens.py`: aquí se cambian los valores. Escribe `tokens.json` y `tokens.css`, y avisa si un par de colores no llega al contraste mínimo.
- `generators/build_components.py`: escribe las guías, los ejemplos y la portada.

La marca de origen es la de la web de Datzon. Los colores `sky` y `coral`, y el tema Día, son propios de este sistema.
