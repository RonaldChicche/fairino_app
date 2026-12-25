"""Escribe las pantallas del evento como tableros .dc.html y las ubica en canvas.json.

Uso: python3 -B build_screens.py ../project [versión del sistema de diseño]
"""
import datetime, json, shutil, sys
from pathlib import Path
from screens_lib import page
import screens_operador, screens_invitado, screens_admin

SISTEMA=Path(__file__).resolve().parent.parent.parent/'datzon-eventos/project'
DS='ds/datzon-eventos'
VIVAS={'Operador':(screens_operador.HTML,1280,800),'Invitado':(screens_invitado.HTML,390,844),'Panel':(screens_admin.HTML,1440,900)}
T,V,C,L=(1280,800),(820,1180),(390,844),(1440,900)
# grupo, título, columnas, [(archivo, componente, pantalla, extra, tamaño, título)]
GRUPOS=[
('Tablet o computadora del operador, estado por estado',3,[
 ('Op_Acceso','Operador','login','',T,'Acceso del operador'),('Op_Inicio','Operador','inicio','',T,'Elegir evento'),('Op_Registro','Operador','registro','',T,'Registrar invitado'),
 ('Op_Lista','Operador','lista','',T,'Listos para grabar'),('Op_Cuenta','Operador','cuenta','',T,'Cuenta regresiva'),('Op_Accion','Operador','accion','',T,'El brazo se mueve'),
 ('Op_Guardando','Operador','guardando','',T,'Guardando el clip'),('Op_Resultado','Operador','resultado','',T,'Resultado y QR'),('Op_Tomas','Operador','tomas','escenario="sin internet"',T,'Tomas del evento, sin internet'),
 ('Op_Corregir','Operador','corregir','',T,'Corregir correo y reenviar'),('Op_Fallo','Operador','fallo','',T,'La cámara no confirmó'),('Op_Detenida','Operador','detenida','',T,'Toma detenida')]),
('El operador en otros tamaños',6,[
 ('Op_V_Registro','Operador','registro','',V,'Tablet vertical · registro'),('Op_V_Lista','Operador','lista','tema="día"',V,'Tablet vertical · tema Día'),('Op_V_Cuenta','Operador','cuenta','',V,'Tablet vertical · cuenta'),
 ('Op_C_Registro','Operador','registro','',C,'Celular · registro'),('Op_C_Cuenta','Operador','cuenta','',C,'Celular · cuenta'),('Op_C_Tomas','Operador','tomas','',C,'Celular · tomas')]),
('Celular del invitado',7,[
 ('Inv_Preparando','Invitado','preparando','',C,'Preparando'),('Inv_Listo','Invitado','listo','',C,'Video listo'),('Inv_Buscar','Invitado','buscar','',C,'Encuentra tu video'),('Inv_Revisa','Invitado','revisa','',C,'Enlace enviado'),
 ('Inv_Respaldo','Invitado','respaldo','',C,'Respaldo por el wifi del evento'),('Inv_NoDisponible','Invitado','nodisponible','',C,'No disponible'),('Inv_PC','Invitado','listo','',T,'Video listo, en computadora')]),
('Panel de administración',3,[
 ('Pan_Acceso','Panel','login','',L,'Acceso del panel'),('Pan_Eventos','Panel','eventos','',L,'Eventos'),('Pan_Nuevo','Panel','nuevo','',L,'Nuevo evento'),
 ('Pan_Estilo','Panel','evento/Estilo','zona="{{ true }}"',(1440,1280),'Evento · estilo del video'),('Pan_EvMovs','Panel','evento/Movimientos','',L,'Evento · movimientos'),('Pan_EvTomas','Panel','evento/Tomas','',L,'Evento · tomas'),
 ('Pan_EvDatos','Panel','evento/Datos','',(1440,1060),'Evento · datos'),('Pan_Movimientos','Panel','movimientos','',L,'Movimientos'),('Pan_Equipos','Panel','equipos','',L,'Equipos'),
 ('Pan_C_Eventos','Panel','eventos','',C,'Celular · eventos'),('Pan_C_Estilo','Panel','evento/Estilo','',C,'Celular · estilo')]),
]
def estatico(comp,pant,extra,w,h,titulo):
    return page(titulo,w,h,f'<div style="width:{w}px;height:{h}px;overflow:hidden"><dc-import name="{comp}" pantalla="{pant}" alto="{h}px" quieta="{{{{ true }}}}" {extra} hint-size="{w}px,{h}px"></dc-import></div>',{},'class Component extends DCLogic {\n  renderVals() { return {}; }\n}')
def main(out,version):
    for k,(html,w,h) in VIVAS.items(): (out/f'{k}.dc.html').write_text(html,encoding='utf-8')
    for f in ['tokens.json','tokens.css','components/bundle.css',*(f'fonts/{x.name}' for x in (SISTEMA/'fonts').glob('*.woff2'))]:
        t=out/DS/f; t.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(SISTEMA/f,t)
    p=out/'canvas.json'; c=json.loads(p.read_text(encoding='utf-8')); pg='page-evento'
    if pg not in [x['id'] for x in c['pages']]: c['pages'].insert(1,{'id':pg,'name':'Pantallas del evento'})
    viejos=[k for k,b in c['boards'].items() if b.get('page')==pg]; previas={k:c['boards'].pop(k) for k in viejos}
    c['notes']={k:n for k,n in c['notes'].items() if not (n.get('page')==pg and k.startswith('titulo-'))}
    mias=[]
    def pon(k,x,y,w,h,t,**e): c['boards'][k+'.dc.html']={'x':x,'y':y,'w':w,'h':h,'title':t,'page':pg,**e}; mias.append(k+'.dc.html')
    def nota(k,y,t): c['notes']['titulo-'+k]={'kind':'title1','x':0,'y':y,'w':240,'maxW':4300,'text':t,'page':pg}
    nota('evento',-280,'Pantallas del evento · dale Play para probarlas'); x=0
    for k,(_,w,h) in VIVAS.items(): pon(k,x,0,w,h,{'Panel':'Panel de administración'}.get(k,k)+', para probar',is_interactive=True,expand='fill'); x+=w+80
    y=900+400
    for g,(titulo,cols,items) in enumerate(GRUPOS):
        nota(f'grupo{g}',y-280,titulo)
        for i in range(0,len(items),cols):
            x=0
            for f,comp,pant,extra,(w,h),t in items[i:i+cols]:
                (out/f'{f}.dc.html').write_text(estatico(comp,pant,extra,w,h,t),encoding='utf-8'); pon(f,x,y,w,h,t); x+=w+80
            y+=max(it[4][1] for it in items[i:i+cols])+120
        y+=280
    c['order']=[o for o in c['order'] if o not in viejos and o not in mias]+mias
    for k in viejos:
        if k not in mias: (out/k).unlink(missing_ok=True); print('quitado',k)
    ds=next((d for d in c['designSystems'] if d['namespace']=='datzon-eventos'),{})
    ds={'title':'Datzon Eventos','namespace':'datzon-eventos','artifact':'https://claude.ai/artifact/LrersEkZ6VgjwJb97Y3c6M','version':version or ds.get('version'),'copiedAt':datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}
    c['designSystems']=[d for d in c['designSystems'] if d['namespace']!='datzon-eventos']+[ds]
    p.write_text(json.dumps(c,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__': main(Path(sys.argv[1]),sys.argv[2] if len(sys.argv)>2 else None)
