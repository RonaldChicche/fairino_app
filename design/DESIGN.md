Datzon Eventos es el estilo de las pantallas que se usan en un evento: la del operador, en tablet o computadora; la del invitado, en su celular; y el panel de administración. Sale de la marca Datzon (Deep Space Industrial) y le sube el volumen para una fiesta. No reemplaza a la web corporativa ni al Studio.

## La idea

1. **El color de la pantalla es el estado.** Una persona a tres metros sabe qué pasa sin leer. `lime` es listo o adelante. `sky` es espera. `coral` es en vivo o alto. Nada más usa esos colores a pantalla completa.
2. **Todo sale del logo.** La esquina cortada, el trazo grueso y el punto que recorre un camino son el isotipo de Datzon. Con eso se hacen los botones, la cuenta regresiva y los personajes.
3. **Una pantalla, una acción.** Hay un solo botón principal por pantalla y siempre es el más grande.

## Qué se conserva de Datzon y qué cambia

| | Web de Datzon | Eventos |
|---|---|---|
| Fondo oscuro, `lime`, isotipo | Igual | Igual |
| Tipografías Michroma, Geist y JetBrains Mono | Igual | Igual |
| Curva de movimiento, sin rebotes | Igual | Igual |
| Lima a pantalla completa | Casi nunca | Solo para el estado listo o adelante |
| Otros colores | Ninguno | `sky` y `coral`, cada uno con un solo significado |
| Esquinas | 4 y 8 px | Corte del logo: dos vivas y dos redondas |
| Títulos | Michroma en todo | Michroma solo en exclamaciones; lo demás en Geist |
| Botones | Mono de 13 px | Geist de 20 px, 56 px de alto como mínimo |
| Ilustración | Prohibida | Solo los personajes hechos con el logo |

## Voz

- Español, de **tú**. Al operador se le habla corto y con verbo: "Preparar otra toma". Al invitado, con alegría y sin exagerar: "Tu momento, en cámara lenta".
- Una exclamación por pantalla, y solo en los momentos: "¡A sus marcas!", "¡Acción!", "¡Qué tal toma!". Los errores nunca llevan exclamación.
- Un error dice qué pasó y qué hacer: "El brazo no se movió. La cámara no confirmó que estuviera grabando. Revisa que esté encendida y con el cable puesto, y prepara otra toma."
- Nunca se muestra jerga: ni render, ni API, ni códigos de error. Se dice "el brazo" y "la cámara", sin marcas.
- Sin emojis y sin raya larga. El correo del invitado solo aparece en la tablet del operador.

## Color

- Dos temas: **Noche** (`data-theme="dark"`, el normal) y **Día** (`data-theme="light"`, para exteriores con sol).
- Sobre `lime`, `sky` y `coral` la tinta es siempre `on-color`. Nunca texto blanco.
- `lime` nunca es texto ni logo sobre claro: usa `lime-text`, que cambia con el tema.
- Ningún estado se dice solo con color. Cada uno lleva su forma (círculo con visto, hoja con tres puntos, cuadrado con signo) y una palabra.
- Los colores de las pantallas son de Datzon en todos los eventos. El negocio pone su logo y su nombre sobre `plate`; no cambia la paleta. Su estilo completo (logo, marco y cierre) va en el video.

## Tipografía

- `count` y `shout` (Michroma) son para el número y la exclamación. Nunca un párrafo ni un botón.
- `title`, `heading`, `body-lg`, `body`, `label` y `action` (Geist) son todo lo que se lee. Una frase nunca baja de 15 px en el celular ni de 16 px en la tablet.
- `data` (JetBrains Mono) es para horas, porcentajes y tiempos.
- Las fuentes se sirven desde el propio equipo. La tablet trabaja sin internet: nada de enlaces a Google Fonts ni a otro servidor.

## Forma y espacio

- El corte: `border-radius: r-sm R r-sm R`, donde R es `r-md` en botones y opciones, `r-lg` en paneles, video y QR, y `r-xl` en GO. Las esquinas redondas son siempre arriba a la derecha y abajo a la izquierda, como el logo.
- Lo que se toca mide `touch` o más. La acción principal y Detener miden `touch-lg` o más.
- Sin sombras. La profundidad son capas de `bg-2`, `bg`, `surface` y `surface-2`, con borde `line`.

## Tamaños

- Toda pantalla se adapta de 360 px a pantalla grande. Se mide contra su contenedor (`dz-app` o `dz-page`), no contra la ventana, así que un mismo bloque sirve en cualquier sitio.
- `dz-app` ocupa la pantalla completa y solo se desplaza el centro: operador y panel. `dz-page` crece con su contenido: invitado.
- Dos columnas (`dz-split`) pasan a una por debajo de 1000 px. Las listas (`dz-rows`) se apilan, y un diálogo sube desde abajo por debajo de 600 px.
- `dz-moment` acomoda la cuenta y la acción: lado a lado en horizontal, en columna en vertical. Detener y GO siempre se ven sin desplazarse.
- La acción principal va en `dz-actions`, que se queda pegada abajo si el contenido no cabe.

## Movimiento

- Una curva, `ease`. El toque dura `t-tap`, el cambio de pantalla `t-move`.
- Nada rebota. Un número aterriza, un punto recorre el trazo.
- El festejo dura `t-party`, una vez, y solo cuando el video ya está guardado.
- La animación acompaña al estado, no lo inventa: la tablet pinta "Acción" cuando el equipo dice que el brazo se mueve. Un contador en la tablet nunca decide eso.
- Con movimiento reducido, todo queda quieto y se entiende igual.

## Seguridad en pantalla

- **Detener** está visible durante toda la cuenta y todo el movimiento, en el mismo sitio, con la mano ya encima. No pide confirmación.
- GO se apaga con el primer toque. Tocarlo dos veces no lanza dos tomas.
- Después de un fallo nada se repite solo. El botón dice "Preparar otra toma", no "Reintentar".
- Siempre hay una salida visible: "Eventos" en la barra para cambiar de evento, "Cancelar" en un diálogo. Durante la cuenta y el movimiento la única salida es Detener.
- La pantalla no es la protección: recuerda la zona libre y el paro de emergencia, no los reemplaza.

## Iconos

- Trazo de 2.4 px sobre 24, puntas cuadradas, en el color del texto. Solo los necesarios: compartir, descargar, mensaje, detener y ver. Un icono siempre va con su palabra, salvo ver un video.

## Consuming this system

Es CSS puro: sirve igual en HTML plano y en Astro, sin librerías.

1. Carga `tokens.css` y después `components.css`. Ya están copiados en cada proyecto: `edge/src/edge/server/static/design/` y `web/public/design/`.
2. Pon la clase `dz` y `data-theme` en el contenedor de la pantalla.
3. Usa las clases `dz-*` y las variables. Cada componente tiene su guía y su ejemplo en `components/`.
4. Nada de colores ni fuentes sueltos. Si falta algo, agrégalo aquí y no en la pantalla. Única excepción: un correo (`web/src/emails/`) escribe los colores de la paleta a mano, porque los programas de correo no leen variables.

## Cómo cambiar el sistema

La fuente es la carpeta `design/` del repositorio (D54). Los valores se cambian en `tokens.json`; `tokens.css` y las copias se generan.

- `python3 design/sync.py` genera y copia. Avisa si un par de colores no llega al contraste mínimo.
- `python3 design/sync.py --check` es lo que corre GitHub en cada cambio.
- `python3 design/sync.py --artifact CARPETA` arma los archivos del [artifact](https://claude.ai/artifact/LrersEkZ6VgjwJb97Y3c6M), que es la vista para mirarlo. Ahí `components.css` se llama `components/bundle.css`.
