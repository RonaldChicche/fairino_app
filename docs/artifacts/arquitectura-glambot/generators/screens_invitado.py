"""Páginas del invitado: libres, sin cuenta. Celular primero, y también computadora."""
from screens_lib import *
gh=f'<header style="padding:16px 20px 0">{brand()}</header>'
gd=f'<header style="padding:16px 20px 0"><div class="dz-brand" style="min-height:48px">{iso(34)}<span class="dz-brand-name">Datzon Eventos</span></div></header>'
pie=lambda t='',fill='var(--lime-text)': f'<footer style="margin-top:auto;padding:16px 20px 18px;display:flex;flex-wrap:wrap;gap:8px 16px;justify-content:space-between;align-items:center"><span class="muted" style="font-size:15px">{t}</span>{by(fill)}</footer>'
video=f'<div class="dz-video g-video">{gscene}<button type="button" class="dz-play" aria-label="Ver el video">{PLAY}</button></div>'
INSTA=SHARE
listo=f'''{gh}<main class="g-cols dz-enter"><h1 class="title-sm">Tu video está listo</h1>{video}
<div class="g-side"><button type="button" class="dz-btn dz-btn--lg g-main" onClick="{H('comparte')}">{SHARE}Compartir en Instagram</button>
<div class="g-three"><button type="button" class="dz-btn dz-btn--ghost">WhatsApp</button><button type="button" class="dz-btn dz-btn--ghost" onClick="{H('comparteTk')}">TikTok</button><button type="button" class="dz-btn dz-btn--ghost">Descargar</button></div>
<p class="g-tip" aria-live="polite">{H('pista')}</p><p class="g-pc">¿Estás en una computadora? Descárgalo aquí, o abre este enlace en tu celular para subirlo a Instagram o TikTok.</p></div></main>{pie('Hasta el 1 de enero')}'''
preparando=f'''{gh}<main class="g-cols"><svg viewBox="0 0 390 400" class="g-art" aria-hidden="true"><circle cx="195" cy="200" r="168" style="fill:none;stroke:rgba(16,20,26,.18);stroke-width:16"></circle><g style="transform-origin:195px 200px;animation:dz-orbit 6s linear infinite"><path d="M27 200a168 168 0 0 1 168-168" style="fill:none;stroke:var(--on-color);stroke-width:16"></path><circle cx="195" cy="32" r="22" style="fill:var(--on-color)"></circle></g>{person(112,104,.8,'var(--on-color)','r')}{person(280,112,.78,'var(--plate)','l')}{person(196,176,.78,'var(--coral)','b')}</svg>
<div class="g-side"><h1 class="shout-sm">Ya casi está</h1><p class="body-lg" style="font-weight:500">Estamos armando tu video. Quédate aquí y aparece solo. Si cierras la página, te llega por correo.</p></div></main>{pie('','var(--on-color)')}'''
buscar=f'''{gd}<main class="g-cols dz-enter"><svg viewBox="0 0 390 300" class="g-art" style="max-height:230px" aria-hidden="true">{person(72,30,.8,'var(--lime)','r')}{person(195,30,.8,'var(--coral)','b')}{person(318,30,.8,'var(--sky)','l')}</svg>
<div class="g-side"><h1 class="title-sm">Encuentra tu video</h1><p class="body-lg">Escribe el correo que diste en tu evento y te enviamos el enlace otra vez.</p>
<div class="dz-input" data-state="{H('estado')}"><label for="b">Tu correo</label><input id="b" type="email" inputmode="email" autocomplete="email" placeholder="nombre@correo.com" value="{H('correo')}" onChange="{H('escribe')}"><p class="dz-input-help">{H('ayuda')}</p></div>
<button type="button" class="dz-btn dz-btn--lg g-main" onClick="{H('envia')}">Enviarme el enlace</button></div></main>{pie()}'''
revisa=f'''{gd}<main class="g-cols"><div class="g-art" style="display:grid;place-items:center">{iso(200,'var(--on-color)')}</div>
<div class="g-side"><h1 class="shout-sm">Mira tu correo</h1><p class="body-lg" style="font-weight:500">Si hay un video con ese correo, el enlace llega en un minuto. Revisa también la carpeta de no deseados.</p>
<button type="button" class="dz-btn dz-btn--ghost" onClick="{H('otro')}">Usar otro correo</button></div></main>{pie('','var(--on-color)')}'''
nodisp=f'''{gd}<main class="g-cols dz-enter"><div class="g-art" style="border-radius:var(--cut);background:var(--surface-2);display:grid;place-items:center"><svg viewBox="0 0 300 300" width="220" aria-hidden="true"><path d="M30 280V110a80 80 0 0 1 80-80h40" style="fill:none;stroke:var(--line-strong);stroke-width:26"></path><path d="M190 30a80 80 0 0 1 80 80v20" style="fill:none;stroke:var(--line-strong);stroke-width:26"></path><circle cx="270" cy="196" r="24" style="fill:var(--coral)"></circle></svg></div>
<div class="g-side"><h1 class="title-sm">Este video ya no está aquí</h1><p class="body-lg">Los videos se borran a los pocos días. Si lo descargaste, búscalo en tu galería.</p><p class="body muted">¿Tu evento fue hace poco? El enlace pudo llegar cortado.</p><button type="button" class="dz-btn dz-btn--ghost" onClick="{H('otro')}">Buscar con mi correo</button></div></main>{pie()}'''
local=f'''{gh}<main class="g-cols dz-enter"><h1 class="title-sm">Llévatelo ahora</h1>{video}
<div class="g-side"><button type="button" class="dz-btn dz-btn--lg g-main">{DOWN}Descargar</button><div class="dz-notice" data-state="ok">Estás en el wifi del evento. Descárgalo antes de salir y súbelo desde tu galería.</div></div></main>{pie('También va a tu correo')}'''
# El correo: sin fuentes propias ni recortes raros, porque cada programa de correo los trata distinto
correo=f'''<div class="g-mail"><div class="g-mail-head"><b>Tu video de Gala Aurora está listo</b><span>Datzon Eventos</span></div>
<div class="g-mail-body"><div style="padding:24px 24px 0"><span class="dz-brand-plate" style="display:inline-grid;font-weight:700;letter-spacing:.14em;font-size:15px">AURORA</span></div>
<h1>Tu video está listo</h1><p>Míralo, descárgalo y compártelo en Instagram, WhatsApp o TikTok.</p>
<button type="button" class="g-mail-btn" onClick="{H('abre')}">Ver mi video</button>
<p class="s">¿No abre el botón? Copia este enlace:<br><u>glam.datzoncompany.com/v/K7mQ2xR9fT</u></p>
<p class="s">Disponible hasta el 1 de enero. Después se borra.</p><p class="s end">Recibes este mensaje porque diste tu correo en Gala Aurora. Lo usamos solo para enviarte el video.</p></div></div>'''
P=[('mensaje',correo,''),('preparando',preparando,'wait'),('listo',listo,''),('buscar',buscar,''),('revisa',revisa,'go'),('respaldo',local,''),('nodisponible',nodisp,'')]
body=f'<div class="dz" data-theme="{H("tema")}" style="--alto:{H("alto")}">'+''.join(IF(k,f'<div class="dz-page g-page{" dz-field" if f else ""}"'+(f' data-field="{f}"' if f else '')+f'><div class="g-shell">{b}</div></div>','true' if k=='preparando' else 'false') for k,b,f in P)+'</div>'
js='''class Component extends DCLogic {
  constructor(props) { super(props); this.state = { p: props.pantalla ?? 'preparando', correo: '', error: '', pista: '' }; }
  componentDidMount() { if (!this.props.quieta && this.state.p === 'preparando') this.t = setTimeout(() => this.setState({ p: 'listo' }), 6000); }
  componentDidUpdate(prev) { if (prev.pantalla !== this.props.pantalla) { clearTimeout(this.t); this.setState({ p: this.props.pantalla ?? 'preparando' }); } }
  componentWillUnmount() { clearTimeout(this.t); }
  renderVals() {
    const s = this.state, bien = /^[^@\\\\s]+@[^@\\\\s]+\\\\.[^@\\\\s]{2,}$/.test(s.correo);
    const v = {
      alto: this.props.alto ?? '100dvh', tema: (this.props.tema ?? 'noche') === 'día' ? 'light' : 'dark',
      pista: s.pista || 'Se abre el menú de tu celular con el video listo.', comparte: () => this.setState({ pista: 'En el menú, elige Instagram y después Historia o Reel.' }), comparteTk: () => this.setState({ pista: 'En el menú, elige TikTok.' }),
      correo: s.correo, escribe: (e) => this.setState({ correo: e.target.value.trim(), error: '' }), estado: s.error ? 'error' : 'ok', ayuda: s.error || 'Solo lo usamos para enviarte el enlace.',
      envia: () => this.setState(bien ? { p: 'revisa' } : { error: 'Falta algo en el correo. Revisa la arroba y el final.' }), otro: () => this.setState({ p: 'buscar', error: '' }), abre: () => this.setState({ p: 'listo' })
    };
    ['mensaje', 'preparando', 'listo', 'buscar', 'revisa', 'respaldo', 'nodisponible'].forEach((k) => { v[k] = s.p === k; });
    return v;
  }
}'''.replace('\\\\\\\\','\\\\').replace('\\\\','\\')
ENUM=lambda o,d: {"editor":"enum","options":o,"default":d,"section":"Prueba"}
HTML=page('Invitado',390,844,body,{"pantalla":ENUM([p[0] for p in P],'preparando'),"tema":ENUM(["noche","día"],"noche")},js)
