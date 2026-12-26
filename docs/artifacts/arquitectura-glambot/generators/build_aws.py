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
PROP='<span style="display: inline-block; padding: 2px 10px; border: 1px solid #9bd0d4; border-radius: 12px; font-size: 13px; line-height: 18px; font-weight: 600; color: #0b6670; background: #e6f3f4">Decidido · Notion D39 a D59</span>'

# ---- tablero 1
b=[]
b+=[zone(64,264,608,944,'#e8eef3','1px solid #c5d0da',18), zone(872,264,936,944,'#fff8ec','1px solid #f0c987',18),
    zone(336,336,312,816,'#f8fafc','2px solid #0e7c86',14), zone(896,336,888,384,'#fdeff1','1px solid #eeb3bc',14),
    zone(896,976,600,208,'#ffffff','1px solid #ead7b5',12)]
A=arrow
b+=[A('De la tablet al servidor local, por el wifi del router',[(248,464),(359,464)],MUTED),
 A('De la pantalla del operador a la lógica de la toma',[(496,520),(496,567)],TEAL),
 A('De la lógica de la toma a la GoPro',[(360,600),(249,600)],TEAL),
 A('De la lógica de la toma al brazo, cuando la cámara ya graba',[(360,704),(249,704)],TEAL),
 A('Del paro de emergencia al brazo, sin pasar por el software',[(168,816),(168,745)],RED,True),
 A('De la lógica de la toma a la cola de subida',[(496,744),(496,815)],TEAL),
 A('De la cola de subida al render de respaldo, solo sin internet',[(496,928),(496,1015)],TEAL,True),
 A('De la cola de subida a la API',[(632,848),(696,848),(696,464),(919,464)]),
 A('De la cola de subida a los videos crudos en S3',[(632,896),(919,896)]),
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
 card(1544,808,216,128,'S3 · finales','','el video listo; se borra al vencer el plazo',icon('s3',48)),
 card(1544,1016,216,112,'CloudFront','','entrega el video rápido y sin exponer S3',icon('cloudfront',48)),
 card(920,64,216,104,'Resend','[Correo]','envía el enlace al invitado',icon('resend',36,'#000000')),
 card(1232,152,216,72,'Administrador','','la empresa, desde su navegador',**P),
 card(1904,1016,208,112,'Invitado','[Con su celular]','recibe el enlace y ve su video',**P),
 card(920,1264,216,96,'GitHub','[Actions + Terraform]','despliega sin claves guardadas',icon('github',36,'#181717')),
 card(1544,1264,216,96,'Namecheap','[Dominio]','glam.datzoncompany .com'.replace('company .com','company.com') if 0 else 'subdominio glam',icon('namecheap',36,'#DE3723'))]
sup=[('eventbridge','EventBridge','borra todo al vencer el plazo'),('ssm','Parameter Store','claves, sin archivos .env'),('iam','IAM','permisos por persona y equipo'),('iot','IoT Core','estado del edge en vivo (D58)'),('cloudwatch','CloudWatch','registros del edge y de AWS'),('budgets','Budgets','aviso si el gasto pasa de $10')]
b.append(cap(912,992,'Apoyo: sirven a todo lo demás','#7a4b00'))
for i,(ic,t,d) in enumerate(sup):
    x=912+(i%2)*296; y=1020+(i//2)*52
    b.append(f'<div style="position: absolute; left: {x}px; top: {y}px; width: 280px; height: 44px; display: flex; gap: 10px; align-items: center; font-size: 13px; line-height: 17px">{icon(ic,36)}<span><b>{t}</b><br><span style="color: {MUTED}">{d}</span></span></div>')
b+=[f'<h1 style="position: absolute; margin: 0; left: 64px; top: 64px; font-size: 32px; line-height: 38px; font-weight: 700; white-space: nowrap">Nivel 2 · Arquitectura en AWS</h1>',
 f'<div style="position: absolute; left: 64px; top: 112px; width: 740px; font-size: 16px; line-height: 24px; color: {MUTED}">Junto al robot queda solo lo que mueve el brazo y graba. El render, los videos, la web y los datos pasan a AWS. Modelo C4: contenedores.</div>',
 f'<div style="position: absolute; left: 64px; top: 176px; width: 300px">{PROP}</div>',
 cap(88,284,'Zona del evento · en el local','#3d4b58'), cap(352,352,'Edge · computadora del evento','#0b6670'),
 f'<div style="position: absolute; left: 352px; top: 370px; width: 288px; font-size: 13px; line-height: 16px; color: #0b6670">la que elijamos; hoy la laptop (D41)</div>',
 ph(1400,280,icon('aws',32),32), cap(1444,288,'Amazon Web Services · Virginia','#7a4b00'),
 ph(1400,352,icon('amplify',40),40), f'<div style="position: absolute; left: 1452px; top: 354px; width: 316px; font-size: 13px; line-height: 18px; color: #8a1f30"><b style="font-size: 15px">AWS Amplify</b><br>web, API y base de datos juntas</div>']
G='#0b6670'
b+=[lab(250,424,108,'wifi de<br>nuestro router',MUTED,'center'),lab(508,536,110,'1 · pide la toma',G),lab(252,572,80,'2 · graba',G,'center'),lab(252,676,80,'3 · mueve',G,'center'),
 lab(180,772,130,'corta el movimiento','#7a1f16'),lab(508,772,120,'4 · clip crudo',G),lab(508,964,130,'solo sin internet',G),
 lab(708,600,150,'registra tomas y correos;<br>baja rutas y plantillas<br>antes del evento'),
 lab(684,908,176,'5 · sube el crudo<br>por nuestro router',BLUE,'center'),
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
('Estado del edge','Un aviso a la web','iot','AWS IoT Core','Centavos: unos 2 000 mensajes por evento'),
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
<div style="display: flex; flex-direction: column; gap: 8px"><h2 style="{H2}">Por confirmar</h2><p style="margin: 0; max-width: 1200px; font-size: 15px; line-height: 23px">Amplify no parece tener soporte de Terraform: se despliega con su propia herramienta. El estado de Terraform vive en un bucket de S3 privado y no guarda claves (D59). El plan gratis de Amplify puede pausar la web, así que se usa solo en pruebas (D42). Falta medir el render en Lambda de verdad y elegir la computadora del edge. Si se cae internet en el evento, el video se renderiza en el local y sube cuando vuelva.</p></div>
</div>'''
page('Aws_Cambios.dc.html','Qué cambia y cuánto cuesta',1440,1240,body,'.serv{border-collapse:separate;border-spacing:0;overflow:clip}\n.serv tbody tr:last-child th,.serv tbody tr:last-child td{border-bottom:none !important}\n')

# ---- tablero 3: monitoreo
n=0; b=[]
b+=[zone(64,216,608,784,'#e8eef3','1px solid #c5d0da',18),zone(872,216,936,784,'#fff8ec','1px solid #f0c987',18),zone(336,280,312,688,'#f8fafc','2px solid #0e7c86',14)]
b+=[A('Del brazo al vigilante, estado del robot',[(248,520),(359,520)],TEAL),A('De la GoPro al vigilante, estado de la cámara',[(248,648),(359,648)],TEAL),
 A('Del vigilante al router, prueba de internet',[(360,776),(249,776)],TEAL),A('Del vigilante al registro local',[(496,480),(496,433)],TEAL),
 A('Del vigilante a la pantalla del operador',[(496,816),(496,863)],TEAL),A('De la pantalla del operador a la tablet',[(360,904),(249,904)],TEAL),
 A('Del registro local a IoT Core, por lotes',[(632,392),(919,392)]),A('Del vigilante a IoT Core, señal de vida',[(632,648),(919,648)]),
 A('De IoT Core al último estado',[(1136,392),(1231,392)]),A('De IoT Core a CloudWatch',[(1136,648),(1231,648)]),
 A('Del último estado al panel de monitoreo',[(1448,392),(1543,392)]),A('De CloudWatch a los avisos',[(1448,648),(1543,648)]),
 A('De Lambda, S3 y CloudFront a CloudWatch',[(1340,808),(1340,705)]),
 A('Del administrador al panel de monitoreo',[(2008,464),(2008,392),(1761,392)]),A('De los avisos al administrador',[(1760,648),(2008,648),(2008,577)])]
b+=[card(88,480,160,80,'Brazo FR10','[Cable de red]','posición y errores',**HW),card(88,608,160,80,'GoPro HERO10','[USB]','batería y espacio',**HW),
 card(88,736,160,80,'Router 4G/5G','[Internet]','hay o no hay señal',**HW),card(88,864,160,80,'Tablet','[Navegador]','el operador ve todo',**HW),
 card(360,352,272,80,'Registro local','[Archivo en el edge]','queda guardado aunque no haya internet',**ED),
 card(360,480,272,336,'Vigilante','[Python · monitor/, nuevo]','lee el robot por la conexión que ya usa la toma, sin abrir otra<br><br>prueba internet cada 10 s: 3 fallos seguidos significa «sin internet»<br><br>revisa también disco, temperatura y videos pendientes<br><br><b style="color: #0b6670">nunca frena una toma</b>',bd='2px solid #0e7c86'),
 card(360,864,272,80,'Pantalla del operador','[Python · server/]','verde, amarillo o rojo por pieza',**ED),
 card(920,336,216,368,'IoT Core','[Broker MQTT de AWS]','cada equipo entra con su certificado<br><br><b>solo recibe</b>: el equipo no acepta órdenes por aquí<br><br>nota solo si un equipo se desconecta',icon('iot',48)),
 card(1232,336,216,112,'Último estado','[Shadow de IoT Core]','queda aunque el equipo se apague',icon('iot',48)),
 card(1544,336,216,112,'Panel de monitoreo','[Astro en Amplify]','estado en vivo, se actualiza cada 10 s',icon('amplify',48)),
 card(1232,592,216,112,'CloudWatch','','todos los registros en un solo lugar',icon('cloudwatch',48)),
 card(1544,592,216,112,'Avisos','[Alarmas + SNS]','correo cuando algo falla',icon('sns',48)),
 card(1232,808,216,128,'Lambda y el resto','[S3, CloudFront]','cada render deja su duración y su error',icon('lambda',48)),
 card(1904,464,208,112,'Administrador','[Desde cualquier lugar]','mira el panel y recibe avisos',**P),
 card(1544,808,240,128,'Desde lejos solo se mira','','nadie puede mover el brazo por internet: eso se hace junto al robot',bg='#fdecea',bd='1px solid #f0b8b2',fg='#7a1f16')]
b+=[f'<h1 style="position: absolute; margin: 0; left: 64px; top: 64px; font-size: 32px; line-height: 38px; font-weight: 700; white-space: nowrap">Monitoreo del edge, del robot y de AWS</h1>',
 f'<div style="position: absolute; left: 64px; top: 112px; width: 1200px; font-size: 16px; line-height: 24px; color: {MUTED}">Un vigilante junto al robot revisa todo y avisa a la nube cada 15 segundos (D58). Si el equipo se desconecta, AWS lo nota y te avisa.</div>',
 f'<div style="position: absolute; left: 64px; top: 152px; width: 300px">{PROP}</div>',cap(88,236,'Zona del evento · en el local','#3d4b58'),cap(352,300,'Edge · computadora del evento','#0b6670'),
 ph(896,236,icon('aws',32),32),cap(940,244,'Amazon Web Services','#7a4b00'),
 lab(252,492,80,'estado',G,'center'),lab(252,620,80,'estado',G,'center'),lab(252,748,80,'prueba',G,'center'),lab(252,876,80,'muestra',G,'center'),
 lab(508,448,110,'guarda todo',G),lab(508,832,110,'actualiza',G),
 lab(684,348,176,'registros sin correos;<br>lo pendiente, al volver',BLUE,'center'),lab(684,604,176,'señal de vida cada 15 s<br>con el estado del robot',BLUE,'center'),
 lab(1140,364,88,'actualiza',BLUE,'center'),lab(1140,620,88,'escribe',BLUE,'center'),lab(1452,364,88,'consulta',BLUE,'center'),lab(1452,620,88,'alarma',BLUE,'center'),
 lab(1352,748,160,'registros automáticos'),lab(1816,364,140,'abre el panel',BLUE,'center'),lab(1816,660,150,'recibe el correo',BLUE,'center')]
page('Aws_Monitoreo.dc.html','Monitoreo del edge, del robot y de AWS',2176,1064,'\n'.join(b))

# ---- tablero 4: que se vigila
W=[17,40,18,25]
rows=[('Internet','Si hay conexión, qué tan rápida es y desde cuándo falta','Tablet y panel','Más de 1 minuto desconectado durante un evento'),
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
('AWS se entera','IoT Core nota la desconexión, espera 1 minuto y confirma que sigue caída. El panel muestra «sin conexión desde 21:12» y te llega un correo.'),
('El evento sigue','Robot, cámara y render de respaldo no dependen de internet. Todo queda en el registro local.'),
('Vuelve','La cola sube los videos y los registros pendientes, con su hora original. El panel se pone al día.')])
body=f'''<div style="box-sizing: border-box; width: 1440px; padding: 64px; display: flex; flex-direction: column; gap: 32px">
<div style="display: flex; flex-direction: column; gap: 12px; align-items: flex-start"><h1 style="margin: 0; font-size: 32px; line-height: 38px; font-weight: 700">Qué se vigila y cuándo avisa</h1>
<p style="margin: 0; max-width: 1000px; font-size: 16px; line-height: 24px; color: {MUTED}">Cada registro lleva la hora, el equipo y el ID de la toma, para seguir un video de punta a punta. Nunca lleva el correo del invitado. Los límites son un punto de partida.</p>{PROP}</div>
{t}
<div style="display: flex; flex-direction: column; gap: 16px"><h2 style="{H2}">Qué pasa si se corta internet</h2>{c1}</div>
<div style="display: flex; flex-direction: column; gap: 8px"><h2 style="{H2}">Por confirmar</h2><p style="margin: 0; max-width: 1240px; font-size: 15px; line-height: 23px">IoT Core puede tardar en notar un corte brusco, según el tiempo de espera que se configure: falta medirlo. El panel tiene hasta 25 segundos de retraso: sirve para saber qué pasa, no como protección de las personas.</p></div>
</div>'''
page('Aws_Vigilancia.dc.html','Qué se vigila y cuándo avisa',1440,1128,body,'.serv{border-collapse:separate;border-spacing:0;overflow:clip}\n.serv tbody tr:last-child th,.serv tbody tr:last-child td{border-bottom:none !important}\n')

# ---- niveles C4 y revision
CSS='.serv{border-collapse:separate;border-spacing:0;overflow:clip}\n.serv tbody tr:last-child th,.serv tbody tr:last-child td{border-bottom:none !important}\n'
def chip(t,c='#0b6670',bg='#e6f3f4',bd='#9bd0d4'): return f'<span style="display: inline-block; padding: 1px 8px; border: 1px solid {bd}; border-radius: 10px; font-size: 12px; line-height: 17px; font-weight: 600; color: {c}; background: {bg}; white-space: nowrap">{t}</span>'
HECHO=chip('Hecho'); BORR=chip('Borrador','#7a4b00','#fff8ec','#f0c987'); FALTA=chip('Falta','#7a1f16','#fdecea','#f0b8b2')
TU=chip('Decides tú','#3a4a85','#e9edfa','#bac6eb'); CONS=chip('Al construir','#3d4b58','#e8eef3','#c5d0da')
def tabla(ws,heads,rows,width):
    t=f'<table class="serv" style="width: {width}px; background: #ffffff; border: 1px solid #c5d0da; border-radius: 12px"><thead><tr>'+''.join(f'<th scope="col" style="width: {w}%; {td}{hs}">{h}</th>' for w,h in zip(ws,heads))+'</tr></thead><tbody>'
    for r in rows: t+='<tr>'+f'<th scope="row" style="{td}font-weight: 700; ">{r[0]}</th>'+''.join(f'<td style="{td}">{c}</td>' for c in r[1:])+'</tr>'
    return t+'</tbody></table>'
def hoja(titulo,sub,partes,w=1440):
    return f'<div style="box-sizing: border-box; width: {w}px; padding: 64px; display: flex; flex-direction: column; gap: 28px"><div style="display: flex; flex-direction: column; gap: 12px; align-items: flex-start"><h1 style="margin: 0; font-size: 32px; line-height: 38px; font-weight: 700">{titulo}</h1><p style="margin: 0; max-width: 1080px; font-size: 16px; line-height: 24px; color: {MUTED}">{sub}</p></div>'+''.join(partes)+'</div>'
def seccion(t,c): return f'<div style="display: flex; flex-direction: column; gap: 16px"><h2 style="{H2}">{t}</h2>{c}</div>'
def cab(t,s,w=1200): return [f'<h1 style="position: absolute; margin: 0; left: 64px; top: 64px; font-size: 32px; line-height: 38px; font-weight: 700; white-space: nowrap">{t}</h1>',f'<div style="position: absolute; left: 64px; top: 112px; width: {w}px; font-size: 16px; line-height: 24px; color: {MUTED}">{s}</div>']

# nivel 1: contexto
n=0
b=[A('Del operador al glambot',[(440,448),(847,448)]),A('Del administrador al glambot',[(440,592),(847,592)]),A('Del glambot al invitado, entrega el video',[(1328,448),(1735,448)]),
 A('Del glambot a Resend, pide el correo',[(1328,592),(1735,592)]),A('De Resend al invitado, manda el enlace',[(1876,544),(1876,497)]),
 A('Del glambot al brazo',[(956,640),(956,799)],TEAL),A('Del glambot a la GoPro',[(1220,640),(1220,799)],TEAL),A('Del paro de emergencia al brazo',[(696,848),(847,848)],RED,True),
 A('Del negocio al glambot, solo un acuerdo',[(1088,304),(1088,399)],MUTED,True)]
b+=[card(160,400,280,96,'Operador','[Persona · tablet]','registra el correo y lanza la toma',**P),card(160,544,280,96,'Administrador','[Persona · navegador]','prepara eventos y vigila desde lejos',**P),
 card(1736,400,280,96,'Invitado','[Persona · celular]','posa y recibe su video',**P),card(948,208,280,96,'Negocio','[Quien contrata]','da su logo; no entra al sistema (D32)',bg='#ffffff',bd='1.5px dashed #7f91cf',r=20),
 f'<div style="position: absolute; left: 848px; top: 400px; width: 480px; height: 240px; box-sizing: border-box; padding: 24px; display: flex; align-items: center; justify-content: center; text-align: center; font-size: 16px; line-height: 24px; background: #ffffff; border: 2px solid #0e7c86; border-radius: 16px"><span><b style="font-size: 24px; line-height: 32px">Glambot</b><br>graba una toma con el brazo y la cámara, la renderiza con el logo del evento y la entrega por correo</span></div>',
 card(1736,544,280,96,'Resend','[Servicio externo]','envía el correo',icon('resend',36,'#000000')),card(848,800,216,96,'Brazo FR10','[Robot industrial]','ejecuta rutas ya cargadas',**HW),card(1112,800,216,96,'GoPro HERO10','[Cámara]','graba en 4K a 120 fps',**HW),
 card(416,800,280,96,'Paro de emergencia','[Botón cableado]','protege a las personas, sin software',bg='#ffffff',bd='2px solid #b42318',fg='#7a1f16',tc='#7a1f16')]
b+=cab('Nivel 1 · Contexto','Quién usa el glambot y con qué se conecta. Es la vista más alta: el resto de niveles abre la caja del centro.')
b+=[lab(560,420,170,'opera, en el evento',BLUE,'center'),lab(560,564,170,'administra, por internet',BLUE,'center'),lab(1440,420,190,'entrega el video',BLUE,'center'),lab(1440,564,190,'pide el correo',BLUE,'center'),lab(1888,512,120,'manda el enlace'),
 lab(968,712,120,'elige la ruta',G),lab(1232,712,120,'graba y descarga',G),lab(724,820,96,'lo corta','#7a1f16','center'),lab(1100,344,110,'solo un acuerdo',MUTED)]
page('C4_Contexto.dc.html','Nivel 1 · Contexto',2176,960,'\n'.join(b))

# nivel 3: componentes del edge
n=0
b=[zone(320,184,1440,744,'#f8fafc','2px solid #0e7c86',16)]
b+=[A('De la tablet a server',[(240,320),(863,320)],MUTED),A('De server a session',[(1024,376),(1024,447)],TEAL),A('De session a camera',[(864,492),(641,492)],TEAL),A('De session a robot',[(864,596),(641,596)],TEAL),
 A('De camera a la GoPro',[(352,492),(241,492)],TEAL),A('De robot al brazo',[(352,596),(241,596)],TEAL),A('De session al disco',[(1024,640),(1024,711)],TEAL),
 A('Del disco a uploader',[(1184,768),(1304,768),(1304,320),(1423,320)],TEAL),A('De uploader a render, solo sin internet',[(1576,376),(1576,447)],TEAL,True),
 A('De uploader a la nube',[(1728,320),(1935,320)]),A('De monitor a la nube',[(1728,768),(1935,768)]),A('De monitor a robot, lee el estado',[(1576,824),(1576,880),(496,880),(496,641)],TEAL)]
b+=[card(64,264,176,112,'Tablet','[Navegador]','pantalla del operador',**HW),card(64,448,176,88,'GoPro HERO10','','graba',**HW),card(64,552,176,88,'Brazo FR10','','ejecuta la ruta',**HW),
 card(1936,264,176,560,'Nube','[API, S3 e IoT Core]','recibe crudos, tomas, registros y la señal de vida',icon('aws',36)),
 card(864,264,320,112,'server/','[HTTP y HTML]','pantallas del operador y Studio, QR y respaldo<br>'+FALTA,**ED),
 card(864,448,320,192,'session/','[Máquina de estados · D37]','una toma a la vez y un solo candado<br><b style="color: #0b6670">nada se mueve sin confirmar que graba</b><br>'+HECHO+'<br>falta descargar el clip y recordar los ID',bd='2px solid #0e7c86'),
 card(352,448,288,88,'camera/','[Open GoPro]','graba, confirma y descarga<br>'+HECHO,**ED),card(352,552,288,88,'robot/','[SDK FAIRINO]','corre un Lua y verifica que terminó<br>'+BORR,**ED),
 card(864,712,320,112,'Disco local','[Carpeta por toma + cola]','clips, estados y correos, hasta vencer el plazo<br>'+FALTA,**ED),
 card(1424,264,304,112,'uploader/','[Cola con reintentos]','todo lo que va a internet pasa por aquí<br>'+FALTA,**ED),
 card(1424,448,304,112,'render/','[ffmpeg]','el mismo código irá en Lambda<br>'+HECHO+' falta logo y música',**ED),
 card(1424,712,304,112,'monitor/','[Vigilante]','internet, robot, cámara, disco y cola<br>'+FALTA+' solo existe el del robot',**ED)]
b+=cab('Nivel 3 · Componentes del edge','Qué hay dentro de la computadora del evento y en qué está cada pieza. app.py, que las une, también falta. Las flechas verdes no necesitan internet.')
b+=[cap(344,200,'Edge · Python','#0b6670'),lab(560,292,160,'wifi del evento',MUTED,'center'),lab(1036,404,120,'1 · pide la toma',G),lab(656,452,192,'2 · graba<br>5 · descarga el clip',G,'center'),lab(656,568,192,'3 · mueve',G,'center'),
 lab(256,464,80,'USB',G,'center'),lab(256,568,80,'cable',G,'center'),lab(1036,668,170,'6 · guarda clip y estado',G),lab(1316,536,96,'7 · crudo',G),lab(1588,404,130,'solo sin internet',G),lab(1764,292,168,'8 · sube',BLUE,'center'),lab(1764,740,168,'señal y registros',BLUE,'center'),lab(700,892,360,'lee el estado por la misma conexión, sin abrir otra',G)]
page('C4_Edge.dc.html','Nivel 3 · Componentes del edge',2176,992,'\n'.join(b))

# contrato
rows=[('Catálogo','El edge lo baja','Evento, logo, rutas, plantillas y música. Antes del evento','Baja lo mismo otra vez'),
('Ruta aprobada','El edge la sube','El Lua, sus parámetros con límites y cómo saber que terminó','Misma versión, no se duplica'),
('Toma nueva','El edge la sube','ID, código del enlace, evento, invitado, ruta y plantilla. Apenas se crea, antes que el video','Actualiza la misma fila'),
('Permiso de subida','El edge lo pide','El ID de la toma. Recibe un permiso temporal para S3','Da otro permiso'),
('Video subido','S3 avisa a Lambda','El archivo crudo','Se renderiza encima'),
('Render listo','Lambda avisa a la API','ID, ubicación, duración y peso, o el error','Actualiza la misma fila'),
('Corregir un correo','El edge o el panel','La toma, el correo nuevo y un ID de reenvío','No manda dos veces'),
('Correo rebotado','Resend avisa a la API','El ID del envío y el motivo','Actualiza la misma fila'),
('Señal de vida','El edge, cada 15 s, por IoT Core','Estado del robot, la cámara, el disco y la cola','La última gana'),
('Registros','El edge, por lotes, por IoT Core','Hora, equipo, ID de la toma y qué pasó. Nunca el correo','Se guardan una vez')]
page('C4_Contrato.dc.html','Contrato entre el edge y la nube',1440,784,hoja('Contrato entre el edge y la nube','Los mensajes que cruzan entre las dos mitades. Es lo único que comparten (D36), así que hay que fijarlo antes de programar la cola y la API. Propuesta, sin código todavía.',[tabla([18,18,40,24],['Mensaje','Quién llama','Qué lleva','Si se repite'],rows,1312)]),CSS)

# recorrido de una toma
rows=[('1. Registro','Operador','—','Lo que tarde el invitado','Igual','Corrige y sigue'),
('2. Go','Operador','<code>requested</code>','Al instante','Igual','Si hay otra toma en curso, se rechaza'),
('3. Cuenta regresiva y cámara','Edge, animada en la tablet','<code>camera_starting</code> → <code>recording_confirmed</code>','5 s (D53); la cámara arranca en 0.4 s (medido)','Igual','Sin confirmación en 5 s, el brazo no se mueve'),
('4. Movimiento','Brazo','<code>moving</code>','Lo que dure la ruta','Igual','Queda <code>failed</code>, o <code>aborted</code> si el operador pulsó Detener (D50). Nada se repite solo'),
('5. Detener la cámara','Edge','<code>finishing</code>','0.5 s (medido)','Igual','Queda <code>failed</code>; el clip sigue en la cámara'),
('6. Descargar el clip y borrarlo de la cámara','Edge','<b>No existe todavía</b>','Sin medir','Igual','Reintenta una vez. Sin copia comprobada, no se borra (D49)'),
('7. Listo para otra toma','Edge','Hoy espera al render','—','Igual','—'),
('8. Subir el crudo','Edge','Cola de subida','De 20 a 40 s con 10 a 20 Mbps, clip de 4 s','Se queda en cola','Reintenta. Al primer minuto mide si alcanza; si no, renderiza aquí (D51)'),
('9. Render','Lambda','<code>render_status</code>','De 45 a 65 s (estimado)','Lo hace el edge','Dos fallos: avisa por correo'),
('10. Correo','Web y Resend','<code>email_deliveries</code>','Segundos (sin medir)','Sale cuando vuelve internet','Si rebota, el operador lo corrige'),
('11. Ver y descargar','Invitado','—','Unos 2 minutos después del Go','QR local por el wifi del evento','La página dice que aún se prepara')]
page('C4_Toma.dc.html','Recorrido de una toma, paso a paso',2176,828,hoja('Recorrido de una toma, paso a paso','El mismo recorrido con y sin internet. Los pasos 1 a 7 nunca dependen de la nube (regla 3).',[tabla([15,10,20,20,17,18],['Paso','Quién','Estado en el código','Cuánto tarda','Sin internet','Si falla'],rows,2048)],2176),CSS)

# conexiones y computadora
rows=[('Brazo FR10','Cable de red','192.168.58.2','Una sola conexión a la vez. El cable ocupa un puerto o un adaptador USB',HECHO),
('GoPro HERO10','USB-C','172.2x.1xx.51','La computadora la ve como otra red',HECHO),
('Tablet y celular del invitado','Wifi de nuestro router','La da el router','Funciona aunque no haya internet. Nunca el wifi del salón (D52)',FALTA),
('Internet','El mismo router','La da el router','Nuestro chip o, si el organizador lo ofrece, su internet conectado al router (D52)',FALTA)]
req=['Python 3.11 a 3.13 y ffmpeg. En Mac ya funciona; en otro sistema hay que probar el SDK del robot.','Un puerto de red o un adaptador para el brazo, un USB-C para la cámara y wifi u otro puerto para el router.','Disco para el evento: unos 50 MB por toma de 4 s, más el respaldo.','Que renderice un clip de respaldo en un tiempo aceptable.','Que mantenga robot, cámara e internet conectados a la vez durante horas.']
amb=[('Desarrollo','Tu laptop, con robot y cámara falsos o reales','Amplify gratis, encendido solo en pruebas','Datos de prueba'),('Evento','La computadora elegida, preparada y probada antes','Amplify de pago','Datos reales, con plazo (D47)')]
li=''.join(f'<li>{x}</li>' for x in req)
page('C4_Red.dc.html','Despliegue: conexiones y computadora',1440,900,hoja('Despliegue: conexiones y computadora','Qué se conecta a la computadora del evento y qué tiene que cumplir. Puede ser cualquiera que pase la prueba (D41): hoy es la laptop.',[tabla([22,16,16,34,12],['Qué se conecta','Cómo','Dirección','Detalle','Estado'],rows,1312),
 seccion('Qué debe cumplir la computadora',f'<ul style="margin: 0; padding: 0 0 0 20px; font-size: 15px; line-height: 25px">{li}</ul>'),seccion('Dos ambientes separados',tabla([16,34,28,22],['Ambiente','En el local','En AWS','Datos'],amb,1312))]),CSS)

# pantallas
def col(t,s,xs): return f'<section style="flex: 1 1 0; box-sizing: border-box; padding: 20px; background: #ffffff; border: 1px solid #c5d0da; border-radius: 12px; font-size: 15px; line-height: 21px"><h2 style="{H2}">{t}</h2><p style="margin: 4px 0 16px; color: {MUTED}">{s}</p><ul style="margin: 0; padding: 0; list-style: none; display: flex; flex-direction: column; gap: 14px">'+''.join(f'<li><span style="display: flex; justify-content: space-between; gap: 8px"><b>{a}</b>{c}</span><span style="color: {MUTED}">{d}</span></li>' for a,d,c in xs)+'</ul></section>'
DIS=chip('Diseñada'); SIN=chip('Sin diseñar','#7a1f16','#fdecea','#f0b8b2')
cols=[col('Operador','Tablet o computadora, servida por el edge. Funciona sin internet.',[('Acceso','PIN, también sin internet',DIS),('Inicio','elegir evento y ver si todo está listo: robot, cámara, internet, disco',DIS),('Registrar invitado','correo, ruta y plantilla',DIS),('Toma','Go, cuenta regresiva de 5 s, Detener, estado y fallo explicado',DIS),('Resultado','QR y pasar al siguiente',DIS),('Tomas del evento','corregir correo, reenviar y subidas pendientes',DIS)]),
 col('Studio','Tablet o laptop junto al robot. Solo la empresa.',[('Cámara','ajustes y vista previa',DIS),('Brazo','mover y guardar puntos',DIS),('Ruta','puntos y objetivo',DIS),('Toma de prueba','probar y aprobar',DIS),('Mis rutas','lista, versiones y cargar al robot',SIN)]),
 col('Invitado','Celular, por internet. Sin cuenta ni contraseña.',[('Correo','un botón que abre su video',DIS),('Video listo','ver, descargar y compartir',DIS),('Preparando','se actualiza sola hasta que esté',DIS),('No disponible','el enlace venció o no existe',DIS),('Encuentra tu video','pide el enlace con su correo',DIS),('Respaldo local','lo mismo, por el wifi del evento',DIS)]),
 col('Panel','Computadora o celular, por internet. Solo la empresa, con correo y contraseña.',[('Acceso','correo y contraseña',DIS),('Eventos','lista y evento nuevo; la fecha es solo una guía',DIS),('Evento','estilo del video, movimientos, tomas y datos',DIS),('Movimientos','ver y activar, sin mover el brazo',DIS),('Equipos','estado en vivo, registros y PIN del operador',DIS)])]
page('C4_Pantallas.dc.html','Mapa de pantallas',2176,712,hoja('Mapa de pantallas','Las cuatro interfaces y qué hay diseñado. Las del operador, el invitado y el panel están en la página Pantallas del evento. Falta una del Studio.',['<div style="display: flex; gap: 20px; align-items: stretch">'+''.join(cols)+'</div>'],2176),CSS)

# lo que no cuadra
def dec(d): return chip('Decidido · '+d)
rows=[('Detener una toma','Solo existe el paro de emergencia','Botón en la tablet que corta el programa del robot',dec('D50')),
('Cuenta regresiva','Nadie la lleva','5 segundos animados en la tablet, contados por el edge',dec('D53')),
('Tarjeta de la GoPro','Nada borra los clips','Borrar cada clip cuando su copia está comprobada',dec('D49')),
('Internet lento','El respaldo solo se activa si no hay internet','Medir la subida en el primer minuto y decidir',dec('D51')),
('Red del evento','No hay router ni direcciones definidas','Elegir el router y dejarlo configurado',dec('D52')),
('Dirección del correo','El dominio ya está listo en Resend; falta la dirección','Elegirla y mandar las respuestas al Gmail',dec('D48')),
('Peso del video final','El final (62 MB) pesa más que el crudo (49 MB)','Poner el tope de 15 MB: sin él, renderizar en el local no ayuda con internet lento (C5)',CONS),
('Guardar una ruta','La tabla no tiene límites, variables ni señal de fin, y el robot los exige','Agregar esos datos a la ruta',CONS),
('Encuadre 9:16','Va por ruta, pero no hay dónde guardarlo','Agregarlo a la ruta',CONS),
('QR antes de tiempo','El invitado puede abrirlo antes de que la nube conozca la toma','Registrar la toma antes que el video, y mostrar «preparando»',CONS),
('Aviso de equipo desconectado','Nadie lo revisa','IoT Core lo detecta, espera 1 minuto y avisa por correo',dec('D58')),
('App instalable (PWA)','Necesita HTTPS, y la red local no lo tiene','Quitarla: un acceso directo en la tablet basta',CONS),
('De la cámara al render','Nada descarga el clip','Agregar ese paso a la toma',CONS),
('Siguiente toma','Hoy espera a que termine el render (C6)','Liberar al terminar la descarga',CONS),
('Reinicio','Los ID de las tomas solo están en memoria (C10)','Guardarlos en el disco',CONS)]
page('C4_Pendientes.dc.html','Lo que falta para que cuadre',1440,1004,hoja('Lo que falta para que cuadre','Diferencias entre el diseño y el código. Ya no queda ninguna por decidir: las marcadas tienen su decisión en Notion y las demás se corrigen al construir.',[tabla([19,32,34,15],['Tema','Cómo está hoy','Qué hay que hacer','Estado'],rows,1312)]),CSS)

# posiciones en el lienzo: dos columnas, una fila por nivel
import json
FILAS=[[('C4_Contexto','Nivel 1 · Contexto'),('C4_Pendientes','Lo que falta para que cuadre')],[('Aws_Arquitectura','Nivel 2 · Arquitectura en AWS'),('Aws_Cambios','Cambios y costos')],
[('C4_Edge','Nivel 3 · Componentes del edge'),('C4_Contrato','Contrato edge y nube')],[('C4_Toma','Recorrido de una toma'),('C4_Red','Conexiones y computadora')],
[('C4_Pantallas','Mapa de pantallas')],[('Aws_Monitoreo','Monitoreo'),('Aws_Vigilancia','Qué se vigila')]]
f=OUT/'canvas.json'; c=json.loads(f.read_text(encoding='utf-8')); y=0
nombres=[n+'.dc.html' for fila in FILAS for n,_ in fila]; c['order']=nombres+[o for o in c['order'] if o not in nombres]
for fila in FILAS:
    alto=0
    for i,(nombre,titulo) in enumerate(fila):
        w,h=map(int,re.search(r'"width":(\d+),"height":(\d+)',(OUT/(nombre+'.dc.html')).read_text(encoding='utf-8')).groups())
        c['boards'][nombre+'.dc.html']={'x':i*2256,'y':y,'w':w,'h':h,'title':titulo,'page':'page-aws'}; alto=max(alto,h)
    y+=alto+120
f.write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf-8')
