# robot-app

Sistema tipo *glambot* para eventos: un brazo FAIRINO FR10 ejecuta una ruta mientras una GoPro HERO10 graba, un nodo edge local sube el clip a AWS, donde se renderiza con la plantilla del evento, y el invitado lo recibe por correo con un enlace. Si eres un agente, lee primero [CLAUDE.md](CLAUDE.md); cada proyecto tiene además el suyo: [edge/CLAUDE.md](edge/CLAUDE.md) y [web/CLAUDE.md](web/CLAUDE.md).

> **Estado: en diseño.** Solo está cerrado lo que Notion marca como "Decidido". Siguen abiertos el catálogo de rutas (C4) y el formato de plantilla (C5). Ya hay código de producción en `edge/`: el núcleo de `session/`, el adaptador de la cámara, el render y un borrador del adaptador del robot, sin probar en el FR10. `web/` es solo el esqueleto.

**Fuente de verdad:** [Robot App en Notion](https://app.notion.com/p/Robot-App-3d7ac27a4ba480f19cd9cde2427ea213). Las decisiones viven allí y este repo no las copia: por eso no existe `decisions.md`.

**Vista de lo acordado:** [`docs/artifacts/arquitectura-glambot/`](docs/artifacts/arquitectura-glambot/README.md). Un canvas con la arquitectura en AWS, las pantallas del evento, la entrega de videos, el Studio, el modelo de datos y los patrones.

Este es el único README del repo, a propósito. Cuando una carpeta gane contenido, actualiza la tabla de abajo en lugar de crear otro README.

## Levantar el proyecto

Necesitas `git`, [`uv`](https://docs.astral.sh/uv/) (instala Python solo), `ffmpeg` y `lua`; para `web/`, Node 22.23 o más nuevo. En una Mac: `brew install uv ffmpeg lua node gh`. No hace falta ninguna clave, ni AWS, ni el robot.

```bash
git clone https://github.com/RonaldChicche/fairino_app.git && cd fairino_app/edge
uv sync                          # dependencias
bash tools/get_sdk.sh            # SDK del robot; en Windows, tools/get_sdk.ps1
uv run pytest                    # pruebas del servicio
```

**Rutas del robot, sin robot** (desde `edge/tools/glambot-routes/`):

```bash
uv run python test_kinematics.py && uv run python test_person_lua.py   # la cinemática y los programas del robot
uv run python speed_report.py                                          # velocidad pedida contra la real, con tomas ya medidas
uv run python sim/server.py --port 8766                                # simulador: http://127.0.0.1:8766/play.html
```

Cómo están hechas las rutas: abre [`docs/artifacts/rutas/index.html`](docs/artifacts/rutas/index.html). Lo medido en el robot está en [`NOTAS.md`](edge/tools/glambot-routes/NOTAS.md).

**Con el robot y la cámara conectados**, y solo con el responsable presente: `uv run python tools/route-test/server.py --serial 058` desde `edge/`.

**Web:** `cd web && npm install && npm run dev`.

**Cómo se trabaja:** cada cambio va en una rama y un pull request ([CLAUDE.md, sección 7](CLAUDE.md#7-ramas-y-pull-requests)). Las tareas están en los [issues](https://github.com/RonaldChicche/fairino_app/issues). Para leer las decisiones hace falta que el responsable te dé acceso a la página de Notion.

## Estructura

| Carpeta | Responsable de | No le corresponde |
|---|---|---|
| `edge/` | Servicio Python en la computadora junto al robot: hoy la laptop (D4, D41). Todo el camino crítico del evento | Nada que necesite internet para completar una toma |
| `edge/src/edge/robot/` | Cliente del SDK FAIRINO: conexión, lectura de estado, vigilancia del enlace, invocación de primitivas Lua con parámetros (D2) y jog del Studio (D38) | Generar trayectorias o validar límites (lo hace el controlador), decidir cuándo se mueve, seguridad física (D10) |
| `edge/src/edge/routes/` | Las dos rutas del evento (C4): su forma según la distancia y la altura de la persona, la posición de reposo, la cinemática para comprobar que el brazo llega y el generador del programa Lua que se carga en el robot antes del evento (D2) | Conectarse al robot, mover el brazo, herramientas de prueba |
| `edge/src/edge/camera/` | Cliente Open GoPro por USB: pone y revisa los ajustes de captura antes de cada toma (D7, D19), grabar, confirmar que graba, listar y descargar | Decidir cuándo grabar, procesar video, alimentación de la cámara |
| `edge/src/edge/session/` | Máquina de estados de una toma: una a la vez, con candado e idempotencia (D16). Coordina cámara, robot y render, incluidos los fallos a mitad de camino | Hablar directamente con el SDK o la cámara, HTTP, subidas |
| `edge/src/edge/render/` | ffmpeg: del crudo al único archivo final según la plantilla, con la música base y el logo (D19, D20, D46). El mismo código corre en Lambda y, sin internet, en el edge (D40) | Definir la plantilla, descargar el crudo, subir el resultado |
| `edge/src/edge/server/` | HTTP local en la red del router propio (D52): interfaz del operador y Studio de rutas en HTML plano (D32), QR, página local de respaldo (D21, D33). Funciona sin internet | Lógica de la toma, página del invitado en la nube |
| `edge/src/edge/uploader/` | Cola de subida con reintentos y persistencia entre reinicios (C3), por el router propio (D52). Sube el crudo a S3 y mide si el internet alcanza (D40, D51) | Condicionar el camino crítico, registrar el correo del invitado en logs |
| `edge/src/edge/monitor/` | Por crear (D43). Vigilante de internet, robot, cámara, disco y cola; registros y señal de vida a la nube por AWS IoT Core (D58) | Recibir órdenes, mover el robot, frenar una toma, registrar el correo del invitado |
| `edge/tests/` | Pruebas automatizadas de `edge` | Pruebas de la web, exploración con el robot o la cámara reales |
| `edge/tools/` | **Solo desarrollo e instalación: nada de aquí corre en un evento.** `glambot-routes/` (simulador, comprobaciones, mediciones del robot y rutas de ejemplo), `fr10-model/` (URDF y mallas del FR10), `kinematics-replica/` (réplica de las funciones cinemáticas del SDK, validada con `compare_golden.py` contra datos del robot real), más `camera-probe/` (mide la GoPro), `route-test/` (página local para probar una ruta con el robot y la cámara reales: posición inicial, cuenta, toma y video de prueba), `robot-lab/` (prueba el controlador con un Lua de ejemplo), `rehearsal/` (ensaya una toma sin brazo: GoPro real, render en AWS y QR), `tcp-calibration/` (página local y temporal que calcula por puntos dónde está el lente respecto a la brida) y `get_sdk.sh`/`.ps1` (descargan el SDK de FAIRINO en `edge/vendor/fairino/`) | Código que use el servicio: `src/edge/` no importa nada de aquí |
| `edge/vendor/`, `edge/data/` | SDK de FAIRINO descargado y datos locales (cola, tomas). Git las ignora | Código propio |
| `web/` | Astro en AWS Amplify (D39), `glam.datzoncompany.com`: página del invitado, panel de administración y de monitoreo, API de sesiones, envío de correos con Resend y limpieza diaria, sobre su Postgres | Camino crítico del evento, interfaz del operador, mover el brazo |
| `infra/` | Terraform de S3, Lambda, CloudFront, IoT Core y avisos (D42, D58), con su estado en un bucket de S3 (D59). `tf.sh` lo corre por ambiente, `image.sh` sube la imagen del render y `seed.sh` crea las credenciales de prueba en Parameter Store | Amplify, valores de claves |
| `design/` | Sistema de diseño de las pantallas (D54): reglas (`DESIGN.md`), valores (`tokens.json`), componentes en CSS puro, fuentes y logos. `sync.py` genera los estilos, los copia a `edge/` y `web/` y revisa que nadie use colores o fuentes sueltos | Pantallas de un proyecto, valores por evento |
| `docs/` | Diagramas Mermaid (`.mmd`) para lo decidido y artifacts de diseño versionados en `docs/artifacts/` (D29) | Decisiones (viven en Notion) |

Las carpetas vacías llevan `.gitkeep` solo para que git las conserve.

## Diagramas (`docs/`)

| Archivo | Estado | Contenido | Referencia en Notion |
|---|---|---|---|
| `artifacts/arquitectura-glambot/` | Creado | Canvas con seis páginas: arquitectura en AWS, pantallas del evento (operador, invitado y panel), entrega de videos, pantallas de la app (Studio), datos y patrones. Fuentes de los tableros y los scripts que los generan | D1–D59 |
| `architecture.excalidraw` | Superado | Vista anterior de la arquitectura. La reemplaza el artifact (D29); se borra | D1–D25 |
| `session-state-machine.mmd` | Creado | Secuencia y estados de una toma, incluidos los fallos a mitad de camino | A1, D37 |
| `artifacts/rutas/` | Creado | Informe de cómo están hechas las dos rutas: qué hace Python, qué hace el Lua, su forma y la velocidad pedida contra la real | D2, C4 |
| `artifacts/render-pipeline/` | Creado | Página con tres gráficos del render: qué pasa con una toma, qué decide la cadena de ffmpeg según los fps del crudo y cuánto cuesta llegar al 4× | D19, D40 |
| `event-network.mmd` | Planificado | Red del evento: router propio, computadora, tablet del operador y celular del invitado | D52, E1 |
| `upload-and-delivery.mmd` | Planificado | Cola de subida, envío del correo y cambio entre modo nube y modo local | C3, D21, G3 |
