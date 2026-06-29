#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Finca Mallorca - Moeblierung im rustikal-traditionellen Stil.
Laedt die leere Huelle (finca_mallorca.blend), stellt Moebel hinein,
rendert + speichert finca_mallorca_eingerichtet.blend + Export.
Aufruf: blender --background finca_mallorca.blend --python finca_furnish.py
        (oder ohne .blend -> oeffnet sie selbst)
"""
import bpy, bmesh, math, os
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND = os.path.join(HERE, "finca_mallorca.blend")
REND  = os.path.join(HERE, "renders")
EXP   = os.path.join(HERE, "export", "eingerichtet")
os.makedirs(EXP, exist_ok=True)

# Huelle laden, falls nicht schon offen
if not bpy.data.filepath or "finca_mallorca.blend" not in bpy.data.filepath:
    bpy.ops.wm.open_mainfile(filepath=BLEND)
scene = bpy.context.scene
COLL = scene.collection

ZE = 0.0     # EG-Boden
ZO = 3.0     # OG-Boden

# ---------------------------------------------------------------- Materialien
def mat(name, rgb, rough=0.8, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m

WOOD_D = mat("f_HolzDunkel", (0.24, 0.15, 0.085), 0.55)   # dunkles Massivholz
WOOD_M = mat("f_HolzMittel", (0.45, 0.30, 0.17), 0.6)
TERRA  = mat("f_Terrakotta", (0.64, 0.34, 0.21), 0.65)    # Terrakotta-Boden
STONE  = mat("f_Naturstein", (0.56, 0.50, 0.42), 0.9)
LINEN  = mat("f_Leinen",     (0.86, 0.81, 0.71), 0.9)     # Bett/Polster creme
LIN_D  = mat("f_LeinenWarm", (0.74, 0.64, 0.50), 0.9)     # Decke/Kissen erdig
LEATH  = mat("f_LederCognac",(0.46, 0.27, 0.15), 0.45)
IRON   = mat("f_Schmiedeeisen",(0.10,0.09,0.085), 0.4, 0.7)
RUG    = mat("f_Teppich",    (0.66, 0.46, 0.34), 0.95)
RUG2   = mat("f_TeppichHell",(0.80, 0.72, 0.58), 0.95)
GREEN  = mat("f_Pflanze",    (0.24, 0.40, 0.20), 0.9)
OLIVE  = mat("f_Olive",      (0.40, 0.44, 0.30), 0.9)
CERAM  = mat("f_Keramik",    (0.90, 0.89, 0.85), 0.3)
POT    = mat("f_Tontopf",    (0.60, 0.36, 0.24), 0.8)
WHITE  = mat("f_Sanitaer",   (0.93, 0.93, 0.92), 0.25)
GLASS  = mat("f_Glas",       (0.85, 0.90, 0.92), 0.05)
try: GLASS.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.9
except: pass

# ---------------------------------------------------------------- Geometrie
def bx(n, x0,x1,y0,y1,z0,z1, m):
    x0,x1=sorted((x0,x1)); y0,y1=sorted((y0,y1)); z0,z1=sorted((z0,z1))
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1.0)
    for v in bm.verts:
        v.co.x=x0+(v.co.x+0.5)*(x1-x0); v.co.y=y0+(v.co.y+0.5)*(y1-y0); v.co.z=z0+(v.co.z+0.5)*(z1-z0)
    me=bpy.data.meshes.new(n); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(n,me); COLL.objects.link(o); o.data.materials.append(m); return o

def cyl(n, x,y,z0,z1,r, m, seg=18):
    bm=bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=1.0)
    for v in bm.verts:
        v.co.x+=0; v.co.z=(v.co.z+0.5)*(z1-z0)+z0; v.co.x=v.co.x+x; v.co.y=v.co.y+y
    me=bpy.data.meshes.new(n); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(n,me); COLL.objects.link(o); o.data.materials.append(m); return o

def sphere(n, x,y,z,r, m, flat=1.0):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
    for v in bm.verts: v.co.z*=flat; v.co+=Vector((x,y,z))
    me=bpy.data.meshes.new(n); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(n,me); COLL.objects.link(o); o.data.materials.append(m); return o

# ---------------------------------------------------------------- Moebel
def rug(cx,cy,fz,w,l,m=RUG):
    bx("Teppich", cx-w/2,cx+w/2, cy-l/2,cy+l/2, fz+0.005,fz+0.02, m)

def table(cx,cy,fz,w,l,h=0.75,m=WOOD_D):
    bx("Tisch_Platte", cx-w/2,cx+w/2, cy-l/2,cy+l/2, fz+h-0.06,fz+h, m)
    for sx in (cx-w/2+0.10, cx+w/2-0.10):
        for sy in (cy-l/2+0.10, cy+l/2-0.10):
            bx("Bein", sx-0.05,sx+0.05, sy-0.05,sy+0.05, fz,fz+h-0.06, m)

def chair(cx,cy,fz,face=0,m=WOOD_D,seat=LIN_D):
    sh=0.46
    bx("Stuhl_sitz", cx-0.22,cx+0.22, cy-0.22,cy+0.22, fz+sh-0.05,fz+sh, seat)
    for sx in (cx-0.18,cx+0.18):
        for sy in (cy-0.18,cy+0.18):
            bx("Stuhl_bein", sx-0.025,sx+0.025, sy-0.025,sy+0.025, fz,fz+sh-0.05, m)
    # Lehne hinten (Richtung face: 0=+Y hinten,1=-Y,2=+X,3=-X)
    if face==0: bx("Stuhl_lehne", cx-0.22,cx+0.22, cy+0.17,cy+0.22, fz+sh,fz+sh+0.45, m)
    elif face==1: bx("Stuhl_lehne", cx-0.22,cx+0.22, cy-0.22,cy-0.17, fz+sh,fz+sh+0.45, m)
    elif face==2: bx("Stuhl_lehne", cx+0.17,cx+0.22, cy-0.22,cy+0.22, fz+sh,fz+sh+0.45, m)
    else: bx("Stuhl_lehne", cx-0.22,cx-0.17, cy-0.22,cy+0.22, fz+sh,fz+sh+0.45, m)

def dining(cx,cy,fz,seats_x=3,seats_y=2):
    w,l=1.0,2.0
    rug(cx,cy,fz,w+1.6,l+1.0,RUG2)
    table(cx,cy,fz,w,l,0.76,WOOD_D)
    for i in range(seats_x):
        x=cx-l*0.0+ (cx- (w/2) ) # placeholder
    # Stuehle an Laengsseiten (entlang Y), je seats_y? -> entlang l (Y)
    ys=[cy-0.6,cy,cy+0.6]
    for y in ys:
        chair(cx-w/2-0.30, y, fz, face=3)
        chair(cx+w/2+0.30, y, fz, face=2)
    chair(cx, cy-l/2-0.30, fz, face=1)
    chair(cx, cy+l/2+0.30, fz, face=0)

def sofa(cx,cy,fz,w=2.2,d=0.95,back='N',m=LIN_D):
    bx("Sofa_sitz", cx-w/2,cx+w/2, cy-d/2,cy+d/2, fz,fz+0.45, m)
    bx("Sofa_kissen", cx-w/2+0.05,cx+w/2-0.05, cy-d/2+0.05,cy+d/2, fz+0.45,fz+0.60, LINEN)
    if back=='N':
        bx("Sofa_lehne", cx-w/2,cx+w/2, cy+d/2-0.12,cy+d/2, fz,fz+0.85, m)
        bx("Sofa_arm_l", cx-w/2,cx-w/2+0.12, cy-d/2,cy+d/2, fz,fz+0.62, m)
        bx("Sofa_arm_r", cx+w/2-0.12,cx+w/2, cy-d/2,cy+d/2, fz,fz+0.62, m)
    elif back=='S':
        bx("Sofa_lehne", cx-w/2,cx+w/2, cy-d/2,cy-d/2+0.12, fz,fz+0.85, m)
        bx("Sofa_arm_l", cx-w/2,cx-w/2+0.12, cy-d/2,cy+d/2, fz,fz+0.62, m)
        bx("Sofa_arm_r", cx+w/2-0.12,cx+w/2, cy-d/2,cy+d/2, fz,fz+0.62, m)

def armchair(cx,cy,fz,m=LEATH):
    bx("Sessel", cx-0.45,cx+0.45, cy-0.45,cy+0.45, fz,fz+0.45, m)
    bx("Sessel_lehne", cx-0.45,cx+0.45, cy+0.33,cy+0.45, fz,fz+0.80, m)
    bx("Sessel_arm_l", cx-0.45,cx-0.35, cy-0.45,cy+0.45, fz,fz+0.58, m)
    bx("Sessel_arm_r", cx+0.35,cx+0.45, cy-0.45,cy+0.45, fz,fz+0.58, m)

def bed(cx,cy,fz,w=1.6,l=2.0,head='N'):
    bx("Bett_rahmen", cx-w/2,cx+w/2, cy-l/2,cy+l/2, fz,fz+0.30, WOOD_D)
    bx("Matratze", cx-w/2+0.05,cx+w/2-0.05, cy-l/2+0.05,cy+l/2-0.05, fz+0.30,fz+0.50, LINEN)
    bx("Decke", cx-w/2+0.05,cx+w/2-0.05, cy-l/2+0.05,cy+l/2*0.2, fz+0.50,fz+0.56, LIN_D)
    if head=='N':
        bx("Kopfteil", cx-w/2,cx+w/2, cy+l/2-0.06,cy+l/2+0.04, fz,fz+1.05, WOOD_D)
        for dx in (-w/4,w/4): bx("Kissen", cx+dx-0.28,cx+dx+0.28, cy+l/2-0.45,cy+l/2-0.10, fz+0.50,fz+0.66, LINEN)
    else:
        bx("Kopfteil", cx-w/2,cx+w/2, cy-l/2-0.04,cy-l/2+0.06, fz,fz+1.05, WOOD_D)
        for dx in (-w/4,w/4): bx("Kissen", cx+dx-0.28,cx+dx+0.28, cy-l/2+0.10,cy-l/2+0.45, fz+0.50,fz+0.66, LINEN)

def nightstand(cx,cy,fz):
    bx("Nachttisch", cx-0.22,cx+0.22, cy-0.20,cy+0.20, fz,fz+0.50, WOOD_D)

def wardrobe(cx,cy,fz,w=1.6,d=0.6,h=2.1,axis='x'):
    if axis=='x': bx("Schrank", cx-w/2,cx+w/2, cy-d/2,cy+d/2, fz,fz+h, WOOD_D)
    else: bx("Schrank", cx-d/2,cx+d/2, cy-w/2,cy+w/2, fz,fz+h, WOOD_D)

def sideboard(cx,cy,fz,w=1.8,d=0.45,axis='x'):
    if axis=='x': bx("Sideboard", cx-w/2,cx+w/2, cy-d/2,cy+d/2, fz,fz+0.85, WOOD_D)
    else: bx("Sideboard", cx-d/2,cx+d/2, cy-w/2,cy+w/2, fz,fz+0.85, WOOD_D)

def coffeetable(cx,cy,fz,w=1.2,l=0.7):
    bx("Couchtisch", cx-w/2,cx+w/2, cy-l/2,cy+l/2, fz+0.34,fz+0.42, WOOD_D)
    for sx in (cx-w/2+0.08,cx+w/2-0.08):
        for sy in (cy-l/2+0.08,cy+l/2-0.08):
            bx("ct_bein", sx-0.04,sx+0.04, sy-0.04,sy+0.04, fz,fz+0.34, WOOD_D)

def fireplace(cx,cy,fz,wall='S'):
    # Naturstein-Kamin an Wand (S=Brennraum oeffnet nach +Y in den Raum)
    bx("Kamin_korpus", cx-0.9,cx+0.9, cy-0.5,cy+0.2, fz,fz+1.2, STONE)
    bx("Kamin_haube", cx-0.55,cx+0.55, cy-0.4,cy+0.1, fz+1.2,fz+2.4, STONE)
    bx("Kamin_feuer", cx-0.45,cx+0.45, cy-0.30,cy+0.05, fz+0.25,fz+0.85, WOOD_D)
    bx("Kamin_sims", cx-0.95,cx+0.95, cy-0.55,cy+0.25, fz+1.15,fz+1.28, WOOD_D)

def kitchen_run(x0,x1,ywall,depth,fz, face='S'):
    # Unterschrank-Zeile entlang X an Wand bei y=ywall; face S=oeffnet nach -Y
    yy0,yy1 = (ywall-depth,ywall) if face=='N' else (ywall,ywall+depth)
    bx("Kueche_unter", x0,x1, yy0,yy1, fz,fz+0.88, WOOD_M)
    bx("Kueche_platte", x0-0.02,x1+0.02, yy0-0.02,yy1+0.02, fz+0.88,fz+0.92, STONE)
    bx("Kueche_ober", x0,x1, (yy0 if face=='N' else yy1-0.35),(yy0+0.35 if face=='N' else yy1), fz+1.45,fz+2.05, WOOD_M)
    # Spuele-Andeutung
    bx("Spuele", (x0+x1)/2-0.3,(x0+x1)/2+0.3, (yy0+yy1)/2-0.22,(yy0+yy1)/2+0.22, fz+0.90,fz+0.94, WHITE)

def island(cx,cy,fz,w=2.0,d=1.0):
    bx("Insel", cx-w/2,cx+w/2, cy-d/2,cy+d/2, fz,fz+0.88, WOOD_D)
    bx("Insel_platte", cx-w/2-0.05,cx+w/2+0.05, cy-d/2-0.05,cy+d/2+0.05, fz+0.88,fz+0.94, STONE)
    for dx in (-w/3,0,w/3):  # Barhocker
        cyl("Hocker", cx+dx, cy-d/2-0.45, fz,fz+0.66, 0.17, WOOD_D)

def plant(cx,cy,fz,s=1.0,kind='olive'):
    cyl("Topf", cx,cy, fz,fz+0.45*s, 0.28*s, POT)
    col = OLIVE if kind=='olive' else GREEN
    if kind=='olive':
        cyl("Stamm", cx,cy, fz+0.45*s, fz+1.1*s, 0.05*s, WOOD_M)
        sphere("Krone", cx,cy, fz+1.4*s, 0.55*s, col, 0.9)
    else:
        for k,(dz,r) in enumerate([(0.6,0.45),(1.0,0.35)]):
            sphere("Busch", cx,cy, fz+0.45*s+dz*s, r*s, col)

def vanity(cx,cy,fz,w=1.2,axis='x',wall='S'):
    if axis=='x':
        bx("Waschtisch", cx-w/2,cx+w/2, cy-0.28,cy+0.28, fz,fz+0.85, WOOD_D)
        bx("Becken", cx-0.3,cx+0.3, cy-0.20,cy+0.20, fz+0.85,fz+0.92, WHITE)
        bx("Spiegel", cx-0.5,cx+0.5, (cy+0.27 if wall=='S' else cy-0.27),(cy+0.30 if wall=='S' else cy-0.24), fz+1.1,fz+1.7, GLASS)
    else:
        bx("Waschtisch", cx-0.28,cx+0.28, cy-w/2,cy+w/2, fz,fz+0.85, WOOD_D)
        bx("Becken", cx-0.20,cx+0.20, cy-0.3,cy+0.3, fz+0.85,fz+0.92, WHITE)

def toilet(cx,cy,fz):
    bx("WC", cx-0.20,cx+0.20, cy-0.28,cy+0.28, fz,fz+0.40, WHITE)
    bx("WC_spk", cx-0.20,cx+0.20, cy+0.16,cy+0.30, fz+0.40,fz+0.80, WHITE)

def tub(cx,cy,fz,w=0.85,l=1.7):
    bx("Wanne", cx-w/2,cx+w/2, cy-l/2,cy+l/2, fz,fz+0.55, WHITE)

def lounger(cx,cy,fz,face=0):
    bx("Liege", cx-0.40,cx+0.40, cy-1.0,cy+1.0, fz+0.30,fz+0.42, LINEN)
    for sx in (cx-0.34,cx+0.34):
        for sy in (cy-0.9,cy+0.9): bx("liege_bein", sx-0.04,sx+0.04, sy-0.04,sy+0.04, fz,fz+0.30, WOOD_M)
    bx("Liege_kopf", cx-0.40,cx+0.40, cy+0.6,cy+0.95, fz+0.42,fz+0.75, LINEN)

# ================================================================ EG MOEBLIEREN
# Terrakotta-Boeden im offenen Bereich + Raeumen
bx("Boden_Terra_offen", 0.40,12.35, 0.40,5.55, ZE+0.02,ZE+0.05, TERRA)
bx("Boden_Terra_gast1", 0.40,4.85, 5.70,8.10, ZE+0.02,ZE+0.05, TERRA)

# WOHNEN (SW): Sofa-Ecke + Kamin + Sessel + Sideboard
rug(2.4,2.2,ZE,3.0,2.4,RUG)
sofa(2.4,3.6,ZE, w=2.6,d=0.95, back='N')          # Sofa Rueckseite nach Norden
armchair(0.95,1.4,ZE); armchair(3.9,1.4,ZE)
coffeetable(2.4,2.3,ZE)
fireplace(2.2,0.55,ZE,'S')                         # Kamin an Suedwand
sideboard(4.55,3.0,ZE, w=2.2, axis='y')            # an Trennwand zur Mitte
plant(0.8,4.4,ZE,1.1,'olive'); plant(4.4,0.9,ZE,0.9,'green')

# ESSEN (Mitte-Sued) + KUECHE (Ost)
dining(7.0,2.6,ZE)
kitchen_run(9.6,12.30, 5.45, 0.65, ZE, face='S')   # Zeile an Innenwand Nord der Kueche
kitchen_run(12.30,12.30, 5.45,0.0, ZE, face='S')   # (Platzhalter, ignoriert)
island(10.6,2.8,ZE, w=2.0,d=1.0)
plant(11.9,4.9,ZE,1.0,'olive')

# GAST 1 (NW)
bed(2.4,7.3,ZE, 1.6,2.0, head='N')
nightstand(1.35,7.7,ZE); nightstand(3.45,7.7,ZE)
wardrobe(0.8,6.2,ZE, w=1.4,d=0.55, axis='y')
rug(2.4,6.4,ZE,2.2,1.6,RUG2)

# EINGANG: Konsole + Pflanze
sideboard(8.9,7.9,ZE, w=1.0,d=0.35, axis='x')
plant(9.3,6.0,ZE,1.0,'olive')

# BAD 1 (NO)
vanity(10.2,7.95,ZE, w=1.1, axis='x', wall='N')
toilet(11.9,7.7,ZE); tub(10.4,6.6,ZE)

# VERANDA: Esstisch aussen + Loungesessel + Pflanzen
table(9.8,-1.6,ZE,1.0,1.8,0.75,WOOD_M)
for y in (-1.0,-1.6,-2.2):
    chair(9.0,y,ZE,face=3,m=WOOD_M); chair(10.6,y,ZE,face=2,m=WOOD_M)
plant(7.6,-0.6,ZE,1.2,'olive'); plant(12.2,-2.9,ZE,1.1,'green')

# ================================================================ OG MOEBLIEREN
bx("Boden_Terra_master", 4.55,8.35, 0.40,4.35, ZO+0.02,ZO+0.05, TERRA)
bx("Boden_Terra_gast2", 0.40,3.20, 5.05,8.10, ZO+0.02,ZO+0.05, TERRA)
bx("Boden_Terra_gast3", 8.25,12.35, 5.05,8.10, ZO+0.02,ZO+0.05, TERRA)

# MASTER (S-Mitte): grosses Bett + Nachttische + Bank + Schrank + Teppich
bed(6.4,1.4,ZO, 1.9,2.1, head='S')                 # Kopfteil an Suedwand
nightstand(5.2,1.0,ZO); nightstand(7.6,1.0,ZO)
bx("Bettbank", 5.6,7.2, 2.7,3.1, ZO,ZO+0.45, LEATH)
wardrobe(8.15,3.2,ZO, w=1.8,d=0.55, axis='y')
rug(6.4,2.0,ZO,3.0,2.6,RUG)
plant(4.9,0.9,ZO,1.0,'green')

# BAD 4 (SO master)
tub(11.6,1.4,ZO, 0.85,1.7); vanity(9.4,0.7,ZO, w=1.2, axis='x', wall='S')
toilet(11.9,3.6,ZO)

# GAST 2 (NW)
bed(1.7,7.2,ZO, 1.5,2.0, head='N')
nightstand(0.85,7.6,ZO); nightstand(2.55,7.6,ZO)
wardrobe(2.9,5.6,ZO, w=1.3,d=0.5, axis='x')

# GAST 3 (NE)
bed(10.3,7.2,ZO, 1.5,2.0, head='N')
nightstand(9.45,7.6,ZO); nightstand(11.15,7.6,ZO)
wardrobe(8.7,5.6,ZO, w=1.3,d=0.5, axis='x')

# BAD 2
vanity(3.7,8.0,ZO, w=0.9, axis='x', wall='N'); toilet(4.6,7.7,ZO)

# FLUR: Konsole + Pflanze
sideboard(6.5,4.9,ZO, w=1.4,d=0.35, axis='x'); plant(8.0,4.9,ZO,1.0,'olive')

# TERRASSE (SW, offen): Lounge + Liegen + Pflanzen
sofa(1.6,3.5,ZO, w=2.0,d=0.9, back='N', m=LINEN)
coffeetable(1.6,2.4,ZO)
lounger(3.6,1.6,ZO);
plant(0.9,0.9,ZO,1.3,'olive'); plant(3.9,3.6,ZO,1.1,'green')

# ================================================================ Innenlicht (warm)
def lamp(x,y,z,energy=140):
    l=bpy.data.lights.new("Lampe",'POINT'); l.energy=energy; l.color=(1.0,0.76,0.48)
    l.shadow_soft_size=0.5; l.use_shadow=False   # nur Fuelllicht -> kein Schattenpuffer-Overflow
    o=bpy.data.objects.new("Lampe",l); COLL.objects.link(o); o.location=(x,y,z)
for (x,y,z) in [(2.4,3.0,2.6),(7.0,2.6,2.6),(10.6,2.8,2.6),(2.4,7.0,2.6),   # EG
                (6.4,2.0,5.4),(1.7,6.8,5.4),(10.3,6.8,5.4)]:                 # OG
    lamp(x,y,z)

# ================================================================ Kameras (moebliert)
def camera(name, loc, look, lens=24):
    c=bpy.data.cameras.new(name); c.lens=lens
    o=bpy.data.objects.new(name,c); COLL.objects.link(o); o.location=loc
    d=(Vector(look)-Vector(loc)).normalized(); o.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    return o
fcams={
 "f_wohnen":  camera("F_wohnen",(4.7,4.6,1.65),(1.8,1.4,0.9),22),
 "f_essen":   camera("F_essen",(5.3,4.7,1.7),(9.8,1.6,0.9),20),
 "f_master":  camera("F_master",(5.1,3.95,4.55),(7.3,1.3,3.6),22),
 "f_gast3":   camera("F_gast3",(12.0,5.4,4.7),(9.6,7.4,3.8),20),
 "f_terrasse":camera("F_terrasse",(4.25,0.85,4.55),(1.5,3.7,3.5),24),
 "f_aussen":  camera("F_aussen",(24,-17,13),(7,2,2.4),38),
}

# ================================================================ Render
scene.render.resolution_x=1600; scene.render.resolution_y=1000
# Himmelslicht daempfen -> warme Sonne + Innenlampen dominieren (Rustikal-Look)
if scene.world and scene.world.use_nodes:
    bgn=scene.world.node_tree.nodes.get("Background")
    if bgn: bgn.inputs[1].default_value=0.30
try: scene.view_settings.look='AgX - Punchy'
except Exception as e: print("look",e)
try: scene.view_settings.exposure=-0.55
except: pass
def render(k):
    scene.camera=fcams[k]; scene.render.filepath=os.path.join(REND,f"finca_moebliert_{k}.png")
    bpy.ops.render.render(write_still=True); print("RENDERED", scene.render.filepath)
for k in fcams: render(k)

# Puppenhaus EG moebliert (Dach + komplettes OG inkl. OG-Moebel aus)
def set_hidden(prefixes, hide):
    for o in bpy.data.objects:
        if any(o.name.startswith(p) for p in prefixes): o.hide_render=hide
def hide_above(zthr, hide):
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        try: zmin=min((o.matrix_world @ Vector(c)).z for c in o.bound_box)
        except: continue
        if zmin>zthr: o.hide_render=hide
PRE=["OG_","Dach","sparN","sparS","First","Mittelstuetze","Anbau_Dach","Veranda_Dach"]
cam=bpy.data.cameras.new("dollEG"); cam.type='ORTHO'; cam.ortho_scale=15.5
ob=bpy.data.objects.new("dollEG",cam); COLL.objects.link(ob); ob.location=(5.5,3.2,40); ob.rotation_euler=(0,0,0)
scene.camera=ob
set_hidden(PRE, True); hide_above(2.9, True)   # OG-Struktur + alle OG-Moebel (z>2,9) ausblenden
scene.render.filepath=os.path.join(REND,"finca_moebliert_plan_EG.png"); bpy.ops.render.render(write_still=True)
print("RENDERED plan_EG moebliert")
set_hidden(PRE, False); hide_above(2.9, False)

# ================================================================ Speichern + Export
out=os.path.join(HERE,"finca_mallorca_eingerichtet.blend")
bpy.ops.wm.save_as_mainfile(filepath=out); print("SAVED", out)
for fn,op in [("finca_eingerichtet.glb", lambda p: bpy.ops.export_scene.gltf(filepath=p, export_format='GLB')),
              ("finca_eingerichtet.obj", lambda p: bpy.ops.wm.obj_export(filepath=p)),
              ("finca_eingerichtet.fbx", lambda p: bpy.ops.export_scene.fbx(filepath=p)),
              ("finca_eingerichtet.usdc", lambda p: bpy.ops.wm.usd_export(filepath=p))]:
    try: op(os.path.join(EXP,fn)); print("EXPORT", fn, "ok")
    except Exception as e: print("EXPORT", fn, "fail", e)
print("DONE")
