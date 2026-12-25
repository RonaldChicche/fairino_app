"""Piezas comunes de las pantallas del evento: dibujos, iconos y la envoltura .dc.html."""
import re, json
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
        o+=f'<span style="position:absolute;left:{x/12.8:.1f}%;top:{y/7.2:.1f}%;width:{sz}px;height:{sz}px;background:var(--{c});rotate:{rot}deg;--fx:{fx}px;--fy:{fy}px;{shape}"></span>'
    return f'<div class="dz-party" aria-hidden="true" style="position:absolute;inset:0;pointer-events:none">{o}</div>'
def ico(d,s=26): return f'<svg width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="square" aria-hidden="true">{d}</svg>'
STOP='<svg width="28" height="28" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h16v16H4z" fill="currentColor"></path></svg>'
SHARE=ico('<path d="M12 15V4M8 7.5L12 3.5l4 4M5 12v8h14v-8"></path>'); DOWN=ico('<path d="M12 4v11M8 11.5l4 4 4-4M5 20h14"></path>')
CHAT=ico('<path d="M5 5h14v11h-8l-4 4v-4H5z"></path>')
PLAY='<svg width="34" height="34" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3.5v17l14-8.5z" fill="currentColor"></path></svg>'

def page(title,w,h,body,props,script,lang='es',alto='100dvh'):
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

brand=lambda name='Gala Aurora': f'<div class="dz-brand"><span class="dz-brand-plate" style="font-weight:700;letter-spacing:.14em;font-size:15px">AURORA</span><span class="dz-brand-name">{name}</span></div>'
by=lambda fill='var(--lime-text)': f'<span class="dz-by">{iso(20,fill)}Hecho por Datzon</span>'
BACK=ico('<path d="M14.5 5L7.5 12l7 7"></path>',22)
RUTAS=[('Vuelta','Gira alrededor del grupo','M8 40V28a20 20 0 0 1 20-20h16a20 20 0 0 1 20 20v2',64,34),('Subida','De los pies a la cara','M10 42h20a14 14 0 0 0 14-14V10',44,10),('Acercamiento','Empieza lejos y entra','M8 24h50',58,24),('Barrido','De un lado al otro','M8 16v4a14 14 0 0 0 14 14h28a14 14 0 0 0 14-14v-4',64,14)]
ruta_svg=lambda d,x,y,w=54: f'<svg width="{w}" height="{w*2//3}" viewBox="0 0 72 48" aria-hidden="true" style="flex:none"><path d="{d}" style="fill:none;stroke:var(--line-strong);stroke-width:7"></path><circle cx="{x}" cy="{y}" r="8" style="fill:var(--lime-text)"></circle></svg>'
gscene=scene('0 0 270 480',[person(76,248,.72,'var(--plate)','r'),person(198,256,.7,'var(--coral)','l'),person(136,300,.76,'var(--sky)','b')],(135,150,108))
quick=lambda k='dominios': f'<div class="dz-quick"><sc-for list="{H(k)}" as="d" hint-placeholder-count="4"><button type="button" onClick="{H("d.pick")}">{H("d.t")}</button></sc-for></div>'
def correo_input(i,ayuda=True): return f'''<div class="dz-input" data-state="{H('correoEstado')}"><label for="{i}">Correo del invitado</label><input id="{i}" type="email" inputmode="email" autocomplete="off" placeholder="nombre@correo.com" value="{H('correo')}" onChange="{H('escribe')}" aria-describedby="{i}-a"><p class="dz-input-help" id="{i}-a">{H('correoAyuda')}</p></div>'''
# Diálogo de corregir, igual en la tablet y en el panel
dialogo=f'''<div class="dz-veil"><dialog open class="dz-dialog dz-enter" aria-labelledby="dlg"><h2 class="title-sm" id="dlg">Corregir el correo</h2>
<p class="body">Toma de las <span class="data">{H('ed.hora')}</span>, {H('ed.ruta')}. {H('ed.motivo')}</p>{correo_input('corregir')}{quick()}
<span class="dz-status" data-state="{H('ed.red')}"><span>{H('ed.donde')}<small>{H('ed.dondeDetalle')}</small></span></span>
<div class="dz-foot"><button type="button" class="dz-btn" disabled="{H('ed.nada')}" onClick="{H('guardaCorreo')}">{H('ed.boton')}</button><button type="button" class="dz-btn dz-btn--ghost" onClick="{H('cierra')}">Cancelar</button></div></dialog></div>'''
FILA=f'''<li style="--cols:{H('cols')}"><span class="data">{H('t.hora')}</span><span style="font-weight:600">{H('t.ruta')}</span><span class="cut">{H('t.correo')}</span><span class="dz-status" data-state="{H('t.estado')}">{H('t.texto')}</span><div class="do"><button type="button" class="dz-btn dz-btn--ghost dz-btn--sm" onClick="{H('t.corregir')}">Corregir</button></div></li>'''
filas=f'<ul class="dz-panel dz-rows" style="padding:4px 24px"><sc-for list="{H("filas")}" as="t" hint-placeholder-count="6">{FILA}</sc-for></ul>'
# Lógica compartida por la tablet y el panel: lista de tomas, corregir y reenviar
TOMAS_JS='''
  tomasIniciales() { return [['21:47', 'Vuelta', 'camila@ejemplo.com', 'subiendo'], ['21:42', 'Subida', 'diego.ramos@ejemplo.com', 'subiendo'], ['21:38', 'Vuelta', 'lucia.vega@ejemplo.com', 'falla'], ['21:31', 'Acercamiento', 'mesa.doce@ejemplo.com', 'ok'], ['21:26', 'Barrido', 'andrea.p@ejemplo.com', 'ok'], ['21:20', 'Subida', 'renzo@ejemplo.com', 'ok']].map((t, i) => ({ id: i, hora: t[0], ruta: t[1], correo: t[2], e: t[3] })); }
  correoValido(c) { return /^[^@\\s]+@[^@\\s]+\\.[^@\\s]{2,}$/.test(c); }
  cambiaToma(id, x) { this.setState((s) => ({ tomas: s.tomas.map((t) => (t.id === id ? { ...t, ...x } : t)) })); }
  reenvia(id, sinRed) { this.cambiaToma(id, { e: sinRed ? 'espera' : 'enviando' }); if (!sinRed) setTimeout(() => this.cambiaToma(id, { e: 'ok' }), 1600); }
  valsTomas(sinRed) {
    const s = this.state, bien = this.correoValido(s.correo);
    const texto = { ok: 'Enviado', falla: 'No se pudo entregar', subiendo: sinRed ? 'Espera internet' : 'Subiendo', espera: 'Se enviará con internet', enviando: 'Reenviando' };
    const abre = (t) => () => this.setState({ edita: t.id, correo: t.correo, error: '' });
    const ed = s.tomas.find((t) => t.id === s.edita) ?? { hora: '', ruta: '', correo: '', e: 'ok' }, nube = ['ok', 'falla', 'enviando'].includes(ed.e), igual = s.correo === ed.correo;
    const errata = { 'gmial.com': 'gmail.com', 'gmai.com': 'gmail.com', 'gmail.co': 'gmail.com', 'gmail.con': 'gmail.com', 'hotmial.com': 'hotmail.com', 'hotmail.con': 'hotmail.com', 'outlok.com': 'outlook.com', 'iclod.com': 'icloud.com' }[s.correo.split('@')[1]];
    return {
      cols: '70px 130px minmax(0,1fr) 250px 120px', dialogo: s.edita !== null, cierra: () => this.setState({ edita: null, error: '' }),
      ed: { hora: ed.hora, ruta: ed.ruta, motivo: ed.e === 'falla' ? 'El correo no existe o lo rechazaron. Revísalo letra por letra con el invitado.' : 'Cámbialo si está mal, o envíalo otra vez.', boton: !nube ? 'Guardar' : igual && ed.e !== 'falla' ? 'Reenviar' : 'Guardar y reenviar', nada: igual && (!nube || ed.e === 'falla'), red: nube ? 'ok' : 'wait', donde: nube ? 'El video ya está en la nube' : 'El video está guardado en este equipo', dondeDetalle: nube ? 'Al guardar sale de inmediato' : sinRed ? 'Sale solo cuando vuelva internet' : 'Sale apenas termine de subir' },
      guardaCorreo: () => { if (!bien) return this.setState({ error: 'Falta algo en el correo. Revisa la arroba y el final.' }); const id = s.edita; this.cambiaToma(id, { correo: s.correo }); this.setState({ edita: null, error: '' }); if (nube) this.reenvia(id, sinRed); },
      filas: s.tomas.map((t) => ({ ...t, estado: t.e === 'ok' ? 'ok' : t.e === 'falla' ? 'fail' : 'wait', texto: texto[t.e], corregir: abre(t) })),
      correo: s.correo, escribe: (e) => this.setState({ correo: e.target.value.trim(), error: '' }),
      correoEstado: s.error || errata ? 'error' : 'ok', correoAyuda: s.error || (errata && '¿Será ' + errata + '? Toca el final correcto aquí abajo.') || (s.edita !== null && igual ? (ed.e === 'falla' ? 'Cámbialo para poder enviarlo.' : 'Está igual que antes.') : bien ? 'Se ve bien. Léeselo en voz alta para confirmar.' : 'Toca un final para no escribirlo.'),
      dominios: ['@gmail.com', '@hotmail.com', '@outlook.com', '@icloud.com'].map((t) => ({ t, pick: () => this.setState({ correo: s.correo.split('@')[0] + t, error: '' }) }))
    };
  }'''
C=[(560,96,'cut','lime',44,20,-160,260),(640,60,'dot','coral',26,0,-120,300),(700,140,'bar','sky',42,35,-60,240),(1160,70,'cut','sky',38,-30,200,280),(1110,40,'dot','lime',22,0,160,320),(900,96,'bar','coral',44,-40,60,200),(660,560,'dot','sky',24,0,-100,-160),(1190,640,'cut','coral',40,50,200,-200),(740,650,'bar','lime',40,-20,-180,-220)]

F='M14 14H310A76 76 0 0 1 386 90V386H90A76 76 0 0 1 14 310Z'
