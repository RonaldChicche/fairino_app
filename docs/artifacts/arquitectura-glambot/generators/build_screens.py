"""Genera las pantallas del evento (operador e invitado) como tableros .dc.html y las ubica en canvas.json."""
import re, sys, json, shutil, datetime
from pathlib import Path
HERE=Path(__file__).resolve().parent; SISTEMA=HERE.parent.parent/'datzon-eventos/project'
DS='ds/datzon-eventos'
ISO='M60.5 55C64.6421 55 68 58.3579 68 62.5C68 66.6421 64.6421 70 60.5 70C57.2347 70 54.4585 67.9127 53.4287 65H30V90H70V120H30C13.4315 120 0 106.569 0 90V60H53.4287C54.4585 57.0873 57.2347 55 60.5 55ZM120 120H80V90H90V65H120V120ZM90 0C106.569 0 120 13.4315 120 30V60H90V30H50V0H90ZM40 30H30V55H0V0H40V30Z'
def iso(size,fill='var(--lime-text)',extra=''): return f'<svg width="{size}" height="{size}" viewBox="0 0 120 120" aria-hidden="true" style="flex:none{extra}"><path d="{ISO}" style="fill:{fill}"></path></svg>'
def qr():
    s=(HERE/'icons/qr-ejemplo.svg').read_text(); d=re.search(r' d="([^"]+)"',s)[1]; rows={}
    for x,y in re.findall(r'M(\d+),(\d+)h1',d): rows.setdefault(int(y),[]).append(int(x))
    p=''
    for y,xs in rows.items():
        i=0
        while i<len(xs):
            j=i
            while j+1<len(xs) and xs[j+1]==xs[j]+1: j+=1
            p+=f'M{xs[i]} {y}h{j-i+1}v1h-{j-i+1}z'; i=j+1
    return f'<svg viewBox="0 0 33 33" role="img" aria-label="Código QR de ejemplo" shape-rendering="crispEdges"><path d="{p}" style="fill:var(--on-color)"></path></svg>'
ST='fill:none;stroke-width:22;'
def person(x,y,s,c,up='r'):
    """Invitado hecho con el punto, el trazo y el corte del isotipo."""
    r=f'<path d="M34 104h10a26 26 0 0 0 26-26V34" style="{ST}stroke:{c}"></path>'; l=f'<path d="M-34 104h-10a26 26 0 0 0-26 26v40" style="{ST}stroke:{c}"></path>'
    if up=='l': r,l=l.replace('M-34 104h-10a26 26 0 0 0-26 26','M34 104h10a26 26 0 0 1 26 26'), r.replace('M34 104h10a26 26 0 0 0 26-26','M-34 104h-10a26 26 0 0 1-26-26')
    if up=='b': l=r.replace('M34 104h10a26 26 0 0 0 26-26','M-34 104h-10a26 26 0 0 1-26-26')
    return f'<g transform="translate({x} {y}) scale({s})"><circle cx="0" cy="46" r="30" style="fill:{c}"></circle>{l}{r}<path d="M-34 90H8a26 26 0 0 1 26 26v134H-8a26 26 0 0 1-26-26z" style="fill:{c}"></path></g>'
def scene(vb,people,orbit,extra=''):
    cx,cy,r=orbit
    return (f'<svg viewBox="{vb}" preserveAspectRatio="xMidYMid slice" aria-hidden="true">{extra}'
      f'<circle cx="{cx}" cy="{cy}" r="{r}" style="fill:none;stroke:var(--surface-3);stroke-width:14"></circle>'
      f'<path d="M{cx-r} {cy}a{r} {r} 0 0 1 {r}-{r}" style="fill:none;stroke:var(--lime);stroke-width:14"></path>'
      f'<circle cx="{cx}" cy="{cy-r}" r="20" style="fill:var(--lime)"></circle>{"".join(people)}</svg>')
def confetti(items):
    o=''
    for i,(x,y,k,c,sz,rot,fx,fy) in enumerate(items):
        shape={'dot':'border-radius:50%','cut':'border-radius:2px 50% 2px 50%','bar':f'height:{sz//3}px'}[k]
        o+=f'<span style="position:absolute;left:{x}px;top:{y}px;width:{sz}px;height:{sz}px;background:var(--{c});rotate:{rot}deg;--fx:{fx}px;--fy:{fy}px;{shape}"></span>'
    return f'<div class="dz-party" aria-hidden="true" style="position:absolute;inset:0;pointer-events:none">{o}</div>'
def ico(d,s=26): return f'<svg width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="square" aria-hidden="true">{d}</svg>'
STOP='<svg width="28" height="28" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h16v16H4z" fill="currentColor"></path></svg>'
SHARE=ico('<path d="M12 15V4M8 7.5L12 3.5l4 4M5 12v8h14v-8"></path>'); DOWN=ico('<path d="M12 4v11M8 11.5l4 4 4-4M5 20h14"></path>')
CHAT=ico('<path d="M5 5h14v11h-8l-4 4v-4H5z"></path>')
PLAY='<svg width="34" height="34" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3.5v17l14-8.5z" fill="currentColor"></path></svg>'

def page(title,w,h,body,props,script,lang='es'):
    return f'''<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
<link rel="stylesheet" href="{DS}/tokens.css">
<link rel="stylesheet" href="{DS}/components/bundle.css">
</head>
<body>
<x-dc>
<helmet>
<style>
body{{margin:0}}
a{{color:#aad900}}a:hover{{color:#c5f632}}
</style>
</helmet>
{body}
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{json.dumps({**props,"$preview":{"width":w,"height":h}},ensure_ascii=False)}'>
{script}
</script>
</body>
</html>
'''
IF=lambda k,b,v='false': f'<sc-if value="{{{{{k}}}}}" hint-placeholder-val="{{{{ {v} }}}}">{b}</sc-if>'
H=lambda s:'{{'+s+'}}'

# ---------- Operador ----------
brand=lambda name='Gala Aurora': f'<div class="dz-brand"><span class="dz-brand-plate" style="font-weight:700;letter-spacing:.14em;font-size:15px">AURORA</span><span class="dz-brand-name">{name}</span></div>'
bar=f'''<header style="position:absolute;left:0;right:0;top:0;height:80px;padding:0 32px;display:flex;align-items:center;gap:20px;background:var(--bg-2);border-bottom:1px solid var(--line)">
{iso(34)}{brand()}
<div style="margin-left:auto;display:flex;gap:28px;align-items:center">
<span class="dz-status">Brazo</span><span class="dz-status">Cámara</span><span class="dz-status" data-state="{H('red')}">{H('redTexto')}</span>
<button type="button" class="dz-btn dz-btn--ghost" style="font-size:17px;min-height:56px;padding:0 20px" onClick="{H('irTomas')}">Tomas <span class="data">{H('nTomas')}</span></button></div></header>'''
main='position:absolute;left:32px;right:32px;top:112px;bottom:32px;'
opt=lambda t,s,on,click,dis='': f'<button type="button" class="dz-option" aria-pressed="{on}" onClick="{click}"{dis}><b>{t}</b><small>{s}</small></button>'

inicio=f'''<main class="dz-enter" style="{main}display:grid;grid-template-columns:1fr 440px;gap:32px">
<section style="display:flex;flex-direction:column;gap:24px"><h1 class="title">¿Qué evento es hoy?</h1>
<div style="display:grid;gap:12px"><sc-for list="{H('eventos')}" as="e" hint-placeholder-count="3">{opt(H('e.nombre'),H('e.detalle'),H('e.on'),H('e.pick'))}</sc-for></div>
<button type="button" class="dz-btn dz-btn--lg" style="margin-top:auto" onClick="{H('irRegistro')}">Empezar a grabar</button></section>
<section class="dz-panel" style="display:flex;flex-direction:column;gap:22px;padding:28px"><h2 class="heading">Antes de abrir la fila</h2>
<span class="dz-status"><span>Brazo conectado<small>Todo en su posición inicial</small></span></span>
<span class="dz-status"><span>Cámara conectada<small>Batería <span class="data">82 %</span>, espacio para 310 tomas</small></span></span>
<span class="dz-status" data-state="{H('red')}"><span>{H('redTitulo')}<small>{H('redDetalle')}</small></span></span>
<span class="dz-status"><span>Disco con espacio<small><span class="data">214 GB</span> libres</small></span></span>
<div class="dz-notice" style="margin-top:auto;background:transparent;border:2px solid var(--line-strong);color:var(--ink)"><b>Revisa la zona</b>Nadie al alcance del brazo mientras se mueve, y el paro de emergencia a la mano.</div></section></main>'''

ruta_svg=lambda d,x,y: f'<svg width="72" height="48" viewBox="0 0 72 48" aria-hidden="true" style="margin-bottom:6px"><path d="{d}" style="fill:none;stroke:var(--line-strong);stroke-width:7"></path><circle cx="{x}" cy="{y}" r="8" style="fill:var(--lime-text)"></circle></svg>'
R=[('Vuelta','Gira alrededor del grupo','M8 40V28a20 20 0 0 1 20-20h16a20 20 0 0 1 20 20v2',64,34),('Subida','De los pies a la cara','M10 42h20a14 14 0 0 0 14-14V10',44,10),('Acercamiento','Empieza lejos y entra','M8 24h50',58,24)]
rutas=''.join(f'<button type="button" class="dz-option" style="justify-content:flex-start;padding-right:20px" aria-pressed="{H(f"ruta{i}")}" onClick="{H(f"pickRuta{i}")}">{ruta_svg(d,x,y)}<b>{t}</b><small>{s}</small></button>' for i,(t,s,d,x,y) in enumerate(R))
registro=f'''<main class="dz-enter" style="{main}display:grid;grid-template-columns:1fr 1fr;gap:32px">
<section style="display:flex;flex-direction:column;gap:24px"><h1 class="title">¿A quién grabamos?</h1>
<div class="dz-input" data-state="{H('correoEstado')}"><label for="correo">Correo del invitado</label>
<input id="correo" type="email" inputmode="email" autocomplete="off" placeholder="nombre@correo.com" value="{H('correo')}" onChange="{H('escribe')}" aria-describedby="correo-ayuda">
<p class="dz-input-help" id="correo-ayuda">{H('correoAyuda')}</p></div>
<div class="dz-quick"><sc-for list="{H('dominios')}" as="d" hint-placeholder-count="4"><button type="button" onClick="{H('d.pick')}">{H('d.t')}</button></sc-for></div>
<p class="body muted" style="max-width:44ch">Solo lo usamos para enviarle su video. Se borra con todo lo demás a los pocos días del evento.</p></section>
<section style="display:flex;flex-direction:column;gap:20px"><h2 class="heading">¿Qué movimiento?</h2>
<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px">{rutas}</div>
<h2 class="heading" style="margin-top:8px">¿Qué formato?</h2>
<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px">{opt('Vertical','Cámara lenta, para historias',H('fmt0'),H('pickFmt0'))}{opt('Amplio','Para pantalla o televisor',H('fmt1'),H('pickFmt1'))}</div>
<button type="button" class="dz-btn dz-btn--lg" style="margin-top:auto" onClick="{H('irLista')}">Preparar la toma</button></section></main>'''

lista=f'''<main class="dz-enter" style="{main}display:grid;grid-template-columns:1fr 480px;gap:32px">
<section style="display:flex;flex-direction:column;gap:20px"><h1 class="shout" style="max-width:11ch">¡A sus marcas!</h1>
<p class="body-lg" style="max-width:34ch">Cuando estén en su lugar, toca GO. Tienen 5 segundos para la pose.</p>
<dl style="margin:12px 0 0;display:grid;grid-template-columns:140px 1fr;gap:12px 16px;font-size:18px"><dt class="muted">Correo</dt><dd style="margin:0;font-weight:600">{H('correo')}</dd><dt class="muted">Movimiento</dt><dd style="margin:0;font-weight:600">{H('rutaNombre')}</dd><dt class="muted">Formato</dt><dd style="margin:0;font-weight:600">{H('fmtNombre')}</dd></dl>
<div style="margin-top:auto;display:flex;gap:16px;align-items:center"><button type="button" class="dz-btn dz-btn--ghost" onClick="{H('irRegistro')}">Cambiar algo</button><span class="body muted">Nadie al alcance del brazo.</span></div></section>
<div style="display:grid;place-items:center"><button type="button" class="dz-go" onClick="{H('go')}">GO</button></div></main>'''

F='M14 14H310A76 76 0 0 1 386 90V386H90A76 76 0 0 1 14 310Z'
stopbtn=f'<button type="button" class="dz-btn dz-btn--lg" style="width:440px;min-height:112px;font-size:32px" onClick="{H("detener")}">{STOP}Detener</button>'
def field(kind,left,right): return f'''<main class="dz-field" data-field="{kind}" style="position:absolute;inset:0;padding:48px 64px;display:grid;grid-template-columns:480px 1fr;gap:64px;align-items:center">{left}<section style="height:100%;display:flex;flex-direction:column;gap:20px;justify-content:center;align-items:flex-start">{right}</section></main>'''
cuenta=field('go',f'''<div class="dz-count" style="--done:{H('hecho')}" role="timer" aria-label="{H('n')} segundos"><svg viewBox="0 0 400 400" aria-hidden="true"><path class="rail" d="{F}"></path><path class="run" pathLength="5" d="{F}"></path><path class="dot" pathLength="5" d="{F}"></path></svg><span class="count" data-beat="{H('beat')}">{H('n')}</span></div>''',
f'''<h1 class="shout">{H('grito')}</h1><p class="body-lg" style="max-width:30ch;font-weight:500">{H('gritoDetalle')}</p>
<div style="margin-top:12px;min-height:40px">{IF('graba','<span class="dz-status" data-state="rec" style="font-size:20px">La cámara ya está grabando</span>')}{IF('noGraba','<span class="dz-status" data-state="wait" style="font-size:20px">La cámara está por arrancar</span>','true')}</div><div style="margin-top:48px">{stopbtn}</div>''')
people=lambda: [person(170,150,1.0,'var(--on-color)','r'),person(310,170,.92,'var(--on-color)','l')]
accion=field('live',f'''<svg viewBox="0 0 480 480" aria-hidden="true" style="width:480px"><circle cx="240" cy="240" r="214" style="fill:none;stroke:rgba(16,20,26,.2);stroke-width:18"></circle><g class="dz-orbit"><path d="M26 240a214 214 0 0 1 214-214" style="fill:none;stroke:var(--on-color);stroke-width:18"></path><circle cx="240" cy="26" r="25" style="fill:var(--on-color)"></circle></g>{person(164,112,1.0,'var(--on-color)','r')}{person(326,130,.92,'var(--on-color)','l')}</svg>''',
f'''<h1 class="shout">¡Acción!</h1><p class="body-lg" style="font-weight:500">Movimiento {H('rutaNombre')}, <span class="data" style="font-size:20px">{H('seg')}</span> de <span class="data" style="font-size:20px">4.0 s</span></p>
<div style="width:100%;max-width:520px;height:18px;border-radius:0 9px 0 9px;background:rgba(16,20,26,.2);overflow:hidden;margin-top:8px"><div style="height:100%;width:{H('avance')};background:var(--on-color)"></div></div><div style="margin-top:48px">{stopbtn}</div>''')
wait=lambda t,d,pie: field('wait',f'<div style="display:grid;place-items:center;width:480px;height:480px">{iso(300,"var(--on-color)")}</div>',f'<h1 class="shout">{t}</h1><p class="body-lg" style="max-width:30ch;font-weight:500">{d}</p>{pie}')
espera=wait('Un segundo','La cámara todavía no confirma que graba. El brazo no se mueve hasta tener esa señal.',f'<div style="margin-top:48px">{stopbtn}</div>')
guardando=wait('Guardando','Bajamos el video de la cámara y revisamos la copia. Ya pueden salir de la zona.','')

C=[(560,96,'cut','lime',44,20,-160,260),(640,60,'dot','coral',26,0,-120,300),(700,140,'bar','sky',42,35,-60,240),(1180,70,'cut','sky',38,-30,200,280),(1110,40,'dot','lime',22,0,160,320),(900,96,'bar','coral',44,-40,60,200),(660,560,'dot','sky',24,0,-100,-160),(1214,620,'cut','coral',40,50,200,-200),(740,690,'bar','lime',40,-20,-180,-220)]
resultado=f'''<main style="{main}display:grid;grid-template-columns:1fr 400px;gap:64px">{confetti([(x-32,y-40,*r) for x,y,*r in C])}
<section class="dz-enter" style="display:flex;flex-direction:column;gap:20px;position:relative"><h1 class="shout" style="max-width:9ch">¡Qué tal toma!</h1>
<p class="body-lg" style="max-width:32ch">Si escanean el código ahora, el video les aparece ahí mismo cuando esté listo.</p>
<div style="display:grid;gap:16px;margin-top:8px"><span class="dz-status"><span>Video guardado<small>Copia revisada en este equipo</small></span></span><span class="dz-status" data-state="wait"><span>{H('subida')}<small>Irá a {H('correo')}</small></span></span></div>
<div style="margin-top:auto;display:flex;gap:16px"><button type="button" class="dz-btn dz-btn--lg" onClick="{H('irRegistro2')}">Siguiente invitado</button><button type="button" class="dz-btn dz-btn--ghost dz-btn--lg" style="font-size:20px" onClick="{H('irTomas')}">Corregir correo</button></div></section>
<div class="dz-enter" style="align-self:center;position:relative"><div class="dz-qr" style="padding:36px 32px 28px">{qr()}<span style="font-size:20px">Escanea y mira tu video</span></div></div></main>'''

fallo_l=lambda t,d,b,extra='': f'''<main class="dz-enter" style="{main}display:grid;grid-template-columns:420px 1fr;gap:64px;align-items:center">
<div style="height:100%;display:grid;place-items:center;border-radius:var(--cut);background:var(--coral);color:var(--on-color)"><svg viewBox="0 0 200 240" width="260" aria-hidden="true"><path d="M64 20h46a26 26 0 0 1 26 26v104H90a26 26 0 0 1-26-26z" style="fill:var(--on-color)"></path><circle cx="100" cy="200" r="30" style="fill:var(--on-color)"></circle></svg></div>
<section style="display:flex;flex-direction:column;gap:20px;align-items:flex-start"><h1 class="title" style="max-width:18ch">{t}</h1><p class="body-lg" style="max-width:42ch">{d}</p>{extra}
<div style="display:flex;gap:16px;margin-top:24px">{b}</div></section></main>'''
fallo=fallo_l('El brazo no se movió','La cámara no confirmó que estuviera grabando. Revisa que la cámara esté encendida y con el cable puesto, y prepara otra toma. Nada se repite solo.',f'<button type="button" class="dz-btn dz-btn--lg" onClick="{H("irLista")}">Preparar otra toma</button><button type="button" class="dz-btn dz-btn--ghost dz-btn--lg" style="font-size:20px" onClick="{H("irInicio")}">Ver los equipos</button>')
detenida=fallo_l('Detuviste la toma','No se envía a nadie. Antes de seguir, mira que el brazo esté quieto y la zona libre.',f'<button type="button" class="dz-btn dz-btn--lg" onClick="{H("irLista")}">Preparar otra toma</button><button type="button" class="dz-btn dz-btn--ghost dz-btn--lg" style="font-size:20px" onClick="{H("irInicio")}">Volver al inicio</button>')

tomas=f'''<main class="dz-enter" style="{main}display:flex;flex-direction:column;gap:20px"><div style="display:flex;align-items:center;gap:24px"><h1 class="title">Tomas de hoy</h1><button type="button" class="dz-btn" style="margin-left:auto" onClick="{H('irRegistro')}">Grabar otra</button></div>
{IF('sinRed','<div class="dz-notice"><b>Sin internet, y no pasa nada</b>Las tomas se guardan aquí y se envían solas cuando vuelva la red.</div>')}
<ul class="dz-panel" style="padding:8px 24px;display:grid"><sc-for list="{H('filas')}" as="t" hint-placeholder-count="6"><li style="display:grid;grid-template-columns:70px 150px 1fr 230px 150px;gap:16px;align-items:center;min-height:76px;border-bottom:1px solid {H('t.linea')}"><span class="data">{H('t.hora')}</span><span style="font-weight:600">{H('t.ruta')}</span><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">{H('t.correo')}</span><span class="dz-status" data-state="{H('t.estado')}">{H('t.texto')}</span><button type="button" class="dz-btn dz-btn--ghost" style="font-size:17px;padding:0 12px;min-height:56px" onClick="{H('t.accion')}">{H('t.boton')}</button></li></sc-for></ul></main>'''

oper_body=f'<div class="dz" data-theme="{H("tema")}" style="position:relative;width:1280px;height:800px;overflow:hidden">'+IF('barra',bar,'true')+''.join(IF(k,b,'true' if k=='inicio' else 'false') for k,b in [('inicio',inicio),('registro',registro),('lista',lista),('cuenta',cuenta),('espera',espera),('accion',accion),('guardando',guardando),('resultado',resultado),('fallo',fallo),('detenida',detenida),('tomas',tomas)])+'</div>'
oper_js='''class Component extends DCLogic {
  constructor(props) {
    super(props);
    const p = props.pantalla ?? 'inicio';
    this.timers = [];
    this.state = { p, n: p === 'cuenta' ? 3 : 5, hecho: p === 'cuenta' ? 2.6 : 0, seg: 2.6, ev: 0, ruta: 0, fmt: 0, correo: p === 'inicio' ? '' : 'camila@ejemplo.com', error: '' };
  }
  componentDidUpdate(prev) { if (prev.pantalla !== this.props.pantalla) { this.limpia(); this.setState({ p: this.props.pantalla ?? 'inicio' }); } }
  componentWillUnmount() { this.limpia(); }
  limpia() { this.timers.forEach(clearTimeout); this.timers = []; }
  luego(ms, f) { this.timers.push(setTimeout(f, ms)); }
  ir(p) { this.limpia(); this.setState({ p, error: '' }); }
  go() {
    if (this.state.p !== 'lista') return;
    this.limpia();
    this.setState({ p: 'cuenta', n: 5, hecho: 0 });
    this.luego(40, () => this.setState({ hecho: 1 }));
    for (let i = 1; i < 5; i++) this.luego(i * 1000, () => this.setState({ n: 5 - i, hecho: i + 1 }));
    const falla = (this.props.escenario ?? 'todo bien') === 'la cámara no confirma';
    this.luego(5000, () => falla ? this.setState({ p: 'espera' }) : this.accion());
    if (falla) this.luego(9000, () => this.setState({ p: 'fallo' }));
  }
  accion() {
    this.setState({ p: 'accion', seg: 0 });
    for (let i = 1; i <= 40; i++) this.luego(i * 100, () => this.setState({ seg: i / 10 }));
    this.luego(4100, () => this.setState({ p: 'guardando' }));
    this.luego(6300, () => this.setState({ p: 'resultado' }));
  }
  renderVals() {
    const s = this.state, sinRed = (this.props.escenario ?? 'todo bien') === 'sin internet';
    const falla = this.props.escenario === 'la cámara no confirma';
    const rutas = ['Vuelta', 'Subida', 'Acercamiento'], graba = s.n <= 1 && !falla;
    const es = (k) => s.p === k, on = (b) => (b ? 'true' : 'false');
    const valido = /^[^@\\s]+@[^@\\s]+\\.[^@\\s]{2,}$/.test(s.correo);
    const v = {
      tema: (this.props.tema ?? 'noche') === 'día' ? 'light' : 'dark',
      barra: !['cuenta', 'espera', 'accion', 'guardando'].includes(s.p), sinRed,
      red: sinRed ? 'wait' : 'ok', redTexto: sinRed ? 'Sin internet' : 'Internet',
      redTitulo: sinRed ? 'Sin internet, y se puede grabar' : 'Internet suficiente',
      redDetalle: sinRed ? 'Los videos se guardan aquí y salen después' : 'Los videos salen al terminar cada toma',
      subida: sinRed ? 'Se enviará cuando vuelva internet' : 'Subiendo a la nube', nTomas: '6',
      irInicio: () => this.ir('inicio'), irTomas: () => this.ir('tomas'), irRegistro: () => this.ir('registro'),
      irRegistro2: () => { this.setState({ correo: '' }); this.ir('registro'); },
      irLista: () => { if (!valido) this.setState({ p: 'registro', error: s.correo ? 'Falta algo en el correo. Revisa la arroba y el final.' : 'Escribe el correo para enviarle su video.' }); else this.ir('lista'); },
      go: () => this.go(), detener: () => this.ir('detenida'),
      eventos: [['Gala Aurora', 'Hoy, de 19:00 a 23:30'], ['Aniversario Nórdica', 'Mañana, de 18:00 a 22:00'], ['Prueba de equipos', 'Sin invitados ni correos']].map((e, i) => ({ nombre: e[0], detalle: e[1], on: on(s.ev === i), pick: () => this.setState({ ev: i }) })),
      correo: s.correo, escribe: (e) => this.setState({ correo: e.target.value.trim(), error: '' }),
      correoEstado: s.error ? 'error' : 'ok', correoAyuda: s.error || (valido ? 'Se ve bien. Léeselo en voz alta para confirmar.' : 'Toca un final para no escribirlo.'),
      dominios: ['@gmail.com', '@hotmail.com', '@outlook.com', '@icloud.com'].map((t) => ({ t, pick: () => this.setState({ correo: s.correo.split('@')[0] + t, error: '' }) })),
      rutaNombre: rutas[s.ruta], fmtNombre: ['Vertical, cámara lenta', 'Amplio'][s.fmt],
      fmt0: on(s.fmt === 0), fmt1: on(s.fmt === 1), pickFmt0: () => this.setState({ fmt: 0 }), pickFmt1: () => this.setState({ fmt: 1 }),
      n: String(s.n), beat: String(s.n % 2), hecho: String(s.hecho), graba, noGraba: !graba,
      grito: ['¡Ya!', '¡Sonrían!', '¡Con todo!', '¡Esa pose!', '¡A posar!'][s.n - 1] ?? '¡A posar!', gritoDetalle: 'El brazo arranca cuando la cuenta llega a cero y la cámara confirma que graba.',
      seg: s.seg.toFixed(1), avance: (s.seg / 4) * 100 + '%',
      filas: [['21:47', 'Vuelta', 'camila@ejemplo.com', 'subiendo'], ['21:42', 'Subida', 'diego.ramos@ejemplo.com', 'subiendo'], ['21:38', 'Vuelta', 'lucia@ejemplo', 'falla'], ['21:31', 'Acercamiento', 'mesa.doce@ejemplo.com', 'ok'], ['21:26', 'Vuelta', 'andrea.p@ejemplo.com', 'ok'], ['21:20', 'Subida', 'renzo@ejemplo.com', 'ok']].slice(0, sinRed ? 5 : 6).map((t, i, a) => ({
        hora: t[0], ruta: t[1], correo: t[2], linea: i === a.length - 1 ? 'transparent' : 'var(--line)',
        estado: t[3] === 'ok' ? 'ok' : t[3] === 'falla' ? 'fail' : 'wait',
        texto: t[3] === 'ok' ? 'Enviado' : t[3] === 'falla' ? 'Correo mal escrito' : sinRed ? 'Espera internet' : 'Subiendo',
        boton: t[3] === 'ok' ? 'Reenviar' : 'Corregir', accion: () => {} }))
    };
    rutas.forEach((_, i) => { v['ruta' + i] = on(s.ruta === i); v['pickRuta' + i] = () => this.setState({ ruta: i }); });
    ['inicio', 'registro', 'lista', 'cuenta', 'espera', 'accion', 'guardando', 'resultado', 'fallo', 'detenida', 'tomas'].forEach((k) => { v[k] = es(k); });
    return v;
  }
}'''
OP=['inicio','registro','lista','cuenta','espera','accion','guardando','resultado','fallo','detenida','tomas']
oper_props={"pantalla":{"editor":"enum","options":OP,"default":"inicio","section":"Prueba"},"escenario":{"editor":"enum","options":["todo bien","la cámara no confirma","sin internet"],"default":"todo bien","section":"Prueba"},"tema":{"editor":"enum","options":["noche","día"],"default":"noche","section":"Prueba"}}
PAGES={}
PAGES['Operador']=(page('Operador',1280,800,oper_body,oper_props,oper_js))

# ---------- Invitado ----------
gh=f'''<header style="display:flex;align-items:center;justify-content:space-between;padding:16px 20px 0">{brand()}</header>'''
by=lambda fill='var(--lime-text)': f'<span class="dz-by">{iso(20,fill)}Hecho por Datzon</span>'
gscene=scene('0 0 270 480',[person(76,248,.72,'var(--plate)','r'),person(198,256,.7,'var(--coral)','l'),person(136,300,.76,'var(--sky)','b')],(135,150,108))
video=f'<div class="dz-video" style="width:{{w}}px;margin:0 auto">{gscene}<button type="button" class="dz-play" aria-label="Ver el video">{PLAY}</button></div>'
listo=f'''<main class="dz-enter" style="min-height:844px;display:flex;flex-direction:column;gap:16px">{gh}
<h1 class="title-sm" style="padding:0 20px">Tu momento, en cámara lenta</h1>{video.replace('{w}','258')}
<div style="display:grid;gap:12px;padding:0 20px"><button type="button" class="dz-btn dz-btn--lg" style="min-height:68px;font-size:22px">{SHARE}Compartir</button>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px"><button type="button" class="dz-btn dz-btn--ghost" style="padding:0 10px;font-size:18px">{CHAT}WhatsApp</button><button type="button" class="dz-btn dz-btn--ghost" style="padding:0 10px;font-size:18px">{DOWN}Descargar</button></div></div>
<footer style="margin-top:auto;padding:0 20px 18px;display:flex;justify-content:space-between;align-items:center"><span style="font-size:15px" class="muted">Hasta el 1 de enero</span>{by()}</footer></main>'''
preparando=f'''<main class="dz-field" data-field="wait" style="min-height:844px;display:flex;flex-direction:column;gap:16px">{gh}
<div style="position:relative;height:400px;margin-top:8px"><svg viewBox="0 0 390 400" aria-hidden="true" style="width:100%;height:100%"><circle cx="195" cy="200" r="168" style="fill:none;stroke:rgba(16,20,26,.18);stroke-width:16"></circle><g style="transform-origin:195px 200px;animation:dz-orbit 6s linear infinite"><path d="M27 200a168 168 0 0 1 168-168" style="fill:none;stroke:var(--on-color);stroke-width:16"></path><circle cx="195" cy="32" r="22" style="fill:var(--on-color)"></circle></g>{person(112,104,.8,'var(--on-color)','r')}{person(280,112,.78,'var(--plate)','l')}{person(196,176,.78,'var(--coral)','b')}</svg></div>
<div style="padding:0 20px;display:grid;gap:12px"><h1 class="shout-sm" style="overflow-wrap:break-word">Ya casi está</h1><p class="body-lg" style="font-weight:500">Estamos armando tu video. Quédate aquí y aparece solo. Si cierras la página, te llega por correo.</p></div>
<footer style="margin-top:auto;padding:0 20px 18px;display:flex;justify-content:flex-end">{by('var(--on-color)')}</footer></main>'''
nodisp=f'''<main class="dz-enter" style="min-height:844px;display:flex;flex-direction:column;gap:24px;padding:20px"><div style="height:380px;border-radius:var(--cut);background:var(--surface-2);display:grid;place-items:center"><svg viewBox="0 0 300 300" width="250" aria-hidden="true"><path d="M30 280V110a80 80 0 0 1 80-80h40" style="fill:none;stroke:var(--line-strong);stroke-width:26"></path><path d="M190 30a80 80 0 0 1 80 80v20" style="fill:none;stroke:var(--line-strong);stroke-width:26"></path><circle cx="270" cy="196" r="24" style="fill:var(--coral)"></circle></svg></div>
<h1 class="title-sm">Este video ya no está aquí</h1><p class="body-lg">Los videos se borran a los pocos días de cada evento. Si lo descargaste, búscalo en tu galería.</p><p class="body muted">¿Es un enlace nuevo? Ábrelo otra vez desde el correo, completo.</p><footer style="margin-top:auto">{by()}</footer></main>'''
local=f'''<main class="dz-enter" style="min-height:844px;display:flex;flex-direction:column;gap:16px">{gh}
<h1 class="title-sm" style="padding:0 20px">Llévatelo ahora</h1><div style="padding:0 20px"><div class="dz-notice" data-state="ok">Estás en el wifi del evento. Descárgalo antes de salir.</div></div>{video.replace('{w}','232')}
<div style="padding:0 20px"><button type="button" class="dz-btn dz-btn--lg" style="width:100%;min-height:68px;font-size:22px">{DOWN}Descargar</button></div>
<footer style="margin-top:auto;padding:0 20px 18px;display:flex;justify-content:space-between;align-items:center"><span class="muted" style="font-size:15px">También va a tu correo</span>{by()}</footer></main>'''
inv_body=f'<div class="dz" data-theme="{H("tema")}" style="width:390px;height:844px;overflow:hidden">'+''.join(IF(k,b,'true' if k=='preparando' else 'false') for k,b in [('listo',listo),('preparando',preparando),('nodisponible',nodisp),('respaldo',local)])+'</div>'
inv_js='''class Component extends DCLogic {
  constructor(props) { super(props); this.state = { p: props.pantalla ?? 'preparando' }; }
  componentDidMount() { if (!this.props.quieta && this.state.p === 'preparando') this.t = setTimeout(() => this.setState({ p: 'listo' }), 6000); }
  componentDidUpdate(prev) { if (prev.pantalla !== this.props.pantalla) { clearTimeout(this.t); this.setState({ p: this.props.pantalla ?? 'preparando' }); } }
  componentWillUnmount() { clearTimeout(this.t); }
  renderVals() {
    const p = this.state.p;
    return { tema: (this.props.tema ?? 'noche') === 'día' ? 'light' : 'dark', listo: p === 'listo', preparando: p === 'preparando', nodisponible: p === 'nodisponible', respaldo: p === 'respaldo' };
  }
}'''
IV=['preparando','listo','nodisponible','respaldo']
inv_props={"pantalla":{"editor":"enum","options":IV,"default":"preparando","section":"Prueba"},"tema":{"editor":"enum","options":["noche","día"],"default":"noche","section":"Prueba"}}
PAGES['Invitado']=(page('Invitado',390,844,inv_body,inv_props,inv_js))

# ---------- Un tablero por estado, todos usan los dos de arriba ----------
STATIC=[('Op_1_Inicio','Operador','inicio','','1 · Inicio'),('Op_2_Registro','Operador','registro','','2 · Registrar invitado'),('Op_3_Lista','Operador','lista','','3 · Listos para grabar'),('Op_4_Cuenta','Operador','cuenta','','4 · Cuenta regresiva'),('Op_5_Accion','Operador','accion','','5 · El brazo se mueve'),('Op_6_Guardando','Operador','guardando','','6 · Guardando el clip'),('Op_7_Resultado','Operador','resultado','','7 · Resultado y QR'),('Op_8_Tomas','Operador','tomas','sin internet','8 · Tomas del evento, sin internet'),('Op_9_Fallo','Operador','fallo','','9 · La cámara no confirmó'),('Op_10_Detenida','Operador','detenida','','10 · Toma detenida'),('Op_11_Dia','Operador','lista','','11 · Tema Día, para exteriores'),
('Inv_1_Preparando','Invitado','preparando','','1 · Preparando'),('Inv_2_Listo','Invitado','listo','','2 · Video listo'),('Inv_3_Respaldo','Invitado','respaldo','','3 · Respaldo por el wifi del evento'),('Inv_4_NoDisponible','Invitado','nodisponible','','4 · No disponible')]
boards=[]
for f,comp,p,esc,title in STATIC:
    w,h=(1280,800) if comp=='Operador' else (390,844)
    at=f' pantalla="{p}"'+(f' escenario="{esc}"' if esc else '')+(' tema="día"' if 'Dia' in f else '')+(' quieta="{{ true }}"' if comp=='Invitado' else '')
    PAGES[f]=(page(title,w,h,f'<div style="width:{w}px;height:{h}px;overflow:hidden"><dc-import name="{comp}"{at} hint-size="{w}px,{h}px"></dc-import></div>',{},'class Component extends DCLogic {\n  renderVals() { return {}; }\n}'))
    boards.append((f,w,h,title))

def publicar(out):
    for k,v in PAGES.items(): (out/f'{k}.dc.html').write_text(v,encoding='utf-8')
    for f in ['tokens.json','tokens.css','components/bundle.css',*(f'fonts/{x.name}' for x in (SISTEMA/'fonts').iterdir())]:
        t=out/DS/f; t.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(SISTEMA/f,t)
    p=out/'canvas.json'; c=json.loads(p.read_text(encoding='utf-8')); pg='page-evento'
    if pg not in [x['id'] for x in c['pages']]: c['pages'].insert(1,{'id':pg,'name':'Pantallas del evento'})
    put=lambda k,x,y,w,h,t,**e: c['boards'].__setitem__(k+'.dc.html',{'x':x,'y':y,'w':w,'h':h,'title':t,'page':pg,**e})
    put('Operador',0,0,1280,800,'Operador, para probar',is_interactive=True); put('Invitado',1360,0,390,844,'Invitado, para probar',is_interactive=True)
    ops=[b for b in boards if b[1]==1280]; inv=[b for b in boards if b[1]==390]; y0=1364
    for i,(f,w,h,t) in enumerate(ops): put(f,i%3*1360,y0+i//3*920,w,h,t)
    y1=y0+(len(ops)+2)//3*920+280
    for i,(f,w,h,t) in enumerate(inv): put(f,i*470,y1,w,h,t)
    note=lambda k,y,t: c['notes'].__setitem__(k,{'kind':'title1','x':0,'y':y,'w':240,'maxW':4000,'text':t,'page':pg})
    note('titulo-evento',-280,'Pantallas del evento · dale Play para probarlas'); note('titulo-operador',y0-280,'Tablet del operador, estado por estado'); note('titulo-invitado',y1-280,'Celular del invitado')
    mine=['Operador.dc.html','Invitado.dc.html']+[b[0]+'.dc.html' for b in boards]; c['order']=[o for o in c['order'] if o not in mine]+mine
    ds={'title':'Datzon Eventos','namespace':'datzon-eventos','artifact':'https://claude.ai/artifact/LrersEkZ6VgjwJb97Y3c6M','version':sys.argv[2] if len(sys.argv)>2 else None,'copiedAt':datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}
    c['designSystems']=[d for d in c['designSystems'] if d['namespace']!='datzon-eventos']+[ds]
    p.write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__': publicar(Path(sys.argv[1]))
