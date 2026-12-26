# web

Proyecto Astro en AWS Amplify (D39): panel de administración y de monitoreo, página del invitado, API de sesiones, envío de correos con Resend y limpieza diaria, sobre el Postgres de Amplify. Las reglas duras de la raíz (`../CLAUDE.md`) mandan sobre este archivo.

**Foco:** simpleza, una página del invitado rápida, una API idempotente, la privacidad del correo y el costo.

## Independencia (D36)

- No importa nada de `edge/`. El edge le habla por HTTPS con un token por equipo, y ambos comparten el contrato de datos solo como archivos.
- Dependencias y entorno propios: `package.json` y su lockfile. Las claves viven en AWS Parameter Store, no en `.env` (D42).
- Este archivo debe poder leerse sin el de la raíz, por si algún día `web/` se separa a su propio repositorio.

## Estructura (D35)

- Endpoints delgados en `src/pages/api/` que llaman funciones de `src/lib/` (*transaction script*). Sin capa de repositorios sobre la base.
- Componentes interactivos solo donde hacen falta. La página del invitado es casi estática y cacheable.
- El navegador nunca habla con la base: las credenciales solo existen en el servidor.
- El video no pasa por la web: el edge sube el crudo a S3 con un permiso temporal que da la API, Lambda lo renderiza (D40) y CloudFront lo entrega. La web guarda solo su ubicación.
- El panel de monitoreo solo muestra (D43): ningún endpoint puede mover el brazo. El servidor lee el último estado de cada equipo de AWS IoT Core (D58); el navegador nunca se conecta al broker.
- Las pantallas usan los estilos de `public/design/`, copia generada de `design/` (D54): no se edita aquí. Las reglas están en `design/DESIGN.md`.

## Pruebas

Herramienta: Vitest, que es lo habitual con Astro. Confírmala al crear el proyecto.

**Se prueba**
- El *upsert* de sesiones: subir dos veces la misma toma no duplica la fila.
- La autenticación del token del edge.
- La búsqueda por `share_code` y la respuesta cuando el video ya se borró.
- La limpieza: borrar las tomas vencidas, contadas desde que se grabaron (D57), con su video y su invitado, y con el plazo que está en la base (D47).
- La separación por evento: una toma nunca aparece en otro evento (D46).
- La validación de la carga de subida y que un reenvío no duplique el envío.
- El correo del invitado fuera de los logs.

**No se prueba**
- Componentes ni estilos. A lo sumo hay una prueba de humo de la página del invitado.
- Amplify, Resend ni AWS en sí.

**Reglas**
- Un cambio pequeño agrega como máximo una prueba, y solo si cambia un comportamiento de la lista. Un bug corregido deja una sola prueba, la que lo habría detectado.
- Se parametriza en vez de repetir.
- Las líneas de pruebas no superan las del código de producción.
- Las pruebas usan una base falsa o una local de prueba (por decidir). Nunca la base real. Nunca envían correos reales.
- Antes de agregar pruebas, di cuántas y por qué.

## Astro (reglas del generador)

Venían en el `AGENTS.md` que crea `npm create astro`. Se conservan aquí, en un solo archivo.

**Servidor de desarrollo:** arráncalo en segundo plano con `astro dev --background`. Se maneja con `astro dev stop`, `astro dev status` y `astro dev logs`.

**Documentación:** https://docs.astro.build. Consulta estas guías antes de tocar lo relacionado:

- [Páginas, rutas dinámicas y middleware](https://docs.astro.build/en/guides/routing/)
- [Componentes Astro](https://docs.astro.build/en/basics/astro-components/)
- [Componentes de React, Vue, Svelte u otros](https://docs.astro.build/en/guides/framework-components/)
- [Contenido y colecciones](https://docs.astro.build/en/guides/content-collections/)
- [Estilos y Tailwind](https://docs.astro.build/en/guides/styling/)
- [Varios idiomas](https://docs.astro.build/en/guides/internationalization/)
