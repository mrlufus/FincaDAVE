#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Finca Mallorca - parametrischer Rohbau (EG + OG + Dach + Treppe + Veranda + Gelaende)
Erzeugt aus Grundriss (12.75 x 8.50 m) + Fotos. Einheiten = Meter.
Aufruf:  blender --background --python finca_build.py
"""
import bpy, bmesh, math, os, random
from mathutils import Vector

random.seed(7)
HERE = os.path.dirname(os.path.abspath(__file__))
REND = os.path.join(HERE, "renders")
EXP  = os.path.join(HERE, "export")
os.makedirs(REND, exist_ok=True); os.makedirs(EXP, exist_ok=True)

# ----------------------------------------------------------------------------
# 0) Szene leeren
# ----------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ----------------------------------------------------------------------------
# 1) Parameter (Meter)  -- aus Vermessung des Grundrisses
# ----------------------------------------------------------------------------
WX0, WX1 = 0.0, 12.75          # Aussenmass West/Ost
WY0, WY1 = 0.0, 8.50           # Aussenmass Sued/Nord
TO = 0.35                      # Aussenwand-Dicke
TI = 0.15                      # Innenwand-Dicke
ix0, ix1 = WX0+TO, WX1-TO      # innere Faces
iy0, iy1 = WY0+TO, WY1-TO

Z_EG   = 0.0                   # EG Fertigfussboden
Z_OGF  = 3.00                  # OG Fussboden (Oberkante Decke)
SLAB   = 0.25                  # Deckenstaerke
Z_EAVE = 5.80                  # Traufe (Oberkante OG-Wand)
Z_RIDGE= 6.85                  # First
GRADE  = -0.45                 # Aussengelaende

# Treppenkern
CX0, CX1 = 5.00, 8.14
CY0, CY1 = 5.60, 8.15

# ----------------------------------------------------------------------------
# 2) Materialien
# ----------------------------------------------------------------------------
def mat(name, rgb, rough=0.9, metal=0.0, transm=0.0, emit=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transm
    if emit and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1)
        bsdf.inputs["Emission Strength"].default_value = 1.0
    return m

M_BLOCK = mat("Hohlblock",   (0.62, 0.56, 0.47), 0.95)   # Hohlblockstein
M_CONC  = mat("Beton",       (0.60, 0.57, 0.52), 0.88)   # Beton Treppe/Decke
M_WOOD  = mat("Holzbalken",  (0.50, 0.34, 0.19), 0.70)   # Decken-/Dachbalken
M_FLOOR = mat("Estrich",     (0.64, 0.60, 0.54), 0.85)   # Boden
M_TERR  = mat("Erde",        (0.74, 0.64, 0.45), 1.00)   # Gelaende
M_STONE = mat("Natursteinsockel",(0.55,0.45,0.35), 0.95) # Steinsockel
M_FOLI  = mat("Laub",        (0.26, 0.36, 0.18), 0.95)   # Baeume
M_TRUNK = mat("Stamm",       (0.30, 0.22, 0.14), 0.95)
M_ROOF  = mat("Dachschalung",(0.58, 0.48, 0.35), 0.85)   # Dachunterseite/Schalung

# ----------------------------------------------------------------------------
# 3) Geometrie-Helfer
# ----------------------------------------------------------------------------
def box(name, x0, x1, y0, y1, z0, z1, m=None, coll=None):
    x0,x1 = sorted((x0,x1)); y0,y1=sorted((y0,y1)); z0,z1=sorted((z0,z1))
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x0 + (v.co.x+0.5)*(x1-x0)
        v.co.y = y0 + (v.co.y+0.5)*(y1-y0)
        v.co.z = z0 + (v.co.z+0.5)*(z1-z0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.collection).objects.link(ob)
    if m: ob.data.materials.append(m)
    return ob

def cut(obj, cutters):
    """cutters: Liste von (x0,x1,y0,y1,z0,z1) -> Boolean DIFFERENCE."""
    for c in cutters:
        cb = box(obj.name+"_cut", *c)
        md = obj.modifiers.new("b", 'BOOLEAN'); md.operation='DIFFERENCE'
        md.object = cb; md.solver='EXACT'
        bpy.context.view_layer.objects.active = obj
        for o in bpy.context.selected_objects: o.select_set(False)
        obj.select_set(True)
        bpy.ops.object.modifier_apply(modifier=md.name)
        bpy.data.objects.remove(cb, do_unlink=True)
    return obj

def prism(name, profile_yz, x0, x1, m=None):
    """Solid durch Extrusion eines (Y,Z)-Polygons entlang X."""
    bm = bmesh.new()
    vA = [bm.verts.new((x0, y, z)) for (y,z) in profile_yz]
    vB = [bm.verts.new((x1, y, z)) for (y,z) in profile_yz]
    bm.faces.new(vA); bm.faces.new(list(reversed(vB)))
    n = len(profile_yz)
    for i in range(n):
        j=(i+1)%n
        bm.faces.new((vA[i], vA[j], vB[j], vB[i]))
    bm.normal_update()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    if m: ob.data.materials.append(m)
    return ob

def prism_xz(name, profile_xz, y0, y1, m=None):
    """Solid durch Extrusion eines (X,Z)-Polygons entlang Y (z.B. Pultdach Ost-West-Neigung)."""
    bm = bmesh.new()
    vA = [bm.verts.new((x, y0, z)) for (x,z) in profile_xz]
    vB = [bm.verts.new((x, y1, z)) for (x,z) in profile_xz]
    bm.faces.new(vA); bm.faces.new(list(reversed(vB)))
    n = len(profile_xz)
    for i in range(n):
        j=(i+1)%n
        bm.faces.new((vA[i], vA[j], vB[j], vB[i]))
    bm.normal_update()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    if m: ob.data.materials.append(m)
    return ob

COLL = bpy.context.collection

# ----------------------------------------------------------------------------
# 4) EG  -- Aussenwaende mit Oeffnungen
# ----------------------------------------------------------------------------
# Sued (Balkon-/Veranda-Seite): zwei hohe schmale bodentiefe Fenster im Essbereich (lt. Foto)
w = box("EG_Wand_Sued", WX0,WX1, WY0,WY0+TO, Z_EG,Z_OGF, M_BLOCK)
cut(w, [(1.20,3.10,-0.1,TO+0.1,0.0,2.30),     # Wohnen -> Terrassentuer
        (6.00,7.15,-0.1,TO+0.1,0.0,2.30),     # Essen: laengliches Fenster 1
        (7.45,8.60,-0.1,TO+0.1,0.0,2.30),     # Essen: laengliches Fenster 2
        (9.40,11.6,-0.1,TO+0.1,0.0,2.30)])    # Kueche -> Veranda
# Nord
w = box("EG_Wand_Nord", WX0,WX1, WY1-TO,WY1, Z_EG,Z_OGF, M_BLOCK)
cut(w, [(8.40,9.40,WY1-TO-0.1,WY1+0.1,0.0,2.25),   # Eingangstuer
        (1.40,3.00,WY1-TO-0.1,WY1+0.1,1.10,2.20),  # Fenster Gast1
        (11.0,12.0,WY1-TO-0.1,WY1+0.1,1.30,2.10)]) # Fenster Bad1
# West
w = box("EG_Wand_West", WX0,WX0+TO, WY0,WY1, Z_EG,Z_OGF, M_BLOCK)
cut(w, [(-0.1,TO+0.1,1.20,3.00,0.90,2.40),    # Fenster Wohnen
        (-0.1,TO+0.1,6.00,7.60,1.00,2.30)])   # Fenster Gast1
# Ost
w = box("EG_Wand_Ost", WX1-TO,WX1, WY0,WY1, Z_EG,Z_OGF, M_BLOCK)
cut(w, [(WX1-TO-0.1,WX1+0.1,1.20,3.20,0.90,2.40),  # Fenster Kueche
        (WX1-TO-0.1,WX1+0.1,6.60,7.60,1.20,2.20)]) # Fenster Bad1

# EG Innenwaende
# Gast1 Ostwand / Kernwestwand (X~4.97)
box("EG_iw_Gast1Ost", 4.90,5.05, CY0,iy1, Z_EG,Z_OGF, M_BLOCK)
# Gast1 Suedwand (Y~5.6) mit Tuer
w = box("EG_iw_Gast1Sued", ix0,4.90, CY0,CY0+TI, Z_EG,Z_OGF, M_BLOCK)
cut(w, [(1.20,2.10,CY0-0.1,CY0+TI+0.1,0.0,2.10)])
# (HWR-Waende entfernt: Kern ist jetzt offenes Treppenhaus)
# Kern-Ostwand (zwischen Treppe und Eingang) X~8.1
box("EG_iw_KernOst", 8.05,8.20, CY0,iy1, Z_EG,Z_OGF, M_BLOCK)
# Bad1 (NO): Westwand X~9.6 + Suedwand Y~6.0
w = box("EG_iw_Bad1West", 9.55,9.70, 6.00,iy1, Z_EG,Z_OGF, M_BLOCK)
cut(w, [(9.45,9.80,6.60,7.50,0.0,2.10)])   # Tuer Bad1
box("EG_iw_Bad1Sued", 9.55,WX1-TO, 5.95,6.10, Z_EG,Z_OGF, M_BLOCK)

# Anbau TECHNIK (eingeschossig, West)
ANx0, ANx1 = -2.60, 0.0
ANy0, ANy1 = 5.30, 8.10
box("Anbau_Sued", ANx0,ANx1, ANy0,ANy0+TO, Z_EG,Z_OGF, M_BLOCK)
box("Anbau_Nord", ANx0,ANx1, ANy1-TO,ANy1, Z_EG,Z_OGF, M_BLOCK)
w = box("Anbau_West", ANx0,ANx0+TO, ANy0,ANy1, Z_EG,Z_OGF, M_BLOCK)
cut(w, [(ANx0-0.1,ANx0+TO+0.1,6.2,7.3,1.1,2.1)])  # Fenster Technik
# Anbau-Pultdach: faellt nach OSTEN zum Haupthaus/Eingang ab (hoch West -> tief Ost)
prism_xz("Anbau_Dach", [(ANx0-0.12, Z_OGF-0.05),(ANx0-0.12, Z_OGF+0.60),
                        (0.05, Z_OGF+0.12),(0.05, Z_OGF-0.05)],
         ANy0-0.15, ANy1+0.10, M_CONC)

# ----------------------------------------------------------------------------
# 5) Decken / Boeden
# ----------------------------------------------------------------------------
# EG Bodenplatte
box("EG_Boden", WX0,WX1, WY0,WY1, Z_EG-0.30,Z_EG, M_FLOOR)
# OG Decke (Boden OG) mit Treppenloch + Terrassenausschnitt SW
slab = box("OG_Decke", WX0,WX1, WY0,WY1, Z_OGF-SLAB,Z_OGF, M_CONC)
cut(slab, [
    (5.05,8.05, 5.62,8.12, Z_OGF-SLAB-0.1, Z_OGF+0.1),   # offenes Treppenhaus (ganzer Kern)
])
# OG Terrassenboden (SW) liegt auf OG_Decke (gleiche Platte) -> ok.

# ----------------------------------------------------------------------------
# 6) TREPPE  (halbgewendelt, U-Form, 2 Laeufe + Zwischenpodest)
# ----------------------------------------------------------------------------
def staircase():
    # Gewendelte Treppe um zentralen Luftraum; Plateau an der WESTseite.
    # Grundriss von Sueden (Balkon) gesehen:  P S S S / P . . S / P . . S / S S . S
    # Weg hoch: Ostlauf gerade nach NORD -> links -> Nordlauf nach WEST -> Plateau
    #           -> links (Plateau nach Sued) -> links -> Suedlauf nach OST hoch ins OG
    rise = (Z_OGF - Z_EG)/16.0
    cy0, cy1 = 5.65, 8.10                  # Kern Sued..Nord
    cx0 = 5.05                             # Kern West
    # Lauf A (Ostseite): hoch nach NORD, 6 Stufen  (z0 -> zA)
    nA = 6; zA = nA*rise
    Ax0, Ax1 = 7.30, 8.05; tA = (cy1-cy0)/nA
    for i in range(nA):
        box(f"StA_{i}", Ax0,Ax1, cy0+i*tA, cy1, Z_EG, (i+1)*rise, M_CONC)
    # Lauf B (Nordseite): hoch nach WEST, 4 Stufen  (zA -> zB)
    nB = 4; zB = zA + nB*rise
    By0, By1 = 7.49, cy1; Bx0, Bx1 = 5.80, 7.30; tB = (Bx1-Bx0)/nB
    for i in range(nB):
        box(f"StB_{i}", Bx0, Bx1-i*tB, By0,By1, Z_EG, zA+(i+1)*rise, M_CONC)
    # Zwischen-Plateau (Westseite), flach auf zB
    box("St_Plateau", cx0,5.80, 6.26,cy1, Z_EG, zB, M_CONC)
    # Lauf C (Suedseite): hoch nach OST, 6 Stufen  (zB -> OG)
    nC = 6; Cx1 = 6.55; tC = (Cx1-cx0)/nC
    for i in range(nC):
        box(f"StC_{i}", cx0+i*tC, Cx1, cy0,6.26, Z_EG, zB+(i+1)*rise, M_CONC)
staircase()

# ----------------------------------------------------------------------------
# 7) OG  -- Aussenwaende (mit Terrasse SW als Bruestung)
# ----------------------------------------------------------------------------
TERx = 4.50   # Terrasse Ostgrenze
TERy = 4.50   # Terrasse Nordgrenze
PARA = Z_OGF + 1.10  # Bruestungshoehe

# Sued: voller Teil Ost (X>=TERx), Bruestung West (X<TERx)
w = box("OG_Wand_Sued", TERx-TO, WX1, WY0,WY0+TO, Z_OGF,Z_EAVE, M_BLOCK)
cut(w, [(5.20,6.30, -0.1,TO+0.1, Z_OGF+0.35, Z_OGF+2.15),  # Master: laengliches Fenster 1
        (6.70,7.80, -0.1,TO+0.1, Z_OGF+0.35, Z_OGF+2.15),  # Master: laengliches Fenster 2
        (9.40,11.0, -0.1,TO+0.1, Z_OGF+0.55, Z_OGF+2.10)]) # Bad4
box("OG_Bruestung_Sued", WX0, TERx, WY0,WY0+TO, Z_OGF,PARA, M_BLOCK)
# Nord (voll)
w = box("OG_Wand_Nord", WX0,WX1, WY1-TO,WY1, Z_OGF,Z_EAVE, M_BLOCK)
cut(w, [(1.00,2.60, WY1-TO-0.1,WY1+0.1, Z_OGF+0.9,Z_OGF+2.0),   # Fenster Gast2
        (9.40,11.0, WY1-TO-0.1,WY1+0.1, Z_OGF+0.9,Z_OGF+2.0)])  # Fenster Gast3
# West: voller Teil Nord (Y>=TERy), Bruestung Sued
w = box("OG_Wand_West", WX0,WX0+TO, TERy-TO, WY1, Z_OGF,Z_EAVE, M_BLOCK)
cut(w, [(-0.1,TO+0.1, 5.60,7.20, Z_OGF+0.9,Z_OGF+2.0)])   # Fenster Gast2
box("OG_Bruestung_West", WX0,WX0+TO, WY0, TERy, Z_OGF,PARA, M_BLOCK)
# Ost (voll)
w = box("OG_Wand_Ost", WX1-TO,WX1, WY0,WY1, Z_OGF,Z_EAVE, M_BLOCK)
cut(w, [(WX1-TO-0.1,WX1+0.1, 6.20,7.60, Z_OGF+0.9,Z_OGF+2.0),   # Fenster Gast3
        (WX1-TO-0.1,WX1+0.1, 1.40,2.80, Z_OGF+1.2,Z_OGF+2.0)])  # Fenster Bad4

# OG Innenwaende
# Nordband-Suedwand / Flur-Nordwand (Y~5.6), Segmente West + Ost mit Tueren
w = box("OG_iw_NbandW", ix0,4.50, CY0,CY0+TI, Z_OGF,Z_EAVE, M_BLOCK)
cut(w, [(1.0,1.9, CY0-0.1,CY0+TI+0.1, Z_OGF,Z_OGF+2.05)])  # Tuer Gast2
w = box("OG_iw_NbandO", 8.05,WX1-TO, CY0,CY0+TI, Z_OGF,Z_EAVE, M_BLOCK)
cut(w, [(9.6,10.5, CY0-0.1,CY0+TI+0.1, Z_OGF,Z_OGF+2.05)]) # Tuer Gast3
# Treppenhauswaende OG (West/Ost)
box("OG_iw_KernWest", 4.95,5.10, CY0,iy1, Z_OGF,Z_EAVE, M_BLOCK)
box("OG_iw_KernOst",  8.05,8.20, CY0,iy1, Z_OGF,Z_EAVE, M_BLOCK)
# Gast2 / Bad2 Trennwand (X~3.3)
box("OG_iw_Gast2Bad2", 3.25,3.40, 5.60,iy1, Z_OGF,Z_EAVE, M_BLOCK)
box("OG_iw_Bad2Sued",  3.25,4.95, 6.80,6.95, Z_OGF,Z_EAVE, M_BLOCK)
# Master Nordwand (Y~4.5) mit Tuer + Master/Bad4 Trennwand (X~8.5)
w = box("OG_iw_MasterNord", TERx-0.2,8.55, TERy,TERy+TI, Z_OGF,Z_EAVE, M_BLOCK)
cut(w, [(6.0,6.9, TERy-0.1,TERy+TI+0.1, Z_OGF,Z_OGF+2.05)])  # Tuer Master
w = box("OG_iw_MasterBad4", 8.40,8.55, iy0,TERy, Z_OGF,Z_EAVE, M_BLOCK)
cut(w, [(8.30,8.65, 1.4,2.3, Z_OGF,Z_OGF+2.05)])             # Tuer Bad4
# Terrasse Trennwaende (Nord zu Flur + Ost zu Master): innen voll
w = box("OG_iw_TerrNord", ix0,TERx, TERy,TERy+TI, Z_OGF,Z_EAVE, M_BLOCK)
cut(w, [(1.5,2.4, TERy-0.1,TERy+TI+0.1, Z_OGF,Z_OGF+2.05)])  # Tuer zur Terrasse
box("OG_iw_TerrOst", TERx,TERx+TI, iy0,TERy, Z_OGF,Z_EAVE, M_BLOCK)

# ----------------------------------------------------------------------------
# 8) DACH  (flaches Satteldach, First E-W, + Holzbalken)  ueber Hauptkoerper
# ----------------------------------------------------------------------------
ymid = (WY0+WY1)/2.0
ov = 0.35   # Ueberstand
prof = [(WY0-ov, Z_EAVE), (ymid, Z_RIDGE), (WY1+ov, Z_EAVE),
        (WY1+ov, Z_EAVE-0.18), (ymid, Z_RIDGE-0.18), (WY0-ov, Z_EAVE-0.18)]
roof = prism("Dach", prof, WX0-ov, WX1+ov, M_ROOF)
# Terrasse SW offen lassen -> Dachstueck ueber Terrasse entfernen
cut(roof, [(WX0-ov-0.1, TERx-0.05, WY0-ov-0.1, TERy-0.05, Z_EAVE-0.5, Z_RIDGE+0.5)])

# Holzbalken (Sparren) unter dem Dach, sichtbar von innen
def beam_on_slope(x, m, south=True):
    if south:  # Suedsparren (nicht ueber offener Terrasse)
        prism(f"sparS_{x:.1f}", [(WY0-ov, Z_EAVE-0.20),(ymid, Z_RIDGE-0.20),
                                 (ymid, Z_RIDGE-0.32),(WY0-ov, Z_EAVE-0.32)], x, x+0.10, m)
    # Nordsparren
    prism(f"sparN_{x:.1f}", [(ymid, Z_RIDGE-0.20),(WY1+ov, Z_EAVE-0.20),
                             (WY1+ov, Z_EAVE-0.32),(ymid, Z_RIDGE-0.32)], x, x+0.10, m)
x = WX0+0.4
while x < WX1:
    beam_on_slope(x, M_WOOD, south=(x >= TERx-0.10)); x += 0.80
# Firstpfette
box("Firstpfette", WX0-ov,WX1+ov, ymid-0.08,ymid+0.08, Z_RIDGE-0.34,Z_RIDGE-0.18, M_WOOD)
# Mittelstuetze (wie auf Foto) im Master/Flur-Bereich
box("Mittelstuetze", 6.35,6.55, ymid-0.10,ymid+0.10, Z_OGF, Z_RIDGE-0.30, M_BLOCK)

# ----------------------------------------------------------------------------
# 9) VERANDA  (EG, Sued-Ost vorgelagert, ueberdacht)
# ----------------------------------------------------------------------------
Vx0,Vx1 = 7.00, 12.60
Vy0,Vy1 = -3.30, 0.0
box("Veranda_Boden", Vx0,Vx1, Vy0,Vy1, Z_EG-0.06,Z_EG+0.02, M_STONE)
box("Veranda_Dach",  Vx0-0.1,Vx1+0.1, Vy0-0.15,Vy1+0.05, 2.62,2.82, M_CONC)
for (cx,cy) in [(Vx0+0.15,Vy0+0.15),(Vx1-0.15,Vy0+0.15),
                ((Vx0+Vx1)/2,Vy0+0.15)]:
    box(f"Veranda_Stuetze_{cx:.0f}", cx-0.12,cx+0.12, cy-0.12,cy+0.12, Z_EG,2.62, M_BLOCK)

# ----------------------------------------------------------------------------
# 10) GELAENDE + Eingangstreppe + Vegetation
# ----------------------------------------------------------------------------
box("Gelaende", -30,40, -35,30, GRADE-0.4, GRADE, M_TERR)
# Steinsockel rundum (Mallorca-Look)
for (a,b,c,d) in [(WX0-0.02,WX1+0.02,WY0-0.02,WY0+0.06),
                  (WX0-0.02,WX1+0.02,WY1-0.06,WY1+0.02),
                  (WX0-0.02,WX0+0.06,WY0,WY1),(WX1-0.06,WX1+0.02,WY0,WY1)]:
    box("Sockel", a,b,c,d, GRADE, Z_EG+0.05, M_STONE)
# Eingangstreppe (aussen, Nord)
for i in range(3):
    z=GRADE + (i+1)*(abs(GRADE)/3.0)
    box(f"Eing_St_{i}", 8.3,9.5, WY1+0.05+(2-i)*0.30, WY1+0.95, GRADE, z, M_CONC)

def tree(x,y,s=1.0):
    h=2.2*s
    box(f"trunk_{x:.0f}_{y:.0f}", x-0.12*s,x+0.12*s, y-0.12*s,y+0.12*s, GRADE,GRADE+h*0.5, M_TRUNK)
    for k,(dz,r) in enumerate([(0.5,1.3),(1.1,1.0),(1.6,0.6)]):
        bm=bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r*s)
        for v in bm.verts: v.co += Vector((x, y, GRADE+h*0.5+dz*s))
        me=bpy.data.meshes.new("foli"); bm.to_mesh(me); bm.free()
        o=bpy.data.objects.new(f"foli_{x:.0f}_{y:.0f}_{k}", me); COLL.objects.link(o)
        o.data.materials.append(M_FOLI)
for (x,y,s) in [(-8,12,1.3),(-11,2,1.1),(18,-8,1.2),(20,6,1.0),(-6,-10,1.0),(16,14,1.1)]:
    tree(x,y,s)
# ein paar Steinhaufen (Bauschutt/Natursteine)
for (x,y) in [(15,-3),(-4,9),(14,2)]:
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.9)
    for v in bm.verts: v.co.z*=0.4; v.co += Vector((x,y,GRADE+0.2))
    me=bpy.data.meshes.new("rock"); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(f"rock_{x}_{y}", me); COLL.objects.link(o); o.data.materials.append(M_STONE)

# ----------------------------------------------------------------------------
# 11) Himmel + Sonne
# ----------------------------------------------------------------------------
world = bpy.data.worlds.new("W"); scene.world = world; world.use_nodes=True
nt = world.node_tree; nt.nodes.clear()
bg = nt.nodes.new("ShaderNodeBackground")
sky= nt.nodes.new("ShaderNodeTexSky"); sky.sky_type='MULTIPLE_SCATTERING'
try:
    sky.sun_elevation = math.radians(55); sky.sun_rotation = math.radians(-50)
except Exception as e: print("sky sun attr:", e)
out= nt.nodes.new("ShaderNodeOutputWorld")
nt.links.new(sky.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])
bg.inputs[1].default_value = 0.45
sun = bpy.data.lights.new("Sun", 'SUN'); sun.energy=3.0; sun.angle=math.radians(3)
sun.color = (1.0, 0.93, 0.80)   # warmes Mittelmeerlicht
so = bpy.data.objects.new("Sun", sun); COLL.objects.link(so)
so.rotation_euler = (math.radians(50), 0, math.radians(40))

# ----------------------------------------------------------------------------
# 12) Kameras
# ----------------------------------------------------------------------------
def camera(name, loc, look, lens=32):
    cam = bpy.data.cameras.new(name); cam.lens=lens
    ob = bpy.data.objects.new(name, cam); COLL.objects.link(ob)
    ob.location = loc
    d = (Vector(look)-Vector(loc)).normalized()
    ob.rotation_euler = d.to_track_quat('-Z','Y').to_euler()
    return ob

cams = {
 "aussen":     camera("C_aussen",  (26,-18,15), (6,4.2,3.0), 35),
 "eg_wohnen":  camera("C_eg",      (11.3,2.3,1.65),(5.5,6.2,1.6), 22),
 "treppe":     camera("C_treppe",  (9.4,3.6,1.7),(6.4,7.2,1.7), 20),
 "treppe_sued":camera("C_treppeS", (6.55,2.2,1.65),(6.55,7.4,2.05), 20),  # vom Balkon/Sueden
 "og":         camera("C_og",      (11.4,2.6,4.7),(4.6,6.4,4.3), 20),
 "vogel":      camera("C_vogel",   (16,-6,22), (6.2,4.2,2.0), 40),
}

# ----------------------------------------------------------------------------
# 13) Render
# ----------------------------------------------------------------------------
scene.render.engine = 'BLENDER_EEVEE'
try: scene.eevee.taa_render_samples = 48
except Exception as e: print("eevee samples:", e)
try: scene.eevee.use_raytracing = True
except Exception as e: print("eevee rt:", e)
scene.render.resolution_x = 1600; scene.render.resolution_y = 1000
scene.render.film_transparent = False
try:
    scene.view_settings.view_transform = 'AgX'
except Exception as e:
    print("viewtransform:", e); scene.view_settings.view_transform = 'Standard'
try: scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e: print("look:", e)
scene.view_settings.exposure = -1.0

def render(camkey):
    scene.camera = cams[camkey]
    scene.render.filepath = os.path.join(REND, f"finca_{camkey}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scene.render.filepath)

for k in cams: render(k)

# Draufsicht-Plaene (Puppenhaus): Dach/obere Ebenen ausblenden
def set_hidden(prefixes, hide):
    for o in bpy.data.objects:
        if any(o.name.startswith(p) for p in prefixes):
            o.hide_render = hide

def render_plan(name, hide_prefixes, scale=19.0, center=(5.0,3.0)):
    cam = bpy.data.cameras.new("plan"); cam.type='ORTHO'; cam.ortho_scale=scale
    ob = bpy.data.objects.new("Cplan", cam); COLL.objects.link(ob)
    ob.location = (center[0], center[1], 40); ob.rotation_euler = (0,0,0)
    scene.camera = ob
    set_hidden(hide_prefixes, True)
    scene.render.filepath = os.path.join(REND, f"finca_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scene.render.filepath)
    set_hidden(hide_prefixes, False)
    bpy.data.objects.remove(ob, do_unlink=True)

# EG-Plan: alles ab OG ausblenden
render_plan("plan_EG", ["OG_","Dach","sparN","sparS","First","Mittelstuetze","Anbau_Dach"])
# OG-Plan: nur Dach/Balken ausblenden (OG-Decke bleibt als Boden sichtbar)
render_plan("plan_OG", ["Dach","sparN","sparS","First","Mittelstuetze","Veranda_Dach"])
# Treppen-Draufsicht (Zoom auf Kern, OG+Dach aus)
render_plan("plan_treppe", ["OG_","Dach","sparN","sparS","First","Mittelstuetze","Anbau_Dach"],
            scale=4.6, center=(6.55,6.85))

# ----------------------------------------------------------------------------
# 14) Speichern + Export
# ----------------------------------------------------------------------------
blend = os.path.join(HERE, "finca_mallorca.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend)
print("SAVED", blend)

try:
    bpy.ops.export_scene.gltf(filepath=os.path.join(EXP,"finca_mallorca.glb"),
                              export_format='GLB')
    print("EXPORT glb ok")
except Exception as e: print("glb fail", e)
try:
    bpy.ops.wm.obj_export(filepath=os.path.join(EXP,"finca_mallorca.obj"))
    print("EXPORT obj ok")
except Exception as e: print("obj fail", e)
try:
    bpy.ops.export_scene.fbx(filepath=os.path.join(EXP,"finca_mallorca.fbx"))
    print("EXPORT fbx ok")
except Exception as e: print("fbx fail", e)
try:  # USD (Collada/.dae gibt es in Blender 5.1 nicht mehr)
    bpy.ops.wm.usd_export(filepath=os.path.join(EXP,"finca_mallorca.usdc"))
    print("EXPORT usd ok")
except Exception as e: print("usd fail", e)

print("DONE")
