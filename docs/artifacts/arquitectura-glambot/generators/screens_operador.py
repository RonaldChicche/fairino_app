"""Pantallas del operador: tablet o cualquier computadora con navegador."""
from screens_lib import *
bar=f'''<header class="dz-bar">{IF('hayEvento',f'<button type="button" class="dz-btn dz-btn--ghost dz-btn--sm" onClick="{H("irInicio")}">{BACK}Eventos</button><div class="dz-brand"><span class="dz-brand-plate" style="font-weight:700;letter-spacing:.14em;font-size:15px">{H("evSigla")}</span><span class="dz-brand-name">{H("evNombre")}</span></div>')}{IF('sinEvento',f'<div class="dz-brand">{iso(34)}<span class="dz-brand-name">Datzon Eventos</span></div>','true')}
<div class="end"><span class="dz-status">Brazo</span><span class="dz-status">Cámara</span><span class="dz-status" data-state="{H('red')}">{H('redTexto')}</span>{IF('hayEvento',f'<button type="button" class="dz-btn dz-btn--ghost dz-btn--sm" onClick="{H("irTomas")}">Tomas <span class="data">{H("nTomas")}</span></button>')}{IF('sinEvento',f'<button type="button" class="dz-btn dz-btn--ghost dz-btn--sm" onClick="{H("salir")}">Salir</button>','true')}</div></header>'''
main=lambda body,cls='': f'<main class="dz-main"><div class="dz-wrap dz-enter {cls}">{body}</div></main>'
opt=lambda t,s,on,click: f'<button type="button" class="dz-option" aria-pressed="{on}" onClick="{click}"><b>{t}</b><small>{s}</small></button>'

login=f'''<main class="dz-main"><div class="dz-wrap dz-split dz-enter" style="align-items:center;justify-items:center">
<section class="dz-stack" style="justify-self:start;gap:24px">{iso(120)}<h1 class="title">Hola, ¿quién opera hoy?</h1><p class="body-lg" style="max-width:32ch">Escribe el PIN del operador. Funciona también sin internet.</p>
<p class="dz-input-help">{H('pinAyuda')}</p></section>
<div class="dz-stack" style="align-items:center;width:100%;max-width:360px;gap:24px"><div class="dz-pin" role="img" aria-label="{H('pinLargo')} de 6 números escritos"><sc-for list="{H('puntos')}" as="p" hint-placeholder-count="6"><i data-on="{H('p.on')}"></i></sc-for></div><div class="dz-keys"><sc-for list="{H('teclas')}" as="k" hint-placeholder-count="12"><button type="button" style="grid-column:{H('k.col')}" aria-label="{H('k.voz')}" onClick="{H('k.pick')}">{H('k.t')}</button></sc-for></div></div></div></main>'''

inicio=main(f'''<section class="dz-stack"><h1 class="title">¿Qué evento es hoy?</h1>
<div class="dz-stack" style="gap:12px"><sc-for list="{H('eventos')}" as="e" hint-placeholder-count="3">{opt(H('e.nombre'),H('e.detalle'),H('e.on'),H('e.pick'))}</sc-for></div>
<p class="body muted">La fecha es solo una guía. Puedes grabar en cualquier evento cuando quieras.</p>
<div class="dz-actions"><button type="button" class="dz-btn dz-btn--lg" onClick="{H('entrar')}">Entrar a este evento</button></div></section>
<section class="dz-panel dz-stack" style="padding:28px"><h2 class="heading">Antes de abrir la fila</h2>
<span class="dz-status"><span>Brazo conectado<small>En su posición inicial</small></span></span>
<span class="dz-status"><span>Cámara conectada<small>Batería <span class="data">82 %</span></small></span></span>
<span class="dz-status" data-state="{H('red')}"><span>{H('redTitulo')}<small>{H('redDetalle')}</small></span></span>
<span class="dz-status"><span>Estilo del evento descargado<small>Logo, marco y cierre listos en este equipo</small></span></span>
<span class="dz-status"><span>Disco con espacio<small><span class="data">214 GB</span> libres</small></span></span>
<div class="dz-notice" style="margin-top:auto;background:transparent;border:2px solid var(--line-strong);color:var(--ink)"><b>Revisa la zona</b>Nadie al alcance del brazo mientras se mueve, y el paro de emergencia a la mano.</div></section>''','dz-split" style="--side:440px')

rutas=''.join(f'<button type="button" class="dz-option dz-option--row" aria-pressed="{H(f"ruta{i}")}" onClick="{H(f"pickRuta{i}")}">{ruta_svg(d,x,y)}<span><b>{t}</b><small>{s}</small></span></button>' for i,(t,s,d,x,y) in enumerate(RUTAS))
registro=main(f'''<section class="dz-stack"><h1 class="title">¿A quién grabamos?</h1>{IF('conCorreo',f"""<div class="dz-stack">{correo_input('correo')}{quick()}<p class="body muted" style="max-width:44ch">Solo lo usamos para enviarle su video. Se borra con todo lo demás a los pocos días.</p></div>""",'true')}{IF('esPrueba','<div class="dz-notice"><b>Es una prueba</b>No pide correo y no se envía a nadie.</div>')}</section>
<section class="dz-stack"><h2 class="heading">¿Qué movimiento?</h2><div class="dz-grid dz-grid--2">{rutas}</div>
<h2 class="heading">¿Qué formato?</h2><div class="dz-grid">{opt('Vertical','Para Instagram, WhatsApp y TikTok',H('fmt0'),H('pickFmt0'))}{opt('Amplio','Para pantalla o televisor',H('fmt1'),H('pickFmt1'))}</div>
<div class="dz-actions"><button type="button" class="dz-btn dz-btn--lg" onClick="{H('irLista')}">Preparar la toma</button></div></section>''','dz-split')

lista=main(f'''<section class="dz-stack"><h1 class="shout" style="max-width:11ch">¡A sus marcas!</h1><p class="body-lg" style="max-width:34ch">Cuando estén en su lugar, toca GO. Tienen 5 segundos para la pose.</p>
<dl style="margin:0;display:grid;grid-template-columns:auto minmax(0,1fr);gap:10px 24px;font-size:18px"><dt class="muted">Correo</dt><dd class="dz-cut" style="margin:0;font-weight:600;overflow-wrap:anywhere">{H('correoTexto')}</dd><dt class="muted">Movimiento</dt><dd style="margin:0;font-weight:600">{H('rutaNombre')}</dd><dt class="muted">Formato</dt><dd style="margin:0;font-weight:600">{H('fmtNombre')}</dd></dl>
<div class="dz-actions"><button type="button" class="dz-btn dz-btn--ghost" onClick="{H('irRegistro')}">Cambiar algo</button><span class="body muted">Nadie al alcance del brazo.</span></div></section>
<div class="go-slot" style="display:grid;place-items:center"><button type="button" class="dz-go" onClick="{H('go')}">GO</button></div>''','dz-split dz-ready')

stop=f'<button type="button" class="dz-btn dz-btn--lg stop" onClick="{H("detener")}">{STOP}Detener</button>'
field=lambda kind,art,say: f'<main class="dz-field dz-moment" data-field="{kind}"><div class="art">{art}</div><section class="say">{say}</section></main>'
cuenta=field('go',f'''<div class="dz-count" style="--done:{H('hecho')}" role="timer" aria-label="{H('n')} segundos"><svg viewBox="0 0 400 400" aria-hidden="true"><path class="rail" d="{F}"></path><path class="run" pathLength="5" d="{F}"></path><path class="dot" pathLength="5" d="{F}"></path></svg><span class="count" data-beat="{H('beat')}">{H('n')}</span></div>''',
f'''<h1 class="shout">{H('grito')}</h1><p class="body-lg" style="max-width:30ch;font-weight:500">El brazo arranca cuando la cuenta llega a cero y la cámara confirma que graba.</p>{IF('graba','<span class="dz-status" data-state="rec" style="font-size:20px">La cámara ya está grabando</span>')}{IF('noGraba','<span class="dz-status" data-state="wait" style="font-size:20px">La cámara está por arrancar</span>','true')}{stop}''')
accion=field('live',f'''<svg viewBox="0 0 480 480" aria-hidden="true" style="width:100%"><circle cx="240" cy="240" r="214" style="fill:none;stroke:rgba(16,20,26,.2);stroke-width:18"></circle><g class="dz-orbit"><path d="M26 240a214 214 0 0 1 214-214" style="fill:none;stroke:var(--on-color);stroke-width:18"></path><circle cx="240" cy="26" r="25" style="fill:var(--on-color)"></circle></g>{person(164,112,1.0,'var(--on-color)','r')}{person(326,130,.92,'var(--on-color)','l')}</svg>''',
f'''<h1 class="shout">¡Acción!</h1><p class="body-lg" style="font-weight:500">{H('rutaNombre')}, <span class="data" style="font-size:20px">{H('seg')}</span> de <span class="data" style="font-size:20px">4.0 s</span></p>
<div style="width:min(100%,520px);height:18px;border-radius:0 9px 0 9px;background:rgba(16,20,26,.2);overflow:hidden"><div style="height:100%;width:{H('avance')};background:var(--on-color)"></div></div>{stop}''')
wait=lambda t,d,pie: field('wait',iso(300,'var(--on-color)',';width:62%;height:auto'),f'<h1 class="shout">{t}</h1><p class="body-lg" style="max-width:30ch;font-weight:500">{d}</p>{pie}')
espera=wait('Un segundo','La cámara todavía no confirma que graba. El brazo no se mueve hasta tener esa señal.',stop)
guardando=wait('Guardando','Bajamos el video de la cámara a este equipo y revisamos la copia. Ya pueden salir de la zona.','')

resultado=f'''<main class="dz-main" style="position:relative">{confetti(C)}<div class="dz-wrap dz-split" style="--side:400px;position:relative">
<section class="dz-stack dz-enter" style="position:relative"><h1 class="shout" style="max-width:9ch">¡Qué tal toma!</h1><p class="body-lg" style="max-width:34ch">{H('qrTexto')}</p>
<span class="dz-status"><span>Video guardado<small>Copia revisada en este equipo</small></span></span><span class="dz-status" data-state="wait"><span>{H('subida')}<small>{H('destino')}</small></span></span>
<div class="dz-actions" style="background:none"><button type="button" class="dz-btn dz-btn--lg" onClick="{H('otroInvitado')}">Siguiente invitado</button>{IF('conCorreo',f'<button type="button" class="dz-btn dz-btn--ghost" onClick="{H("corrigeUltima")}">Corregir correo</button>','true')}</div></section>
<div class="dz-enter" style="align-self:center;justify-self:center;position:relative;width:min(100%,400px)"><div class="dz-qr" style="padding:36px 32px 28px">{qr()}<span style="font-size:20px">Escanea y mira tu video</span></div></div></div></main>'''

alto=lambda t,d,b: main(f'''<div style="min-height:180px;height:100%;display:grid;place-items:center;border-radius:var(--cut);background:var(--coral);color:var(--on-color);padding:24px"><svg viewBox="50 10 100 230" style="width:min(150px,22cqw)" aria-hidden="true"><path d="M64 20h46a26 26 0 0 1 26 26v104H90a26 26 0 0 1-26-26z" style="fill:var(--on-color)"></path><circle cx="100" cy="200" r="30" style="fill:var(--on-color)"></circle></svg></div>
<section class="dz-stack" style="justify-content:center"><h1 class="title" style="max-width:18ch">{t}</h1><p class="body-lg" style="max-width:42ch">{d}</p><div class="dz-foot" style="margin-top:16px;max-width:600px"><button type="button" class="dz-btn dz-btn--lg" onClick="{H('irLista')}">Preparar otra toma</button>{b}</div></section>''','dz-split dz-alto')
fallo=alto('El brazo no se movió','La cámara no confirmó que estuviera grabando. Revisa que esté encendida y con el cable puesto, y prepara otra toma. Nada se repite solo.',f'<button type="button" class="dz-btn dz-btn--ghost" onClick="{H("irInicio")}">Ver los equipos</button>')
detenida=alto('Detuviste la toma','No se envía a nadie. Antes de seguir, mira que el brazo esté quieto y la zona libre.',f'<button type="button" class="dz-btn dz-btn--ghost" onClick="{H("irRegistro")}">Cambiar de invitado</button>')
tomas=main(f'''<div style="display:flex;flex-wrap:wrap;align-items:center;gap:16px"><h1 class="title" style="margin-right:auto">Tomas del evento</h1><button type="button" class="dz-btn" onClick="{H('otroInvitado')}">Grabar otra</button></div>
{IF('sinRed','<div class="dz-notice"><b>Sin internet, y no pasa nada</b>Las tomas están guardadas en este equipo y se envían solas cuando vuelva la red.</div>')}{filas}''','dz-stack')

ORDEN=[('login',login),('inicio',inicio),('registro',registro),('lista',lista),('cuenta',cuenta),('espera',espera),('accion',accion),('guardando',guardando),('resultado',resultado),('fallo',fallo),('detenida',detenida),('tomas',tomas)]
body=f'<div class="dz dz-app" data-theme="{H("tema")}" style="--alto:{H("alto")}">'+IF('barra',bar,'false')+''.join(IF(k,b,'true' if k=='login' else 'false') for k,b in ORDEN)+IF('dialogo',dialogo)+'</div>'
js='''class Component extends DCLogic {
  constructor(props) {
    super(props);
    const p = props.pantalla ?? 'login', corrige = p === 'corregir';
    this.timers = [];
    this.state = { p: corrige ? 'tomas' : p, pin: '', n: p === 'cuenta' ? 3 : 5, hecho: p === 'cuenta' ? 2.6 : 0, seg: 2.6, ev: 0, ruta: 0, fmt: 0, correo: corrige ? 'lucia.vega@ejemplo.com' : ['login', 'inicio'].includes(p) ? '' : 'camila@ejemplo.com', error: '', tomas: this.tomasIniciales(), edita: corrige ? 2 : null };
  }
  componentDidUpdate(prev) { if (prev.pantalla !== this.props.pantalla) { this.limpia(); this.setState({ p: this.props.pantalla ?? 'login', edita: null }); } }
  componentWillUnmount() { this.limpia(); }
  limpia() { this.timers.forEach(clearTimeout); this.timers = []; }
  luego(ms, f) { this.timers.push(setTimeout(f, ms)); }
  ir(p) { this.limpia(); this.setState({ p, error: '', edita: null }); }
  tecla(k) {
    const pin = k === 'borrar' ? this.state.pin.slice(0, -1) : (this.state.pin + k).slice(0, 6);
    this.setState({ pin });
    if (pin.length === 6) this.luego(260, () => this.setState({ p: 'inicio', pin: '' }));
  }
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
    this.luego(6300, () => this.setState((s) => ({ p: 'resultado', tomas: [{ id: s.tomas.length, hora: '21:52', ruta: ['Vuelta', 'Subida', 'Acercamiento', 'Barrido'][s.ruta], correo: s.ev === 2 ? 'Prueba, sin correo' : s.correo, e: 'subiendo' }, ...s.tomas] })));
  }'''+TOMAS_JS+'''
  renderVals() {
    const s = this.state, sinRed = (this.props.escenario ?? 'todo bien') === 'sin internet';
    const falla = this.props.escenario === 'la cámara no confirma', prueba = s.ev === 2;
    const rutas = ['Vuelta', 'Subida', 'Acercamiento', 'Barrido'], graba = s.n <= 1 && !falla;
    const on = (b) => (b ? 'true' : 'false'), evs = [['Gala Aurora', 'AURORA', 'Previsto: hoy, 19:00'], ['Aniversario Nórdica', 'NÓRDICA', 'Previsto: mañana, 18:00'], ['Prueba de equipos', 'PRUEBA', 'Sin invitados ni correos']];
    const v = {
      ...this.valsTomas(sinRed), alto: this.props.alto ?? '100dvh',
      tema: (this.props.tema ?? 'noche') === 'día' ? 'light' : 'dark',
      barra: !['login', 'cuenta', 'espera', 'accion', 'guardando'].includes(s.p), sinRed, hayEvento: s.p !== 'inicio', sinEvento: s.p === 'inicio',
      evNombre: evs[s.ev][0], evSigla: evs[s.ev][1], conCorreo: !prueba, esPrueba: prueba,
      pinLargo: String(s.pin.length), puntos: [0, 1, 2, 3, 4, 5].map((i) => ({ on: on(i < s.pin.length) })), pinAyuda: 'En esta maqueta sirve cualquier número de 6 cifras.',
      teclas: ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '←'].map((k) => ({ t: k, col: k === '0' ? '2' : 'auto', voz: k === '←' ? 'Borrar' : k, pick: () => this.tecla(k === '←' ? 'borrar' : k) })),
      red: sinRed ? 'wait' : 'ok', redTexto: sinRed ? 'Sin internet' : 'Internet',
      redTitulo: sinRed ? 'Sin internet, y se puede grabar' : 'Internet suficiente',
      redDetalle: sinRed ? 'Los videos se guardan aquí y salen después' : 'Los videos salen al terminar cada toma',
      subida: sinRed ? 'El correo saldrá cuando vuelva internet' : 'Subiendo a la nube', destino: prueba ? 'Es una prueba: no se envía a nadie' : 'Irá a ' + s.correo, nTomas: String(s.tomas.length), qrTexto: sinRed ? 'Sin internet, el video se entrega aquí: que se conecten al wifi del evento y escaneen el código.' : 'El código lleva directo a su video. Si lo escanean ahora, aparece ahí mismo cuando esté listo.',
      salir: () => this.ir('login'), irInicio: () => this.ir('inicio'), irTomas: () => this.ir('tomas'), irRegistro: () => this.ir('registro'),
      entrar: () => { this.setState({ correo: '' }); this.ir('registro'); }, otroInvitado: () => { this.setState({ correo: '' }); this.ir('registro'); },
      corrigeUltima: () => this.setState({ edita: s.tomas[0].id, correo: s.tomas[0].correo, error: '' }),
      irLista: () => { if (!prueba && !this.correoValido(s.correo)) this.setState({ p: 'registro', error: s.correo ? 'Falta algo en el correo. Revisa la arroba y el final.' : 'Escribe el correo para enviarle su video.' }); else this.ir('lista'); },
      go: () => this.go(), detener: () => this.ir('detenida'),
      eventos: evs.map((e, i) => ({ nombre: e[0], detalle: e[2], on: on(s.ev === i), pick: () => this.setState({ ev: i }) })),
      correoTexto: prueba ? 'Es una prueba, sin correo' : s.correo, rutaNombre: rutas[s.ruta], fmtNombre: ['Vertical, cámara lenta', 'Amplio'][s.fmt],
      fmt0: on(s.fmt === 0), fmt1: on(s.fmt === 1), pickFmt0: () => this.setState({ fmt: 0 }), pickFmt1: () => this.setState({ fmt: 1 }),
      n: String(s.n), beat: String(s.n % 2), hecho: String(s.hecho), graba, noGraba: !graba,
      grito: ['¡Ya!', '¡Sonrían!', '¡Con todo!', '¡Esa pose!', '¡A posar!'][s.n - 1] ?? '¡A posar!', seg: s.seg.toFixed(1), avance: (s.seg / 4) * 100 + '%'
    };
    rutas.forEach((_, i) => { v['ruta' + i] = on(s.ruta === i); v['pickRuta' + i] = () => this.setState({ ruta: i }); });
    ['login', 'inicio', 'registro', 'lista', 'cuenta', 'espera', 'accion', 'guardando', 'resultado', 'fallo', 'detenida', 'tomas'].forEach((k) => { v[k] = s.p === k; });
    return v;
  }
}'''
ENUM=lambda o,d: {"editor":"enum","options":o,"default":d,"section":"Prueba"}
PROPS={"pantalla":ENUM([k for k,_ in ORDEN],'login'),"escenario":ENUM(["todo bien","la cámara no confirma","sin internet"],"todo bien"),"tema":ENUM(["noche","día"],"noche")}
HTML=page('Operador',1280,800,body,PROPS,js)
