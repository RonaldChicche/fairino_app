"""Escribe project/tokens.json y project/tokens.css, y verifica el contraste de cada par de texto."""
import json, re, sys
from pathlib import Path
P=Path(__file__).parent.parent/'project'
T=lambda n,d,l,u:{"name":n,"value":{"dark":d,"light":l},"usage":u}
color=[
T("bg","#10141a","#f8f9f5","Fondo de toda pantalla. Oscuro por defecto; el claro es para eventos de día al aire libre."),
T("bg-2","#0a0e14","#eef0e8","Fondo hundido: detrás de un video, barra superior del operador."),
T("surface","#181c22","#ffffff","Paneles y listas sobre bg."),
T("surface-2","#1c2026","#f1f3ec","Campos de texto y tarjetas de opción."),
T("surface-3","#262a31","#e6e9df","Relleno de controles apagados y pistas sin recorrer."),
T("ink","#dfe2eb","#14171c","Texto principal sobre bg, bg-2, surface, surface-2 y surface-3."),
T("muted","#9aa1ac","#555a52","Texto secundario sobre bg, bg-2, surface, surface-2 y surface-3."),
T("line","rgba(255,255,255,.08)","rgba(16,24,8,.12)","Separadores y bordes decorativos."),
T("line-strong","#7b838f","#7a7f73","Borde de campos, opciones y botones secundarios. Llega a 3:1 sobre surface-2."),
T("focus","#ffffff","#10141a","Anillo de foco sólido de 3px, sobre cualquier fondo del tema."),
T("lime","#aad900","#aad900","Color de Datzon. Aquí significa LISTO o ADELANTE: campo completo, botón principal, estado bueno. Nunca como texto sobre claro."),
T("lime-2","#c5f632","#c5f632","Solo el hover de lo que ya es lime."),
T("lime-dim","rgba(170,217,0,.14)","rgba(95,125,0,.12)","Fondo de una opción elegida y halo de foco de un campo."),
T("sky","#6cc7ff","#6cc7ff","Luz de evento. Significa ESPERA: preparando, subiendo, sin internet. Campo completo o marca de estado."),
T("coral","#ff6b57","#ff6b57","Luz de evento. Significa EN VIVO o ALTO: grabando, Detener, fallo. Campo completo, botón de detener o marca de estado."),
T("on-color","#10141a","#10141a","Tinta sobre lime, lime-2, sky y coral. Nunca texto blanco sobre esos tres."),
T("lime-text","#aad900","#4f6900","Palabra o dato en verde sobre bg y surface. En claro es un verde profundo."),
T("sky-text","#6cc7ff","#0b6296","Texto de espera sobre bg y surface."),
T("coral-text","#ff8a7a","#b0301c","Texto de error sobre bg, surface y surface-2."),
T("plate","#ffffff","#ffffff","Placa blanca detrás del logo del negocio y del QR, en los dos temas."),
]
S=lambda n,fs,lh,w,u,**k:{"name":n,"fontSize":fs,"lineHeight":lh,"fontWeight":w,"usage":u,**k}
tokens={"name":"Datzon Eventos","version":1,
"color":{"themes":[{"id":"dark","name":"Noche"},{"id":"light","name":"Día"}],"tokens":color},
"type":{"fonts":[{"family":"Michroma","file":"fonts/michroma-400.woff2","weight":"400"},{"family":"Geist","file":"fonts/geist-variable.woff2","weight":"100 900"},{"family":"JetBrains Mono","file":"fonts/jetbrains-mono-variable.woff2","weight":"100 900"}],
"families":{"display":"\"Michroma\", sans-serif","sans":"\"Geist\", system-ui, sans-serif","mono":"\"JetBrains Mono\", monospace"},
"groups":[
{"name":"Momentos","family":"display","styles":[
 S("count","240px",1,400,"El número de la cuenta regresiva. Nada más.",sample="5"),
 S("shout","56px",1.1,400,"Una exclamación de una o dos palabras por pantalla, en mayúsculas.",sample="¡ACCIÓN!"),
 S("shout-sm","32px",1.15,400,"La misma exclamación en el celular.",sample="¡LISTO!")]},
{"name":"Lectura","family":"sans","styles":[
 S("title","40px",1.1,700,"Título de una pantalla del operador, en minúsculas normales.",letterSpacing="-0.025em",sample="¿A quién grabamos?"),
 S("title-sm","30px",1.15,700,"Título de una pantalla del celular.",letterSpacing="-0.02em",sample="Tu video está listo"),
 S("heading","22px",1.25,600,"Título de un panel o de una opción.",letterSpacing="-0.01em",sample="Vuelta completa"),
 S("body-lg","20px",1.45,400,"Texto que se lee de pie, con la tablet en la mano.",sample="Cuando estén en su marca, toca GO."),
 S("body","17px",1.5,400,"Texto normal. Es el tamaño mínimo de una frase.",sample="También te llegará por correo."),
 S("action","20px",1.2,600,"Texto de todos los botones.",sample="Siguiente invitado"),
 S("label","16px",1.3,600,"Etiqueta de un campo o de un estado.",sample="Correo del invitado")]},
{"name":"Datos","family":"mono","styles":[
 S("data","15px",1.4,600,"Horas, porcentajes, códigos y tiempos. Nunca una frase.",sample="21:47   82 %   4.0 s")]}]},
"spacing":{"tokens":[{"name":f"space-{n}","value":f"{n}px","usage":u} for n,u in [(4,"Entre icono y texto pegado."),(8,"Dentro de un grupo pequeño."),(12,"Entre opciones de una lista."),(16,"Relleno de una opción; margen lateral del celular."),(24,"Relleno de un panel; entre un título y su contenido."),(32,"Margen de la pantalla del operador."),(48,"Entre bloques distintos."),(64,"Aire alrededor de un momento.")]]+
 [{"name":"touch","value":"56px","usage":"Alto mínimo de todo lo que se toca."},{"name":"touch-lg","value":"88px","usage":"Alto de la acción principal de la pantalla y de Detener."}]},
"radius":{"tokens":[{"name":"r-sm","value":"4px","usage":"La esquina viva del corte Datzon, y los campos."},{"name":"r-md","value":"20px","usage":"La esquina redonda del corte en botones y opciones."},{"name":"r-lg","value":"40px","usage":"La esquina redonda del corte en paneles, video y QR."},{"name":"r-xl","value":"96px","usage":"La esquina redonda del botón GO."}]},
"timing":{"note":"Una sola curva y tres duraciones.","tokens":[{"name":"ease","value":"cubic-bezier(.2,.7,.2,1)","usage":"La única curva, la misma de la web de Datzon. Sin rebotes."},{"name":"t-tap","value":"140ms","usage":"Respuesta al toque."},{"name":"t-move","value":"420ms","usage":"Cambio de color de la pantalla y entrada de contenido."},{"name":"t-party","value":"1100ms","usage":"El festejo del resultado, una sola vez."}]}}
(P/'tokens.json').write_text(json.dumps(tokens,ensure_ascii=False,indent=1))
o=["/* Datzon Eventos — generated from tokens.json */"]
for f in tokens["type"]["fonts"]:
    o.append(f'@font-face {{ font-family: "{f["family"]}"; src: url("{f["file"]}") format("woff2"); font-weight: {f["weight"]}; font-style: normal; font-display: swap; }}')
o.append(':root, [data-theme="dark"] {'); o+= [f'  --{c["name"]}: {c["value"]["dark"]};' for c in color]; o.append('}')
o.append('[data-theme="light"] {'); o+= [f'  --{c["name"]}: {c["value"]["light"]};' for c in color]; o.append('}')
o.append(':root {')
for fam in ("spacing","radius","timing"): o+=[f'  --{t["name"]}: {t["value"]};' for t in tokens[fam]["tokens"]]
o+=[f'  --font-{k}: {v};' for k,v in tokens["type"]["families"].items()]; o.append('}')
for g in tokens["type"]["groups"]:
    for s in g["styles"]:
        o.append(f'.{s["name"]} {{ font-family: var(--font-{g["family"]}); font-size: {s["fontSize"]}; line-height: {s["lineHeight"]}; font-weight: {s["fontWeight"]};'+(f' letter-spacing: {s["letterSpacing"]};' if "letterSpacing" in s else '')+' }')
(P/'tokens.css').write_text("\n".join(o)+"\n")
def lum(h):
    v=[int(h[i:i+2],16)/255 for i in (1,3,5)]; v=[x/12.92 if x<=.03928 else ((x+.055)/1.055)**2.4 for x in v]; return .2126*v[0]+.7152*v[1]+.0722*v[2]
def cr(a,b):
    a,b=sorted((lum(a),lum(b)),reverse=True); return (a+.05)/(b+.05)
C={c["name"]:c["value"] for c in color}; bad=0
def chk(fg,bgs,m):
    global bad
    for th in("dark","light"):
        for b in bgs:
            r=cr(C[fg][th],C[b][th]); 
            if r<m: bad+=1; print("FALLA",th,fg,"/",b,round(r,2),"<",m)
al=["bg","bg-2","surface","surface-2","surface-3"]
chk("ink",al,4.5); chk("muted",al,4.5); chk("line-strong",["bg","surface","surface-2"],3)
chk("on-color",["lime","lime-2","sky","coral"],4.5); chk("focus",al,3)
chk("lime-text",["bg","bg-2","surface","surface-2"],4.5); chk("sky-text",["bg","bg-2","surface","surface-2"],4.5); chk("coral-text",["bg","bg-2","surface","surface-2"],4.5)
print("fallas de contraste:",bad); [print(n, "tinta encima", round(cr("#10141a",C[n]["dark"]),1)) for n in("lime","sky","coral")]
