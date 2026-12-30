# edge

Servicio Python que corre junto al robot. Orquesta cada toma sin depender de internet: pide la ruta al robot, graba con la GoPro y guarda el clip. Después sube el crudo a la nube, donde se renderiza; sin internet, renderiza aquí de respaldo (D40). Las reglas duras de la raíz (`../CLAUDE.md`) mandan sobre este archivo.

**Foco:** seguridad física, camino crítico local y resiliencia. Aquí un error mueve un brazo industrial.

## Independencia (D36)

- No importa nada de `web/`. Habla con la web solo por HTTPS y por el contrato de datos.
- Dependencias y entorno propios: `pyproject.toml` y `uv.lock`. Sin claves de la nube en `.env` (D42): la API da un permiso temporal para subir a S3. Dónde se guarda el token del equipo está por decidir.
- Este archivo debe poder leerse sin el de la raíz, por si algún día `edge/` se separa a su propio repositorio.

## Estructura (D35)

- Diseño con *src layout*: el código vive en `src/edge/`.
- `session/` es el núcleo: la máquina de estados, el candado y los puertos que necesita (robot, cámara, render, subida).
- `robot/` y `camera/` son adaptadores de esos puertos, cada uno con su versión falsa. `session/` no importa de ellos.
- `robot/` y `camera/` conservan su falso porque tienen estado y servirán para desarrollar sin hardware. Todo cambio en su puerto o adaptador actualiza el falso en el mismo cambio, y el falso reproduce los fallos que importan: la cámara que no confirma y el robot que falla a mitad. Los puertos simples (`render/` y otros) no exigen falso: basta un mock en la prueba, y se crea un falso solo si hay estado o se reutiliza.
- `routes/` define las rutas del evento y genera su Lua; no se conecta al robot. `tools/` es solo para desarrollo e instalación: `src/edge/` no importa nada de ahí.
- `server/` usa los estilos de `static/design/`, copia generada de `design/` (D54): no se edita aquí. Las reglas están en `design/DESIGN.md`.
- `app.py` conecta los adaptadores con el núcleo. Es el único lugar que conoce a todos.
- Todo lo que dependa de internet pasa por `uploader/`. El camino de la toma nunca espera a la nube.

## SDK de FAIRINO

- El SDK vive en `vendor/fairino/` y Git lo ignora. Se baja con `tools/get_sdk.sh` (o `.ps1`), que fija la versión.
- **Tiene que coincidir con el software del controlador.** El FR10 actual es `v3.8.6` y su SDK es `v2.1.6_robot3.8.6`. El de la rama principal (3.9.x) no conecta con él: pide el puerto de estado 20005 y métodos que el 3.8.6 no tiene.
- **No se actualiza el firmware del controlador** (decisión del responsable): el FR10 se queda en `v3.8.6`. Consecuencia medida: sin una parada por pérdida de comunicación configurable, un corte de red a mitad de una toma no detiene el brazo, que termina su ruta (`tools/glambot-routes/NOTAS.md`). Riesgo aceptado en D44: nadie al alcance del brazo mientras se mueve.
- Si el controlador se actualiza, cambia la versión fijada en `get_sdk.sh` y `get_sdk.ps1` en el mismo cambio y revisa las llamadas de `robot/`.
- Para saber qué versión hay instalada usa `GetSDKVersion()`, no `vendor/fairino/README.txt`: es un historial de cambios cuyas primeras líneas son de versiones viejas.
- Una sola conexión al controlador por vez. Varias seguidas coincidieron con la caída de sus servicios (`tools/glambot-routes/NOTAS.md`). El vigilante (D43) lee el estado por la conexión que ya usa la toma.
- El vigilante publica por AWS IoT Core con el certificado del equipo y no se suscribe a nada (D58). Quita cualquier correo antes de enviar un registro.

## Pruebas

Herramienta: `pytest`, con `uv run pytest`.

**Se prueba**
- Las reglas duras: una sola toma a la vez, un reintento que no mueve el brazo dos veces, el robot que espera la confirmación de la cámara y el correo del invitado fuera de los logs.
- Las transiciones de la máquina de estados, en una sola prueba parametrizada.
- La cola de subida: reintentos, idempotencia y tope de intentos.
- Funciones puras con cálculo: cinemática y armado del comando de ffmpeg.

**No se prueba**
- El SDK de FAIRINO ni Open GoPro.
- Los adaptadores reales: se miden a mano con `tools/camera-probe` y con el robot, con el responsable presente.
- HTML, configuración y código de pegamento.

**Reglas**
- Un cambio pequeño agrega como máximo una prueba, y solo si cambia un comportamiento de la lista. Un bug corregido deja una sola prueba, la que lo habría detectado.
- Se parametriza en vez de repetir. Los falsos viven junto a su adaptador.
- Las líneas de pruebas no superan las del código de producción.
- Las pruebas automáticas nunca hablan con el robot ni con la cámara reales.
- Antes de agregar pruebas, di cuántas y por qué.
