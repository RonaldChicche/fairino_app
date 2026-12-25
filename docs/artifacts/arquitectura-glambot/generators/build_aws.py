import re,sys
from pathlib import Path
IC=Path(__file__).resolve().parent/'icons'; OUT=Path(sys.argv[1])
INK,MUTED,BLUE,TEAL,CLOUD,RED='#14202b','#4a5866','#3a4a85','#0e7c86','#4c62c7','#b42318'
FONT="'IBM Plex Sans', system-ui, sans-serif"
def icon(n,size=40,color=None):
    t=(IC/f'{n}.svg').read_text()
    vb=re.search(r'viewBox="([^"]+)"',t).group(1)
    inner=re.search(r'<svg[^>]*>(.*)</svg>',t,re.S).group(1)
    inner=re.sub(r'<title>.*?</title>|<!--.*?-->|<desc>.*?</desc>','',inner,flags=re.S)
    inner=re.sub(r'\s(id|xmlns:xlink|xmlns)="[^"]*"','',inner)
    inner=re.sub(r'<(\w+)([^<>]*?)\s*/>',r'<\1\2></\1>',inner)
    inner=re.sub(r'>\s+<','><',inner).strip()
    f=f'fill: {color}; ' if color else ''
    return f'<svg aria-hidden="true" width="{size}" height="{size}" viewBox="{vb}" style="flex: none; width: {size}px; height: {size}px; {f}border-radius: {4 if not color else 0}px">{inner}</svg>'
n=0
def seg(a,b,head,color,dash,name):
    global n
    (x1,y1),(x2,y2)=a,b
    hor=y1==y2; L=abs(x2-x1)+abs(y2-y1); h=4 if head else 0
    W,H=(L,8) if hor else (8,L); lx,ly=(min(x1,x2),y1-4) if hor else (x1-4,min(y1,y2))
    if hor: d=f'M 0 4 L {L-h} 4' if x2>x1 else f'M {L} 4 L {h} 4'
    else: d=f'M 4 0 L 4 {L-h}' if y2>y1 else f'M 4 {L} L 4 {h}'
    defs=me=''
    if head:
        n+=1; i=f'dc-arrow-head-filled-{n}'
        defs=f'<defs><marker id="{i}" orient="auto" markerWidth="5" markerHeight="5" refX="2" refY="2" overflow="visible"><path d="M0 0 L4 2 L0 4 Z" fill="{color}" stroke="none" style="stroke: none; fill: {color}; fill: context-stroke"/></marker></defs>'
        me=f' marker-end="url(#{i})"'
    acc=f'role="img" aria-label="{name}"' if head else 'aria-hidden="true"'
    da='stroke-dasharray: 6 6; ' if dash else ''
    return f'<svg {acc} width="{W}" height="{H}" viewBox="0 0 {W} {H}" preserveAspectRatio="none" style="position: absolute; left: {lx}px; top: {ly}px; width: {W}px; height: {H}px; overflow: visible; fill: none; stroke: {color}; stroke-width: 2; {da}stroke-linecap: round; stroke-linejoin: round">{defs}<path d="{d}"{me}></path></svg>'
def arrow(name,pts,color=CLOUD,dash=False):
    return '\n'.join(seg(pts[i],pts[i+1],i==len(pts)-2,color,dash,name) for i in range(len(pts)-1))
def zone(x,y,w,h,bg,bd,r=16): return f'<div style="position: absolute; left: {x}px; top: {y}px; width: {w}px; height: {h}px; box-sizing: border-box; background: {bg}; border: {bd}; border-radius: {r}px"></div>'
def card(x,y,w,h,title,tech,body,ic=None,bg='#ffffff',bd='1px solid #9eaedd',fg=INK,tc=MUTED,r=10,extra=''):
    al='left' if ic else 'center'
    t=f'<span><b style="font-size: 15px">{title}</b><br>'+(f'<span style="color: {tc}">{tech}</span><br>' if tech else '')+f'{body}</span>'
    return f'<div style="position: absolute; left: {x}px; top: {y}px; width: {w}px; height: {h}px; box-sizing: border-box; padding: 8px 12px; display: flex; gap: 12px; align-items: center; justify-content: {"flex-start" if ic else "center"}; text-align: {al}; font-size: 13px; line-height: 18px; background: {bg}; border: {bd}; border-radius: {r}px; color: {fg}; {extra}">{ic or ""}{t}</div>'
def lab(x,y,w,t,color=BLUE,al='left'): return f'<div style="position: absolute; left: {x}px; top: {y}px; width: {w}px; text-align: {al}; font-size: 13px; line-height: 16px; color: {color}">{t}</div>'
def cap(x,y,t,color): return f'<div style="position: absolute; left: {x}px; top: {y}px; font-size: 12px; line-height: 16px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: {color}; white-space: nowrap">{t}</div>'
def ph(x,y,ic,s): return f'<div style="position: absolute; left: {x}px; top: {y}px; width: {s}px; height: {s}px">{ic}</div>'
def page(name,title,w,h,body,css=''):
    (OUT/name).write_text(f'''<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600;700&amp;display=swap" rel="stylesheet">
<style>
body{{margin:0}}
{css}</style>
</helmet>
<div style="position: relative; width: {w}px; height: {h}px; background: #f3f6f8; font-family: {FONT}; color: {INK}">
{body}
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":{w},"height":{h}}}}}'>
class Component extends DCLogic {{
renderVals() {{
return {{}};
}}
}}
</script>
</body>
</html>
''',encoding='utf-8')
PROP='<span style="display: inline-block; padding: 2px 10px; border: 1px solid #9bd0d4; border-radius: 12px; font-size: 13px; line-height: 18px; font-weight: 600; color: #0b6670; background: #e6f3f4">Decidido · Notion D39 a D47</span>'

# ---- tablero 1
b=[]
b+=[zone(64,264,608,944,'#e8eef3','1px solid #c5d0da',18), zone(872,264,936,944,'#fff8ec','1px solid #f0c987',18),
    zone(336,336,312,816,'#f8fafc','2px solid #0e7c86',14), zone(896,336,888,384,'#fdeff1','1px solid #eeb3bc',14),
    zone(896,976,600,208,'#ffffff','1px solid #ead7b5',12)]
A=arrow
b+=[A('De la tablet al servidor local, por el wifi del edge',[(248,464),(359,464)],MUTED),
 A('De la pantalla del operador a la lógica de la toma',[(496,520),(496,567)],TEAL),
 A('De la lógica de la toma a la GoPro',[(360,600),(249,600)],TEAL),
 A('De la lógica de la toma al brazo, cuando la cámara ya graba',[(360,704),(249,704)],TEAL),
 A('Del paro de emergencia al brazo, sin pasar por el software',[(168,816),(168,745)],RED,True),
 A('De la lógica de la toma a la cola de subida',[(496,744),(496,815)],TEAL),
 A('De la cola de subida al render de respaldo, solo sin internet',[(496,928),(496,1015)],TEAL,True),
 A('Del edge a la API',[(632,464),(919,464)]),
 A('De la cola de subida a los videos crudos en S3',[(632,872),(919,872)]),
 A('De los crudos al render en Lambda',[(1136,872),(1231,872)]),
 A('Del render a los videos finales en S3',[(1448,872),(1543,872)]),
 A('Del render a la API, video listo',[(1340,808),(1340,764),(992,764),(992,521)]),
 A('De la API a Postgres',[(1064,520),(1064,640),(1231,640)]),
 A('Del panel a Postgres',[(1340,520),(1340,583)]),
 A('De la página del invitado a Postgres',[(1652,520),(1652,640),(1449,640)]),
 A('De la API a Resend',[(1028,408),(1028,169)]),
 A('De Resend al invitado, correo con el enlace',[(1136,116),(2043,116),(2043,1015)]),
 A('Del administrador al panel',[(1340,224),(1340,407)]),
 A('Del invitado a su página',[(1973,1016),(1973,464),(1761,464)]),
 A('De los videos finales a CloudFront',[(1652,936),(1652,1015)]),
 A('De CloudFront al invitado',[(1760,1072),(1903,1072)]),
 A('De GitHub a AWS, despliegue',[(1028,1264),(1028,1209)],MUTED),
 A('De Namecheap a AWS, dominio',[(1652,1264),(1652,1209)],MUTED)]
HW=dict(bg='#1f2a36',bd='none',fg='#ffffff',tc='#c9d3dc'); ED=dict(bd='1px solid #b8c4cf')
P=dict(bg='#dde4f7',bd='1px solid #7f91cf',tc=BLUE,r=20)
b+=[card(88,408,160,112,'Tablet','[Navegador]','el operador elige ruta y anota el correo',**HW),
 card(88,560,160,80,'GoPro HERO10','[USB]','graba el clip',**HW),
 card(88,664,160,80,'Brazo FR10','[Cable de red]','ejecuta la ruta',**HW),
 card(88,816,160,96,'Paro de emergencia','[Cableado]','fuera del software',bg='#ffffff',bd='2px solid #b42318',fg='#7a1f16',tc='#7a1f16'),
 card(360,408,272,112,'Servidor local','[Python · server/]','pantalla del operador, Studio de rutas, QR y página de respaldo',**ED),
 card(360,568,272,176,'Lógica de la toma','[Python · session/, camera/, robot/]','una toma a la vez<br><b style="color: #0b6670">el brazo no se mueve hasta que la cámara confirma que graba</b>',bd='2px solid #0e7c86'),
 card(360,816,272,112,'Cola de subida','[Python · uploader/]','reintenta sola si se cae internet',**ED),
 card(360,1016,272,112,'Render de respaldo','[Python · ffmpeg]','el mismo código que en Lambda, solo si no hay internet',bd='1.5px dotted #4c62c7'),
 card(920,408,216,112,'API','[Astro]','recibe tomas y da permiso para subir'),
 card(1232,408,216,112,'Panel de administración','[Astro]','negocios, eventos, logos y plantillas'),
 card(1544,408,216,112,'Página del invitado','[Astro]','ve, descarga y comparte'),
 card(1232,584,216,112,'Base de datos','[Postgres]','negocios, eventos, tomas y rutas',icon('postgresql',36,'#336791')),
 card(920,808,216,128,'S3 · crudos','','el video tal como sale de la GoPro; se borra al día siguiente',icon('s3',48)),
 card(1232,808,216,128,'Lambda','[Python · ffmpeg]','recorta, pone cámara lenta y el logo',icon('lambda',48)),
 card(1544,808,216,128,'S3 · finales','','el video listo; se borra a los 7 días',icon('s3',48)),
 card(1544,1016,216,112,'CloudFront','','entrega el video rápido y sin exponer S3',icon('cloudfront',48)),
 card(920,64,216,104,'Resend','[Correo]','envía el enlace al invitado',icon('resend',36,'#000000')),
 card(1232,152,216,72,'Administrador','','la empresa, desde su navegador',**P),
 card(1904,1016,208,112,'Invitado','[Con su celular]','recibe el enlace y ve su video',**P),
 card(920,1264,216,96,'GitHub','[Actions + Terraform]','despliega sin claves guardadas',icon('github',36,'#181717')),
 card(1544,1264,216,96,'Namecheap','[Dominio]','glam.datzoncompany .com'.replace('company .com','company.com') if 0 else 'subdominio glam',icon('namecheap',36,'#DE3723'))]
sup=[('eventbridge','EventBridge','borra todo a los 7 días'),('ssm','Parameter Store','claves, sin archivos .env'),('iam','IAM','permisos por persona y equipo'),('cloudwatch','CloudWatch','registros del edge y de AWS'),('budgets','Budgets','aviso si el gasto pasa de $10')]
b.append(cap(912,992,'Apoyo: sirven a todo lo demás','#7a4b00'))
for i,(ic,t,d) in enumerate(sup):
    x=912+(i%2)*296; y=1020+(i//2)*52
    b.append(f'<div style="position: absolute; left: {x}px; top: {y}px; width: 280px; height: 44px; display: flex; gap: 10px; align-items: center; font-size: 13px; line-height: 17px">{icon(ic,36)}<span><b>{t}</b><br><span style="color: {MUTED}">{d}</span></span></div>')
b+=[f'<h1 style="position: absolute; margin: 0; left: 64px; top: 64px; font-size: 32px; line-height: 38px; font-weight: 700; white-space: nowrap">Arquitectura del glambot en AWS</h1>',
 f'<div style="position: absolute; left: 64px; top: 112px; width: 740px; font-size: 16px; line-height: 24px; color: {MUTED}">Junto al robot queda solo lo que mueve el brazo y graba. El render, los videos, la web y los datos pasan a AWS. Modelo C4, nivel 2: contenedores.</div>',
 f'<div style="position: absolute; left: 64px; top: 176px; width: 300px">{PROP}</div>',
 cap(88,284,'Zona del evento · en el local','#3d4b58'), cap(352,352,'Edge · computadora del evento','#0b6670'),
 f'<div style="position: absolute; left: 352px; top: 370px; width: 288px; font-size: 13px; line-height: 16px; color: #0b6670">laptop o mini PC; Raspberry Pi por probar</div>',
 ph(1400,280,icon('aws',32),32), cap(1444,288,'Amazon Web Services · Virginia','#7a4b00'),
 ph(1400,352,icon('amplify',40),40), f'<div style="position: absolute; left: 1452px; top: 354px; width: 316px; font-size: 13px; line-height: 18px; color: #8a1f30"><b style="font-size: 15px">AWS Amplify</b><br>web, API y base de datos juntas</div>']
G='#0b6670'
b+=[lab(252,424,80,'wifi propio<br>del edge',MUTED,'center'),lab(508,536,110,'1 · pide la toma',G),lab(252,572,80,'2 · graba',G,'center'),lab(252,676,80,'3 · mueve',G,'center'),
 lab(180,772,130,'corta el movimiento','#7a1f16'),lab(508,772,120,'4 · clip crudo',G),lab(508,964,130,'solo sin internet',G),
 lab(684,404,176,'registra tomas y correos;<br>baja rutas y plantillas<br>antes del evento',BLUE,'center'),
 lab(684,828,176,'5 · sube el crudo<br>por el router 4G/5G',BLUE,'center'),
 lab(1140,844,88,'6 · avisa',BLUE,'center'),lab(1452,844,88,'7 · guarda',BLUE,'center'),lab(1108,736,120,'8 · video listo',BLUE,'center'),
 lab(1080,612,140,'lee y guarda',BLUE,'center'),lab(1040,208,130,'9 · pide el correo'),lab(1352,240,80,'gestiona'),
 lab(1640,88,220,'10 · llega el correo con el enlace',BLUE,'center'),lab(1816,436,140,'11 · abre el enlace',BLUE,'center'),
 lab(1664,968,60,'lee'),lab(1812,1012,88,'12 · mira y<br>descarga',BLUE,'center'),lab(1040,1228,90,'despliega',MUTED),lab(1664,1228,130,'apunta el dominio',MUTED)]
# leyenda
b.append(cap(64,1264,'Leyenda','#3d4b58'))
for i,(c,d,t) in enumerate([(TEAL,'solid','Pasa en el local, sin internet'),(CLOUD,'solid','Pasa en la nube, necesita internet'),(RED,'dashed','Seguridad física, fuera del software')]):
    y=1292+i*24
    b.append(f'<div style="position: absolute; left: 64px; top: {y+9}px; width: 40px; height: 0; border-top: 2px {d} {c}"></div>'); b.append(lab(116,y+2,250,t,INK))
b.append('<div style="position: absolute; left: 392px; top: 1292px; width: 40px; height: 20px; box-sizing: border-box; background: #ffffff; border: 1.5px dotted #4c62c7; border-radius: 4px"></div>'); b.append(lab(444,1294,210,'Solo se usa como respaldo',INK))
page('Aws_Arquitectura.dc.html','Arquitectura del glambot en AWS',2176,1424,'\n'.join(b))

# ---- tablero 2
rows=[('Web, API y panel','Vercel','amplify','AWS Amplify','$0 en pruebas; $20 desde el primer evento'),
('Base de datos','Supabase','amplify','Postgres de Amplify','Incluida en el plan de Amplify'),
('Render del video','En el edge','lambda','AWS Lambda','$0, entre 600 y 900 videos gratis al mes'),
('Guardar los videos','Cloudflare R2','s3','Amazon S3','$0.20'),
('Entregar los videos','Cloudflare R2','cloudfront','Amazon CloudFront','$0, hasta 1 TB al mes'),
('Correos','Resend','resend','Resend, igual que antes','$0 hasta 100 al día; $20 el mes de un evento mayor'),
('Limpieza diaria','Cron de Vercel','eventbridge','Amazon EventBridge','$0'),
('Claves','Archivo .env','ssm','AWS Parameter Store','$0'),
('Despliegue','Por definir','github','GitHub Actions y Terraform','$0'),
('Robot, cámara y operador','En el edge',None,'En el edge, igual que antes','Solo el internet móvil')]
W=[20,17,33,30]
td='padding: 10px 16px; border-bottom: 1px solid #dbe2e9; font-size: 15px; line-height: 21px; text-align: left; vertical-align: middle; '
def cell(tag,i,c,first,extra=''):
    return f'<{tag} style="{f"width: {W[i]}%; " if first else ""}{td}{extra}">{c}</{tag.split()[0]}>'
hs='background: #e8eef3; font-size: 13px; font-weight: 700; color: #3d4b58; '
t='<table class="serv" style="width: 1312px; background: #ffffff; border: 1px solid #c5d0da; border-radius: 12px"><thead><tr>'+''.join(cell('th scope="col"',i,c,True,hs) for i,c in enumerate(['Pieza','Antes','Ahora','Costo al mes, 1 evento de 500 videos']))+'</tr></thead><tbody>'
for p,a,ic,s,c in rows:
    im=icon(ic,32,{'resend':'#000000','github':'#181717'}.get(ic)) if ic else '<span style="flex: none; width: 32px"></span>'
    t+='<tr>'+cell('th scope="row"',0,p,False,'font-weight: 700; ')+cell('td',1,a,False,f'color: {MUTED}; ')+cell('td',2,f'<div style="display: flex; align-items: center; gap: 12px">{im}<b>{s}</b></div>',False)+cell('td',3,c,False)+'</tr>'
t+='</tbody></table>'
steps=[('Prueba del render','Subir un crudo a S3, renderizarlo en Lambda y medir tiempo y costo reales.'),
('Web y base','Amplify con la API, la base de datos y la página del invitado.'),
('Unir el edge','La cola sube el crudo y la pantalla del operador lanza la toma.'),
('Correos y panel','Resend, limpieza diaria y panel de administración.'),
('Ensayo completo','Robot, cámara y nube juntos, también cortando internet.')]
st=''.join(f'<li style="flex: 1 1 0; box-sizing: border-box; padding: 16px; background: #ffffff; border: 1px solid #c5d0da; border-radius: 12px; font-size: 15px; line-height: 21px"><b>{i+1}. {a}</b><br><span style="color: {MUTED}">{d}</span></li>' for i,(a,d) in enumerate(steps))
H2='margin: 0; font-size: 20px; line-height: 26px; font-weight: 700'
body=f'''<div style="box-sizing: border-box; width: 1440px; padding: 64px; display: flex; flex-direction: column; gap: 32px">
<div style="display: flex; flex-direction: column; gap: 12px; align-items: flex-start"><h1 style="margin: 0; font-size: 32px; line-height: 38px; font-weight: 700">Qué cambia y cuánto cuesta</h1>
<p style="margin: 0; max-width: 900px; font-size: 16px; line-height: 24px; color: {MUTED}">La nube usa dos proveedores: AWS y Resend. Los costos son estimados con tomas de 4 segundos; una toma de 10 segundos cuesta unas 2.5 veces más de render.</p>{PROP}</div>
{t}
<div style="display: flex; flex-direction: column; gap: 16px"><h2 style="{H2}">Cómo lo montaríamos</h2><ol style="margin: 0; padding: 0; list-style: none; display: flex; gap: 16px">{st}</ol></div>
<div style="display: flex; flex-direction: column; gap: 8px"><h2 style="{H2}">Por confirmar</h2><p style="margin: 0; max-width: 1200px; font-size: 15px; line-height: 23px">Amplify no parece tener soporte de Terraform: se despliega con su propia herramienta. Su plan gratis puede pausar la web, así que se usa solo en pruebas (D42). Falta medir el render en Lambda de verdad y probar el edge en una Raspberry Pi. Si se cae internet en el evento, el video se renderiza en el local y sube cuando vuelva.</p></div>
</div>'''
page('Aws_Cambios.dc.html','Qué cambia y cuánto cuesta',1440,1160,body,'.serv{border-collapse:separate;border-spacing:0;overflow:clip}\n.serv tbody tr:last-child th,.serv tbody tr:last-child td{border-bottom:none !important}\n')

# ---- tablero 3: monitoreo
n=0; b=[]
b+=[zone(64,216,608,784,'#e8eef3','1px solid #c5d0da',18),zone(872,216,936,784,'#fff8ec','1px solid #f0c987',18),zone(336,280,312,688,'#f8fafc','2px solid #0e7c86',14)]
b+=[A('Del brazo al vigilante, estado del robot',[(248,520),(359,520)],TEAL),A('De la GoPro al vigilante, estado de la cámara',[(248,648),(359,648)],TEAL),
 A('Del vigilante al router, prueba de internet',[(360,776),(249,776)],TEAL),A('Del vigilante al registro local',[(496,480),(496,433)],TEAL),
 A('Del vigilante a la pantalla del operador',[(496,816),(496,863)],TEAL),A('De la pantalla del operador a la tablet',[(360,904),(249,904)],TEAL),
 A('Del registro local a la API, por lotes',[(632,392),(919,392)]),A('Del vigilante a la API, señal de vida',[(632,648),(919,648)]),
 A('De la API a la base de datos',[(1136,392),(1231,392)]),A('De la API a CloudWatch',[(1136,648),(1231,648)]),
 A('De la base de datos al panel de monitoreo',[(1448,392),(1543,392)]),A('De CloudWatch a los avisos',[(1448,648),(1543,648)]),
 A('De Lambda, S3 y CloudFront a CloudWatch',[(1340,808),(1340,705)]),
 A('Del administrador al panel de monitoreo',[(2008,464),(2008,392),(1761,392)]),A('De los avisos al administrador',[(1760,648),(2008,648),(2008,577)])]
b+=[card(88,480,160,80,'Brazo FR10','[Cable de red]','posición y errores',**HW),card(88,608,160,80,'GoPro HERO10','[USB]','batería y espacio',**HW),
 card(88,736,160,80,'Router 4G/5G','[Internet]','hay o no hay señal',**HW),card(88,864,160,80,'Tablet','[Navegador]','el operador ve todo',**HW),
 card(360,352,272,80,'Registro local','[Archivo, 7 días]','queda guardado aunque no haya internet',**ED),
 card(360,480,272,336,'Vigilante','[Python · monitor/, nuevo]','lee el robot por la conexión que ya usa la toma, sin abrir otra<br><br>prueba internet cada 10 s: 3 fallos seguidos significa «sin internet»<br><br>revisa también disco, temperatura y videos pendientes<br><br><b style="color: #0b6670">nunca frena una toma</b>',bd='2px solid #0e7c86'),
 card(360,864,272,80,'Pantalla del operador','[Python · server/]','verde, amarillo o rojo por pieza',**ED),
 card(920,336,216,368,'API','[Astro en Amplify]','recibe la señal y los registros con el token de cada equipo<br><br>rechaza todo lo que traiga un correo',icon('amplify',48)),
 card(1232,336,216,112,'Base de datos','[Postgres]','último estado de cada equipo',icon('postgresql',36,'#336791')),
 card(1544,336,216,112,'Panel de monitoreo','[Astro en Amplify]','estado en vivo, se actualiza cada 10 s',icon('amplify',48)),
 card(1232,592,216,112,'CloudWatch','','todos los registros en un solo lugar, 30 días',icon('cloudwatch',48)),
 card(1544,592,216,112,'Avisos','[Alarmas + SNS]','correo cuando algo falla',icon('sns',48)),
 card(1232,808,216,128,'Lambda y el resto','[S3, CloudFront]','cada render deja su duración y su error',icon('lambda',48)),
 card(1904,464,208,112,'Administrador','[Desde cualquier lugar]','mira el panel y recibe avisos',**P),
 card(1544,808,240,128,'Desde lejos solo se mira','','nadie puede mover el brazo por internet: eso se hace junto al robot',bg='#fdecea',bd='1px solid #f0b8b2',fg='#7a1f16')]
b+=[f'<h1 style="position: absolute; margin: 0; left: 64px; top: 64px; font-size: 32px; line-height: 38px; font-weight: 700; white-space: nowrap">Monitoreo del edge, del robot y de AWS</h1>',
 f'<div style="position: absolute; left: 64px; top: 112px; width: 1200px; font-size: 16px; line-height: 24px; color: {MUTED}">Un vigilante junto al robot revisa todo y avisa a la nube cada 15 segundos. Si la señal deja de llegar, la web sabe que el evento se quedó sin internet.</div>',
 f'<div style="position: absolute; left: 64px; top: 152px; width: 300px">{PROP}</div>',cap(88,236,'Zona del evento · en el local','#3d4b58'),cap(352,300,'Edge · computadora del evento','#0b6670'),
 ph(896,236,icon('aws',32),32),cap(940,244,'Amazon Web Services','#7a4b00'),
 lab(252,492,80,'estado',G,'center'),lab(252,620,80,'estado',G,'center'),lab(252,748,80,'prueba',G,'center'),lab(252,876,80,'muestra',G,'center'),
 lab(508,448,110,'guarda todo',G),lab(508,832,110,'actualiza',G),
 lab(684,348,176,'sube los registros;<br>lo pendiente, al volver',BLUE,'center'),lab(684,604,176,'señal de vida cada 15 s<br>con el estado del robot',BLUE,'center'),
 lab(1140,364,88,'actualiza',BLUE,'center'),lab(1140,620,88,'escribe',BLUE,'center'),lab(1452,364,88,'consulta',BLUE,'center'),lab(1452,620,88,'alarma',BLUE,'center'),
 lab(1352,748,160,'registros automáticos'),lab(1816,364,140,'abre el panel',BLUE,'center'),lab(1816,660,150,'recibe el correo',BLUE,'center')]
page('Aws_Monitoreo.dc.html','Monitoreo del edge, del robot y de AWS',2176,1064,'\n'.join(b))

# ---- tablero 4: que se vigila
W=[17,40,18,25]
rows=[('Internet','Si hay conexión, qué tan rápida es y desde cuándo falta','Tablet y panel','Más de 1 minuto sin señal durante un evento'),
('Brazo FR10','Conexión, modo, programa, si se mueve, articulaciones, errores y paro de emergencia','Tablet y panel','Error, paro de emergencia o conexión perdida'),
('GoPro','Conexión, si graba, batería y espacio en la tarjeta','Tablet y panel','Batería o espacio bajos'),
('Computadora del evento','Disco, temperatura, memoria y si se reinició','Tablet y panel','Disco casi lleno'),
('Tomas','Paso en que va cada una, cuánto tardó y por qué falló','Tablet y panel','Una toma queda en «failed»'),
('Cola de subida','Videos pendientes y antigüedad del más viejo','Tablet y panel','Algo lleva más de 15 minutos con internet'),
('Render en Lambda','Duración, costo y error de cada video','Panel y CloudWatch','Un render falla dos veces'),
('Web y API','Peticiones, errores y lentitud','CloudWatch','Errores repetidos en 5 minutos'),
('Correos','Enviados, rebotados y fallidos, sin mostrar la dirección','Panel','Se acerca al límite diario de Resend'),
('Gasto','Costo acumulado del mes','AWS Budgets','Pasa de $10')]
t='<table class="serv" style="width: 1312px; background: #ffffff; border: 1px solid #c5d0da; border-radius: 12px"><thead><tr>'+''.join(cell('th scope="col"',i,c,True,hs) for i,c in enumerate(['Qué','Qué datos guarda','Dónde lo ves','Cuándo te avisa']))+'</tr></thead><tbody>'
for r in rows: t+='<tr>'+cell('th scope="row"',0,r[0],False,'font-weight: 700; ')+''.join(cell('td',i+1,c,False) for i,c in enumerate(r[1:]))+'</tr>'
t+='</tbody></table>'
def cards(xs): return '<ol style="margin: 0; padding: 0; list-style: none; display: flex; gap: 16px">'+''.join(f'<li style="flex: 1 1 0; box-sizing: border-box; padding: 16px; background: #ffffff; border: 1px solid #c5d0da; border-radius: 12px; font-size: 15px; line-height: 21px"><b>{i+1}. {a}</b><br><span style="color: {MUTED}">{d}</span></li>' for i,(a,d) in enumerate(xs))+'</ol>'
c1=cards([('Se corta','El vigilante falla 3 pruebas seguidas, unos 30 segundos. La tablet muestra «sin internet» y la cola se pausa.'),
('La web se entera','Pasa 1 minuto sin señal de vida. El panel muestra «sin conexión desde 21:12» y te llega un correo.'),
('El evento sigue','Robot, cámara y render de respaldo no dependen de internet. Todo queda en el registro local.'),
('Vuelve','La cola sube los videos y los registros pendientes, con su hora original. El panel se pone al día.')])
body=f'''<div style="box-sizing: border-box; width: 1440px; padding: 64px; display: flex; flex-direction: column; gap: 32px">
<div style="display: flex; flex-direction: column; gap: 12px; align-items: flex-start"><h1 style="margin: 0; font-size: 32px; line-height: 38px; font-weight: 700">Qué se vigila y cuándo avisa</h1>
<p style="margin: 0; max-width: 1000px; font-size: 16px; line-height: 24px; color: {MUTED}">Cada registro lleva la hora, el equipo y el ID de la toma, para seguir un video de punta a punta. Nunca lleva el correo del invitado. Los límites son un punto de partida.</p>{PROP}</div>
{t}
<div style="display: flex; flex-direction: column; gap: 16px"><h2 style="{H2}">Qué pasa si se corta internet</h2>{c1}</div>
<div style="display: flex; flex-direction: column; gap: 8px"><h2 style="{H2}">Por confirmar</h2><p style="margin: 0; max-width: 1240px; font-size: 15px; line-height: 23px">Leer con la cámara real la batería y el espacio, que la API de GoPro sí ofrece. La señal de vida mantiene despierta la base: un evento de 8 horas gasta unas 4 de las 100 horas de capacidad gratis al mes, así que solo se envía con el edge encendido. El panel tiene hasta 25 segundos de retraso: sirve para saber qué pasa, no como protección de las personas.</p></div>
</div>'''
page('Aws_Vigilancia.dc.html','Qué se vigila y cuándo avisa',1440,1104,body,'.serv{border-collapse:separate;border-spacing:0;overflow:clip}\n.serv tbody tr:last-child th,.serv tbody tr:last-child td{border-bottom:none !important}\n')
