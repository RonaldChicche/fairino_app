"""Escribe README.md y preview.html de cada componente, y la portada."""
import sys, re
from pathlib import Path
H=Path(__file__).resolve().parent; P=H.parent/'project/components'
sys.path.insert(0,str(H.parent.parent/'arquitectura-glambot/generators')); import build_screens
g=vars(build_screens)
iso,qr,person,F,STOP,SHARE,DOWN,CHAT,PLAY=[g[k] for k in('iso','qr','person','F','STOP','SHARE','DOWN','CHAT','PLAY')]
gs=re.sub(r'\{\{[^}]*\}\}','',g['gscene'])
row='display:flex;flex-wrap:wrap;gap:16px;align-items:center'
def comp(name,group,h,body,guide,sub='',full=False):
    d=P/name; d.mkdir(exist_ok=True)
    (d/'preview.html').write_text(f'<!-- @dsCard group="{group}" height={h}{f" subtitle={chr(34)}{sub}{chr(34)}" if sub else ""} -->\n<style>body{{margin:0}}</style>\n<div class="dz" style="padding:{0 if full else 24}px;min-height:{h}px">{body}</div>\n<script></script>\n')
    (d/'README.md').write_text(guide.strip()+'\n')
b=lambda c,t,x='': f'<button type="button" class="dz-btn {c}"{x}>{t}</button>'
comp('Button','Acciones',250,f'<div style="{row}">{b("dz-btn--lg","Siguiente invitado")}{b("","Compartir")}{b("dz-btn--ghost","Corregir correo")}{b("","Preparar","  disabled")}</div><div style="{row};margin-top:24px">{b("dz-btn--lg dz-btn--stop",STOP+"Detener")}{b("dz-btn--ghost",DOWN+"Descargar")}</div>','''
Botón con el corte del logo, para toda acción que no sea lanzar la toma.

- Clases: `dz-btn`; con `dz-btn--lg` es la acción principal, con `dz-btn--ghost` la secundaria y con `dz-btn--stop` es Detener.
- Un solo `dz-btn--lg` lleno por pantalla. El resto va en `--ghost`.
- El texto es un verbo y su objeto: "Preparar otra toma". Nunca "OK" ni "Reintentar".
- Dentro de un campo de color el botón lleno pasa solo a tinta con texto blanco.
''')
comp('GoButton','Acciones',440,'<div style="display:grid;place-items:center;height:390px"><button type="button" class="dz-go">GO</button></div>','''
El único botón que lanza una toma. Hay uno en toda la aplicación.

- Clase `dz-go`. Solo aparece cuando el brazo y la cámara están listos y hay correo.
- Se apaga (`disabled`) con el primer toque, antes de esperar respuesta. El identificador de la toma se crea al preparar la toma, no al tocar.
- No lo uses para nada más, aunque quede bonito.
''')
comp('Field','Formulario',290,'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:32px"><div style="display:grid;gap:16px"><div class="dz-input"><label for="a">Correo del invitado</label><input id="a" type="email" value="camila@ejemplo.com"><p class="dz-input-help">Se ve bien. Léeselo en voz alta para confirmar.</p></div><div class="dz-quick"><button type="button">@gmail.com</button><button type="button">@hotmail.com</button><button type="button">@outlook.com</button></div></div><div class="dz-input" data-state="error"><label for="b">Correo del invitado</label><input id="b" type="email" value="lucia@ejemplo"><p class="dz-input-help">Falta algo en el correo. Revisa la arroba y el final.</p></div></div>','''
Campo de texto con etiqueta visible y una línea de ayuda que se vuelve error.

- Clase `dz-input` en el contenedor, con `label`, `input` y `dz-input-help`. El error se marca con `data-state="error"`.
- `dz-quick` son los finales de correo de un toque. Úsalos siempre que se pida un correo: en una fila nadie quiere teclear.
- Va arriba de la pantalla, porque el teclado de la tablet tapa la mitad de abajo.
- El correo nunca va en la dirección de la página, ni en registros, ni se guarda en el navegador.
''')
o=lambda t,s,p: f'<button type="button" class="dz-option" aria-pressed="{p}"><b>{t}</b><small>{s}</small></button>'
comp('OptionCard','Formulario',136,f'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px">{o("Vuelta","Gira alrededor del grupo","true")}{o("Subida","De los pies a la cara","false")}{o("Acercamiento","Empieza lejos y entra","false")}</div>','''
Opción grande para elegir una entre pocas: evento, movimiento o formato.

- Clase `dz-option` en un `button`, con `b` para el nombre y `small` para una frase corta.
- La elegida lleva `aria-pressed="true"`: borde, relleno y visto, no solo color.
- Siempre hay una elegida de entrada. De dos a cuatro opciones; con más, usa una lista.
''')
s=lambda st,t,d='': f'<span class="dz-status" data-state="{st}"><span>{t}{f"<small>{d}</small>" if d else ""}</span></span>'
comp('Status','Estado',96,f'<div style="{row};gap:40px">{s("ok","Cámara conectada","Batería 82 %")}{s("wait","Sin internet, y se puede grabar","Los videos salen después")}{s("fail","Correo mal escrito","Corrígelo para enviarlo")}{s("rec","Grabando")}</div>','''
Marca de estado con forma, color y palabra.

- Clase `dz-status` con `data-state`: `ok`, `wait`, `fail` o `rec`.
- `ok` es un círculo con visto, `wait` una hoja con tres puntos, `fail` un cuadrado con signo y `rec` un punto con anillo. La forma basta para quien no distingue los colores.
- Estar sin internet es `wait`, no `fail`: se puede seguir grabando.
- `rec` solo cuando la cámara lo confirmó.
''')
comp('Notice','Estado',300,'<div style="display:grid;gap:12px"><div class="dz-notice"><b>Sin internet, y no pasa nada</b>Las tomas se guardan aquí y se envían solas cuando vuelva la red.</div><div class="dz-notice" data-state="fail"><b>Queda poca batería en la cámara</b>Conéctala antes del siguiente invitado.</div><div class="dz-notice" data-state="ok">Estás en el wifi del evento. Descárgalo antes de salir.</div></div>','''
Aviso de una o dos líneas dentro de una pantalla.

- Clase `dz-notice`, con `data-state` `fail` u `ok`; sin estado es espera.
- Primera línea en `b`: qué pasa. Después, qué hacer. Uno por pantalla.
- Para algo que detiene el trabajo usa una pantalla completa, no un aviso.
''')
sf=lambda k,t,d: f'<div class="dz-field" data-field="{k}" style="padding:32px;min-height:220px;display:flex;flex-direction:column;justify-content:flex-end;gap:8px"><p class="shout-sm">{t}</p><p class="body">{d}</p></div>'
comp('StateField','Estado',220,f'<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr))">{sf("go","¡A posar!","Listo o adelante")}{sf("wait","Guardando","Espera")}{sf("live","¡Acción!","En vivo o alto")}</div>','''
La pantalla entera en un color que dice el estado.

- Clase `dz-field` con `data-field`: `go`, `wait` o `live`.
- Dentro, textos, bordes, foco y botones cambian solos a tinta oscura.
- Se usa de la cuenta regresiva hasta guardar, y en la espera del invitado. El resto de pantallas va sobre `bg`.
- Sin barra superior: en esos segundos solo importan el momento y Detener.
''','',True)
comp('Countdown','Momentos',500,f'<div class="dz-field" data-field="go" style="min-height:500px;display:grid;place-items:center"><div class="dz-count" style="--done:2.6" role="timer" aria-label="3 segundos"><svg viewBox="0 0 400 400" aria-hidden="true"><path class="rail" d="{F}"></path><path class="run" pathLength="5" d="{F}"></path><path class="dot" pathLength="5" d="{F}"></path></svg><span class="count">3</span></div></div>','''
La cuenta de 5 segundos: el punto del logo recorre el corte mientras el número aterriza.

- Clase `dz-count`; la variable `--done` va de 0 a 5 y mueve el trazo y el punto.
- Alterna `data-beat` entre 0 y 1 en cada segundo para que el número entre de nuevo.
- La cuenta la lleva el equipo; la tablet solo la dibuja. En cero no se pasa a "Acción" hasta que el equipo diga que el brazo se mueve.
- Detener va siempre al lado.
''','',True)
comp('EventBrand','Marca',96,f'<div style="{row};gap:48px"><div class="dz-brand"><span class="dz-brand-plate" style="font-weight:700;letter-spacing:.14em;font-size:15px">AURORA</span><span class="dz-brand-name">Gala Aurora</span></div><span class="dz-by">{iso(20)}Hecho por Datzon</span></div>','''
El logo del negocio con el nombre del evento, y la firma de Datzon.

- `dz-brand` con `dz-brand-plate` (la imagen del logo, sobre blanco) y `dz-brand-name`. Sin logo, la placa lleva el nombre en texto.
- El negocio va arriba. Datzon firma abajo con `dz-by`, en pequeño, en las pantallas del invitado.
- El logo del negocio no se recolorea ni se recorta con el corte de Datzon.
''')
comp('QrCard','Entrega',420,f'<div class="dz-qr" style="width:344px">{qr()}<span style="font-size:20px">Escanea y mira tu video</span></div>','''
El código para abrir el video en el celular.

- Clase `dz-qr`. Tinta oscura sobre `plate`, en los dos temas, con margen blanco de cuatro módulos o más.
- Mínimo 240 px de lado en la tablet, para leerlo a un metro.
- Lleva a la página pública con su código al azar. Nunca incluye el correo ni un número correlativo.
''')
comp('VideoFrame','Entrega',500,f'<div class="dz-video" style="width:258px">{gs}<button type="button" class="dz-play" aria-label="Ver el video">{PLAY}</button></div>','''
El marco vertical del video con el corte del logo.

- Clase `dz-video` con un `video` (`playsinline`, `controls`, `preload="metadata"`, con `poster`). No arranca solo.
- `dz-play` es el botón de ver antes de la primera reproducción.
- Nada encima del video mientras corre. La imagen de este ejemplo es un dibujo: en la página va el primer cuadro real.
''')
pp=lambda x,c,u: person(x,20,1.0,c,u)
comp('Figures','Marca',330,f'<svg viewBox="0 0 640 290" style="width:100%;max-width:640px" role="img" aria-label="Tres personajes hechos con las piezas del logo">{pp(110,"var(--lime)","r")}{pp(320,"var(--coral)","b")}{pp(530,"var(--sky)","l")}</svg>','''
Personajes hechos con el punto, el trazo y el corte del isotipo.

- La cabeza es el punto, el cuerpo es el corte y los brazos son el trazo. No se agregan caras, ropa ni otros objetos.
- Tres poses: brazo derecho, brazo izquierdo y los dos arriba. Son siempre un grupo celebrando.
- Van donde no hay un video real que mostrar: la espera, la acción y los avisos. Nunca tapan ni decoran el video del invitado.
''')
(P/'Cover').mkdir(exist_ok=True)
(P/'Cover/preview.html').write_text(f'''<!-- @dsCard height=320 -->
<style>body{{margin:0}}.cv{{position:relative;width:960px;height:320px;background:var(--bg);overflow:hidden}}.cv svg{{position:absolute;inset:0}}.lime{{fill:var(--lime)}}.sky{{fill:var(--sky)}}.coral{{fill:var(--coral)}}.inkf{{fill:var(--on-color)}}.t{{fill:none;stroke:var(--on-color);stroke-width:22}}</style>
<div class="cv"><!-- bloques: lime 240x320, sky 240x160, coral 240x160. disposición: losa alta con dos apiladas a sangre. patrón: motivo literal, el punto y el trazo del isotipo ("todo sale del logo"). escalas: r-xl 96, r-lg 40. -->
<svg viewBox="0 0 960 320" aria-hidden="true"><path class="lime" d="M480 0H624a96 96 0 0 1 96 96V320H576a96 96 0 0 1-96-96z"></path><path class="sky" d="M720 0H920a40 40 0 0 1 40 40V160H760a40 40 0 0 1-40-40z"></path><path class="coral" d="M720 160H920a40 40 0 0 1 40 40V320H760a40 40 0 0 1-40-40z"></path>
<path class="t" d="M576 320V170a50 50 0 0 1 50-50h4"></path><circle class="inkf" cx="640" cy="120" r="34"></circle><path class="t" d="M720 84h70"></path><circle class="inkf" cx="812" cy="84" r="26"></circle><path class="t" d="M880 320v-50a34 34 0 0 0-34-34h-10"></path><circle class="inkf" cx="816" cy="236" r="26"></circle></svg>
<div style="position:absolute;left:32px;bottom:28px;width:430px"><div style="font-family:var(--font-display);font-size:64px;line-height:1;color:var(--ink);letter-spacing:-.02em">Datzon Eventos</div><p style="margin:16px 0 0;font:400 14px/1.4 var(--font-sans);color:var(--muted)">La marca Datzon, con la música encendida.</p></div></div>
''')
