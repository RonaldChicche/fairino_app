# CLAUDE.md

Guía para cualquier agente que trabaje en este repositorio (`robot-app`, remoto `RonaldChicche/fairino_app`).

## 1. Qué es

Un sistema tipo *glambot* para eventos: el invitado pide su toma, un brazo robótico industrial FAIRINO FR10 ejecuta una ruta mientras una GoPro HERO10 graba, y el video sale renderizado con la plantilla del evento; el invitado lo recibe por correo y, si hay tiempo, por QR. Un nodo *edge* junto al robot orquesta y graba la toma sin depender de internet. La nube, en AWS (D39), renderiza el video y lo entrega; si no hay internet, el edge renderiza de respaldo (D40). Es un sistema comercial que opera en eventos reales con público presente: un error puede significar un brazo industrial moviéndose cuando no debe cerca de personas, o una fila de invitados detenida frente al cliente.

**Estado: en diseño.** Solo está cerrado lo que Notion marca como "Decidido". El resto puede cambiar. No rellenes huecos de diseño por tu cuenta: si una tarea depende de algo pendiente en Notion, pregunta.

## 2. Fuente de verdad

Las decisiones del proyecto viven en Notion, no en este repositorio:

**[Robot App — Engineer Stack / My Roadmap](https://app.notion.com/p/Robot-App-3d7ac27a4ba480f19cd9cde2427ea213)**

- Léela completa antes de tomar cualquier decisión de arquitectura: tecnología, capa donde vive algo, contratos entre edge y web, red, seguridad o datos.
- Cita las decisiones por su ID (`D16`, `C3`…) en código, commits y documentación. No copies su contenido al repo: por eso no existe `docs/decisions.md`.
- Si el repo contradice a Notion, gana Notion. No lo "arregles" en silencio: señala la contradicción.
- Lo que está en "Decisiones superadas" ya se descartó y se conserva el porqué. No lo reintroduzcas sin pasar por la sección 6.

## 3. Mapa del repositorio

| Carpeta | Qué vive aquí | Qué NO vive aquí |
|---|---|---|
| `edge/` | Servicio Python en la computadora junto al robot (hoy la laptop, D4 y D41). Todo el camino crítico del evento | Nada que necesite internet para completar una toma |
| `edge/src/edge/robot/` | Cliente del SDK FAIRINO: invocar primitivas Lua con parámetros, leer el estado, vigilar la conexión y el jog del Studio | Trayectorias propias, validación de límites, seguridad física |
| `edge/src/edge/routes/` | Las dos rutas del evento (C4), la posición de reposo y el generador del Lua que se carga en el robot antes del evento (D2) | Conectarse al robot, mover el brazo, herramientas de prueba |
| `edge/src/edge/camera/` | Cliente Open GoPro por USB: grabar, confirmar que graba, listar y descargar | Decidir cuándo grabar, procesar video |
| `edge/src/edge/session/` | Máquina de estados de una toma, con candado e idempotencia | Llamadas directas al SDK o a la cámara, HTTP, subidas |
| `edge/src/edge/render/` | Wrapper de ffmpeg por plantilla: un archivo final por toma. El mismo código corre en Lambda (principal) y en el edge (respaldo sin internet, D40) | Definir el formato de plantilla, subir el resultado |
| `edge/src/edge/server/` | HTTP local: interfaz del operador y Studio de rutas en HTML plano, QR, página local de respaldo | Lógica de la toma, la web de la nube |
| `edge/src/edge/uploader/` | Cola de subida del crudo a S3 con reintentos, persistente entre reinicios | Bloquear o condicionar el camino crítico |
| `edge/src/edge/monitor/` | Por crear (D43). Vigilante: revisa internet, robot, cámara, disco y cola, guarda registros y manda una señal a la nube cada 15 s por AWS IoT Core (D58) | Recibir órdenes, mover el robot, abrir otra conexión al controlador, frenar una toma |
| `edge/tests/` | Pruebas de `edge` | Pruebas de la web, scripts de exploración |
| `edge/tools/` | **Solo desarrollo e instalación: nada de aquí corre en un evento.** `glambot-routes` (simulador, comprobaciones y mediciones de las rutas), modelo del FR10, `camera-probe`, `robot-lab` (prueba el controlador: sube un Lua, lo corre con datos y vigila el estado), `rehearsal` (ensaya una toma sin brazo, con la GoPro y AWS), `route-test` (página local para probar una ruta con el robot y la cámara reales), `tcp-calibration` (página temporal para calibrar el TCP de la cámara; solo lee el robot) y `get_sdk`, que descarga el SDK de FAIRINO | Código que use el servicio: `src/edge/` no importa nada de aquí |
| `edge/vendor/`, `edge/data/` | `vendor/fairino/` es el SDK descargado; `data/` guarda la cola y las tomas locales. Git ignora ambas | Código propio |
| `web/` | Astro en AWS Amplify (D39) en `glam.datzoncompany.com`: página del invitado, panel de administración y de monitoreo, API de sesiones, envío de correos con Resend y limpieza diaria, sobre su Postgres | Camino crítico del evento, interfaz del operador, mover el brazo (D43) |
| `infra/` | Terraform de S3, Lambda, CloudFront, IoT Core y avisos (D42, D58). Se corre con `infra/tf.sh`; su estado vive en un bucket de S3 (D59). `seed.sh` crea las credenciales de prueba en Parameter Store: ningún agente corre `seed.sh dev show` ni imprime esos valores | Amplify, que se despliega con su propia herramienta; claves, tampoco en el estado |
| `design/` | Sistema de diseño Datzon Eventos (D54): reglas en `DESIGN.md`, valores en `tokens.json`, componentes, fuentes y logos. `sync.py` lo copia a `edge/` y `web/` y lo revisa | Pantallas de un proyecto, valores por evento |
| `docs/` | Diagramas Mermaid de lo decidido y los artifacts versionados (D29). `architecture.excalidraw` está superado por el artifact | Decisiones (viven en Notion) |

Hoy el código de producción es el núcleo de `edge/src/edge/session/` con sus falsos, el adaptador de la cámara en `camera/`, el render en `render/`, las rutas en `routes/` y un primer adaptador del robot en `robot/` (borrador: falta probarlo en el robot, ver `edge/tools/glambot-routes/NOTAS.md`); `web/` es solo el esqueleto de Astro, y `edge/tools/` guarda las herramientas de desarrollo. El detalle de cada carpeta está en `README.md`, el único README del repo, a propósito: cuando una carpeta gane contenido, actualiza esa tabla en lugar de crear un README nuevo. Mantén este mapa y esa tabla en sincronía.

## 4. Reglas duras

No son negociables. Si una tarea exige romper alguna, detente y plantéalo (sección 6).

1. **Una sola toma a la vez, y ningún reintento mueve el brazo dos veces.** Ningún cambio en `edge/` puede permitir dos tomas simultáneas, ni que un reintento de red (del operador, del navegador, de un cliente HTTP o de la cola) dispare un movimiento duplicado. Toda orden que termine en movimiento lleva el ID de la toma, pasa por un único candado y es idempotente: un ID ya aceptado no vuelve a mover el robot. Solo el operador lanza una toma; tras un fallo o un reinicio nada se repite solo (D45). El botón Detener corta una toma en marcha, pero es una ayuda y no una protección (D50).
   *Motivo:* hay un brazo robótico industrial con personas cerca. Es seguridad física, no elegancia. (D16, D45)

2. **El robot no se mueve hasta que la cámara confirma que está grabando.** La confirmación es el estado de grabación que reporta la GoPro, no un tiempo de espera supuesto. Si la confirmación no llega, la toma no arranca. Única excepción (D60): fuera de una toma, el operador puede llevar el brazo despacio del reposo a la posición inicial, si la cámara está lista, y de vuelta. El clip no se borra de la cámara hasta comprobar su copia en el edge (D49).
   *Motivo:* la cuenta regresiva existe para absorber el arranque de la cámara (D18). Si el brazo se mueve antes, se pierde una toma irrepetible con el invitado posando. (D18, D53, D60; A3 y A4 en Notion)

3. **El camino crítico funciona sin internet.** Operador pide ruta → robot ejecuta → cámara graba → el clip queda guardado en el edge: nada de ese camino puede depender de un servicio en la nube, ni para completarse ni esperando una respuesta. El render principal pasa después, en la nube, con el crudo que sube la cola; si no hay internet o es muy lento, el edge renderiza de respaldo (D40, D51).
   *Motivo:* la zona del evento tiene que funcionar con el cable de red desconectado, y la red del salón no es confiable el día que importa. (Sección 2 de Notion; D40, D51, D52)

4. **Del invitado solo se guarda el correo, por evento, y al vencer su plazo se borra todo.** No se pide nombre ni teléfono. El correo sirve únicamente para enviarle el enlace de su video. Nunca aparece en logs, trazas de error ni analítica. El registro de un envío guarda solo `session_id`, canal, timestamp y estado. El plazo se cuenta desde que se grabó cada toma, no desde la fecha del evento, que es solo una guía y nunca impide grabar (D57). Al vencer se borran video, correo y registro de la toma, también en el edge. El plazo máximo es de 7 días y se define en un solo lugar, la base de datos: ningún código repite el número (D47). Los datos de cada evento van separados (D46).
   *Motivo:* el render tarda, así que el enlace llega por correo; lo que no se necesita no se conserva ni se expone. (D30, D46 y D47 en Notion.)

5. **Los IDs públicos de video son aleatorios, nunca correlativos.** Nada que aparezca en una URL, un QR o una respuesta pública puede ser un contador ni derivarse de uno.
   *Motivo:* el QR apunta a una página pública (D21). Con IDs correlativos, cualquiera podría recorrer los videos de otros invitados cambiando un número. (Indicada por el responsable del proyecto; aún no registrada como decisión en Notion.)

6. **La interfaz del operador es HTML plano servido por el edge.** Ni app nativa ni un segundo proyecto con framework.
   *Motivo:* la tablet del operador habla con el edge por la red del router propio (D52) y tiene que operar sin internet. La única app con framework es la web en Astro (D39); otra cadena de build en el edge es complejidad sin beneficio. (Derivada de D39 y D52; la forma "HTML plano" la indicó el responsable del proyecto.)

7. **El software no es la seguridad.** No escribas código que asuma ser la protección de las personas, ni desactives o esquives una parada del controlador. Tampoco cuentes con que el brazo se detenga si se corta la comunicación: con el software actual del robot termina su ruta.
   *Motivo:* la seguridad la dan el paro de emergencia cableado y que nadie esté al alcance del brazo mientras se mueve; el watchdog del SDK no es seguridad certificada. (D10, D44)

8. **El edge elige primitivas, no genera movimiento.** `edge/` solo selecciona una primitiva Lua ya cargada en el controlador y sus parámetros; no envía trayectorias ni poses propias. Única excepción (D38): en modo Studio, con el operador presente, el edge puede mandar movimientos sueltos; nunca durante una toma ni desde el camino crítico, y el control del Studio y el candado de la toma se excluyen.
   *Motivo:* el robot valida sus propios límites antes de moverse. (D2)

## 5. Convenciones

- Documentación y comentarios en español. Nombres de código (módulos, funciones, variables, tipos, endpoints) en inglés.
- **Los programas Lua que se cargan en el controlador no llevan ningún comentario.** Ni los escritos a mano ni los que genera un script. Si encuentras alguno, quítalo.
  *Motivo:* se leen dentro de la interfaz del robot, donde estorban y confunden. (Indicada por el responsable del proyecto.)
- **Comentarios al mínimo en el resto del código.** Se comenta el *porqué* que no se deduce leyendo: una trampa del hardware, un dato medido, una decisión rara con su motivo. Lo que narra lo que la línea ya dice, sobra. Si hace falta contexto largo, va al README de la carpeta.
- **Las claves no van en archivos `.env` (D42).** Las de la nube viven en AWS Parameter Store. No leas ni imprimas un `.env` que encuentres. Dónde guarda su token el edge está por decidir.
- **Toda pantalla usa `design/` (D54).** Lee `design/DESIGN.md` antes de crear o cambiar una. Las copias dentro de `edge/` y `web/` no se editan: se cambia `design/` y se corre `python3 design/sync.py`. GitHub rechaza colores o fuentes sueltos.
- **`edge/` y `web/` son proyectos independientes (D36).** No se importan entre sí y cada uno tiene su `CLAUDE.md` con su foco y su política de pruebas; léelo al trabajar ahí.
- **Pocas pruebas, solo de comportamientos que importan.** Un cambio pequeño agrega como máximo una; las líneas de prueba no superan las del código. Ninguna prueba automática toca el robot, la cámara, el correo real ni la base de producción (D36).
- Los esquemas se definen **una sola vez**; `edge/` y `web/` los consumen, no los redefinen ni los copian. Su ubicación está por decidir.
- Lo ya decidido se diagrama en Mermaid dentro de `docs/`; los artifacts de diseño se versionan en `docs/artifacts/` (D29).

## 6. Cómo proponer un cambio de arquitectura

1. Se discute y se registra primero en Notion: la decisión con un ID nuevo y su "Por qué". Si reemplaza a otra, la anterior pasa a "Decisiones superadas"; nada se borra.
2. Solo después se toca el repositorio, citando el ID de la decisión en el commit.
3. Un agente que detecte que su tarea requiere cambiar una decisión, o que Notion no la cubre, se detiene y lo plantea en lugar de decidirlo por su cuenta en el código.

## 7. Ramas y pull requests

Nadie trabaja directo en `main`: cada trabajo va en su rama y entra por un pull request (PR). El responsable (`RonaldChicche`) es el único que puede pedir un commit directo a `main`; si no sabes con quién hablas, míralo con `gh api user -q .login`.

1. **Antes de tocar un archivo**, parte de `main` al día y crea una rama en este mismo repo, con un nombre corto que diga el objetivo: `ruta-final-suave`, no `cambios`. Si ya estás en la rama de ese objetivo, sigue ahí.
2. **Una rama, un objetivo.** Si aparece otro arreglo por el camino, va en otra rama. Un PR se tiene que poder revisar en una sentada; si crece, pártelo.
3. **Commits pequeños**, en español, que digan qué cambia y por qué, con el ID de Notion si aplica una decisión.
4. **Antes de terminar tu turno**, si dejaste cambios: corre las pruebas de lo que tocaste, sube la rama y abre el PR pidiéndole la revisión al responsable (`gh pr create --reviewer RonaldChicche`), o actualízalo si ya existe. Si el trabajo quedó a medias, ábrelo como borrador (`gh pr create --draft`).
5. **El PR sigue la plantilla** de `.github/pull_request_template.md`: objetivo, qué cambia, cómo se probó y qué falta. Si resuelve un issue, escribe `Closes #N`.
6. **Recuérdalo siempre.** Cierra tu respuesta diciendo en qué rama está el trabajo y el enlace del PR. Si quedan cambios sin commit, sin subir o sin PR, dilo claramente.
7. **El responsable revisa cada PR.** No lo fusiones sin su visto bueno, aunque GitHub te deje, ni borres ramas de otra persona.

Las tareas viven en los issues de GitHub, no en este archivo. Si te piden "la tarea", mira `gh issue list --assignee @me`.

Que un cambio esté probado en la computadora no significa que esté probado en el robot. Si toca movimiento, dilo en el PR. En el robot solo se prueba con el responsable presente, el paro de emergencia en la mano y nadie al alcance del brazo.
