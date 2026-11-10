"""Roda DENTRO do Blender (headless): monta a cena de uma receita e renderiza a sequência PNG com alfa.
Chamado pelo __init__.py do módulo:  Blender -b --factory-startup -P cena.py -- <args.json>
Receitas: heroi (objeto herói com luz de estúdio e câmera girando), explodido (produto que se abre em camadas, com a
posição 2D de cada peça por quadro pra legenda no HTML) e comparacao (colunas ou prédios por número, com a posição 2D
do topo de cada uma). Tudo determinístico: mesma entrada, mesmos quadros."""
import json
import math
import sys
import time
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

A = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
OUT = Path(A["saida"])
FPS = int(A.get("fps", 30))
NQ = max(1, round(A["duracao"] * FPS))
COR = A["cores"]
ESCURO = bool(A.get("escuro", True))


# ---------------------------------------------------------------- utilidades
def lin(hexa):
    h = hexa.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1.0,)


def mistura(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3)) + (1.0,)


def material(nome, cor, metal=0.0, rug=0.35, verniz=0.0, vidro=0.0, emissao=0.0, emissao_cor=None):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = cor
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rug
    b.inputs["Coat Weight"].default_value = verniz
    b.inputs["Coat Roughness"].default_value = 0.06
    if vidro:
        b.inputs["Transmission Weight"].default_value = vidro
        b.inputs["IOR"].default_value = 1.45
        for prop, val in (("use_raytrace_refraction", True), ("surface_render_method", "DITHERED"), ("thickness_mode", "SLAB")):
            if hasattr(m, prop):  # EEVEE: refração por raio (senão o vidro sai cinza opaco)
                setattr(m, prop, val)
    if emissao:
        b.inputs["Emission Color"].default_value = emissao_cor or cor
        b.inputs["Emission Strength"].default_value = emissao
    return m


MAT = {
    "brilhante": dict(metal=0.0, rug=0.28, verniz=1.0),
    "fosco": dict(metal=0.0, rug=0.6, verniz=0.0),
    "metal": dict(metal=1.0, rug=0.22, verniz=0.0),
    "metal_escovado": dict(metal=1.0, rug=0.38, verniz=0.0),
    "vidro": dict(metal=0.0, rug=0.04, verniz=0.0, vidro=1.0),
    "ceramica": dict(metal=0.0, rug=0.18, verniz=0.6),
}


def mat_tipo(nome, cor, tipo):
    return material(nome, cor, **MAT.get(tipo, MAT["brilhante"]))


def caixa_arredondada(nome, dims, raio, segs=8, loc=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = nome
    o.scale = dims
    bpy.ops.object.transform_apply(scale=True)
    bv = o.modifiers.new("chanfro", "BEVEL")
    bv.width, bv.segments, bv.limit_method = min(raio, min(dims) * 0.49), segs, "NONE"
    bv.harden_normals = True
    o.modifiers.new("normais", "WEIGHTED_NORMAL").keep_sharp = True
    bpy.ops.object.shade_smooth()
    return o


def logo_svg(caminho, largura, espessura, chanfro=0.012):
    """SVG vira malha extrudada, centrada, com `largura` de largura (eixo X), de pé no plano XZ olhando -Y."""
    antes = set(bpy.data.objects)
    bpy.ops.import_curve.svg(filepath=str(caminho))
    curvas = [o for o in bpy.data.objects if o not in antes and o.type == "CURVE"]
    if not curvas:
        raise SystemExit(f"blender: o SVG {caminho} não tem formas")
    for c in curvas:
        c.data.dimensions = "2D"
        c.data.fill_mode = "BOTH"
    bpy.ops.object.select_all(action="DESELECT")
    for c in curvas:
        c.select_set(True)
    bpy.context.view_layer.objects.active = curvas[0]
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = "logo"
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    o.location = (0, 0, 0)
    esc = largura / max(o.dimensions.x, o.dimensions.y, 1e-6)
    o.scale = (esc, esc, esc)
    bpy.ops.object.transform_apply(location=True, scale=True)
    o.data.materials.clear()
    sol = o.modifiers.new("espessura", "SOLIDIFY")
    sol.thickness, sol.offset = espessura, 0.0
    bv = o.modifiers.new("chanfro", "BEVEL")
    bv.width, bv.segments, bv.limit_method = chanfro, 3, "ANGLE"
    o.rotation_euler = (math.radians(90), 0, 0)  # do plano XY (como o SVG entra) pro plano XZ, de frente pra câmera
    bpy.ops.object.transform_apply(rotation=True)
    bpy.ops.object.shade_smooth()
    for col in list(bpy.data.collections):
        if col.name.endswith(".svg"):
            for ob in list(col.objects):
                if ob is not o:
                    bpy.data.objects.remove(ob)
    return o


def texto_3d(texto, largura, espessura, fonte=None, chanfro=0.012):
    """Texto extrudado (malha), centrado, de pé no plano XZ olhando -Y. fonte = .ttf, .otf, .woff ou .woff2."""
    cu = bpy.data.curves.new("texto", "FONT")
    cu.body = texto
    if fonte:
        cu.font = bpy.data.fonts.load(str(fonte))
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.extrude = espessura / 2
    cu.bevel_depth, cu.bevel_resolution = chanfro, 3
    cu.resolution_u = 24
    o = bpy.data.objects.new("texto", cu)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.context.view_layer.update()
    esc = largura / max(o.dimensions.x, 1e-6)
    o.scale = (esc, esc, 1)
    bpy.ops.object.convert(target="MESH")
    o = bpy.context.active_object
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    o.location = (0, 0, 0)
    o.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(location=True, rotation=True)
    bpy.ops.object.shade_smooth()
    return o


def marca(D, largura, espessura, chanfro=0.012):
    """O que vai gravado/em relevo no objeto: SVG (logo=) ou texto (texto=, fonte=). None se não houver."""
    if D.get("logo"):
        return logo_svg(D["logo"], largura, espessura, chanfro)
    if D.get("texto"):
        return texto_3d(D["texto"], largura, espessura, D.get("fonte"), chanfro)
    return None


def importa(caminho):
    p = Path(caminho)
    antes = set(bpy.data.objects)
    ext = p.suffix.lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(p))
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=str(p))
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(p))
    elif ext == ".stl":
        bpy.ops.wm.stl_import(filepath=str(p))
    elif ext == ".blend":
        with bpy.data.libraries.load(str(p)) as (de, para):
            para.objects = de.objects
        for o in para.objects:
            if o and o.type == "MESH":
                bpy.context.scene.collection.objects.link(o)
    else:
        raise SystemExit(f"blender: formato não suportado: {ext} (use glb, gltf, obj, fbx, stl ou blend)")
    novos = [o for o in bpy.data.objects if o not in antes and o.type == "MESH"]
    if not novos:
        raise SystemExit(f"blender: {p.name} não tem malha")
    raiz = bpy.data.objects.new("importado", None)
    bpy.context.scene.collection.objects.link(raiz)
    for o in novos:
        if o.parent is None or o.parent not in novos:
            o.parent = raiz
    bpy.context.view_layer.update()
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in novos:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo, hi = Vector(map(min, lo, w)), Vector(map(max, hi, w))
    tam = max(hi - lo)
    raiz.scale = (2.0 / tam,) * 3
    raiz.location = -((lo + hi) / 2) * (2.0 / tam)
    return raiz, novos


# ---------------------------------------------------------------- palco comum
def palco():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = int(A["largura"]), int(A["altura"]), 100
    r.fps, sc.frame_start, sc.frame_end = FPS, 1, NQ
    r.film_transparent = True
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    r.image_settings.color_depth = "8"
    sc.view_settings.view_transform = A.get("tom", "Khronos PBR Neutral")
    sc.view_settings.look = "None"
    if A.get("motor", "eevee") == "cycles":
        r.engine = "CYCLES"
        pr = bpy.context.preferences.addons["cycles"].preferences
        pr.compute_device_type = "METAL"
        pr.get_devices()
        for d in pr.devices:
            d.use = d.type == "METAL"
        sc.cycles.device = "GPU"
        sc.cycles.samples = int(A.get("amostras") or 96)
        sc.cycles.use_denoising = True
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.seed = 7
    else:
        r.engine = "BLENDER_EEVEE"
        sc.eevee.taa_render_samples = int(A.get("amostras") or 64)
        sc.eevee.use_raytracing = True
        sc.eevee.use_shadows = True
        sc.eevee.shadow_resolution_scale = 1.0
    mundo_estudio(sc)
    return sc


def mundo_estudio(sc):
    """Céu de estúdio (o fundo sai transparente; o céu só ilumina e aparece nos reflexos): base escura, softbox grande em
    cima, faixa alta à esquerda e faixa estreita à direita. Procedural: igual no EEVEE e no Cycles, sem HDRI externo."""
    w = bpy.data.worlds.new("mundo")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    N, L = nt.nodes, nt.links
    bg = N["Background"]
    co = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(co.outputs["Generated"], sep.inputs["Vector"])

    def faixa(eixo, a, b, suave=0.06):
        """1 entre a e b no componente `eixo` da direção, com borda macia."""
        m1 = N.new("ShaderNodeMapRange")
        m1.inputs["From Min"].default_value, m1.inputs["From Max"].default_value = a - suave, a + suave
        L.new(sep.outputs[eixo], m1.inputs["Value"])
        m2 = N.new("ShaderNodeMapRange")
        m2.inputs["From Min"].default_value, m2.inputs["From Max"].default_value = b + suave, b - suave
        L.new(sep.outputs[eixo], m2.inputs["Value"])
        mul = N.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        L.new(m1.outputs["Result"], mul.inputs[0])
        L.new(m2.outputs["Result"], mul.inputs[1])
        return mul

    def soma(*ns, pesos):
        acc = None
        for n_, w_ in zip(ns, pesos):
            m = N.new("ShaderNodeMath")
            m.operation = "MULTIPLY"
            L.new(n_.outputs[0], m.inputs[0])
            m.inputs[1].default_value = w_
            if acc is None:
                acc = m
            else:
                ad = N.new("ShaderNodeMath")
                ad.operation = "ADD"
                L.new(acc.outputs[0], ad.inputs[0])
                L.new(m.outputs[0], ad.inputs[1])
                acc = ad
        return acc

    topo = faixa("Z", 0.78, 1.2, 0.22)  # softbox de cima com borda bem macia (degradê na tampa, não chapado)
    esq = N.new("ShaderNodeMath")
    esq.operation = "MULTIPLY"
    L.new(faixa("X", -1.2, -0.82).outputs[0], esq.inputs[0])
    L.new(faixa("Z", -0.15, 0.55).outputs[0], esq.inputs[1])
    dir_ = N.new("ShaderNodeMath")
    dir_.operation = "MULTIPLY"
    L.new(faixa("X", 0.9, 1.2, 0.03).outputs[0], dir_.inputs[0])
    L.new(faixa("Z", 0.0, 0.45).outputs[0], dir_.inputs[1])
    luzes = soma(topo, esq, dir_, pesos=(1.5, 3.2, 1.6))
    base = lin(COR["fundo"])
    amb = mistura(base, (0.5, 0.5, 0.52), 0.35 if ESCURO else 0.6)
    k = 0.25 if ESCURO else 0.7
    ad = N.new("ShaderNodeMath")
    ad.operation = "ADD"
    ad.inputs[1].default_value = k
    L.new(luzes.outputs[0], ad.inputs[0])
    mixc = N.new("ShaderNodeMix")
    mixc.data_type = "RGBA"
    mixc.inputs["Factor"].default_value = 0.0
    mixc.inputs["A"].default_value = amb
    mul = N.new("ShaderNodeVectorMath")
    mul.operation = "SCALE"
    L.new(mixc.outputs["Result"], mul.inputs[0])
    L.new(ad.outputs[0], mul.inputs["Scale"])
    L.new(mul.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0


def luz(nome, loc, alvo, tam, w, cor=(1, 1, 1, 1), forma="RECTANGLE", tam_y=None):
    d = bpy.data.lights.new(nome, "AREA")
    d.shape = forma
    d.size = tam
    if tam_y:
        d.size_y = tam_y
    d.energy = w
    d.color = cor[:3]
    o = bpy.data.objects.new(nome, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    dirv = Vector(alvo) - Vector(loc)
    o.rotation_euler = dirv.to_track_quat("-Z", "Y").to_euler()
    return o


def cartao(nome, loc, alvo, dims, forca):
    """Placa de luz invisível pra câmera: só aparece no reflexo (o brilho comprido de produto Apple)."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = nome
    o.scale = (dims[0], dims[1], 1)
    dirv = Vector(alvo) - Vector(loc)
    o.rotation_euler = dirv.to_track_quat("Z", "Y").to_euler()
    m = material(nome, (1, 1, 1, 1), emissao=forca, emissao_cor=(1, 1, 1, 1))
    o.data.materials.append(m)
    o.visible_camera = False
    o.visible_shadow = False
    return o


def luz_estudio(raio=1.2, alvo=(0, 0, 0)):
    """Chave grande e macia em cima à esquerda, recorte atrás (tinge de destaque no escuro), preenchimento fraco e
    dois cartões compridos pros reflexos. Escala com o tamanho do objeto."""
    k = raio / 1.2
    a = Vector(alvo)
    rec = mistura(lin(COR["destaque"]), (1, 1, 1), 0.55) if ESCURO else (1, 1, 1, 1)
    luz("chave", a + Vector((-3.2, -3.6, 4.2)) * k, a, 3.2 * k, 950 * k * k)
    luz("recorte", a + Vector((3.0, 3.8, 2.6)) * k, a, 2.2 * k, (900 if ESCURO else 500) * k * k, cor=rec)
    luz("preenche", a + Vector((4.2, -3.0, 0.6)) * k, a, 5.0 * k, (90 if ESCURO else 220) * k * k)
    luz("topo", a + Vector((0, 0, 5.5)) * k, a, 5.0 * k, 260 * k * k, forma="DISK")
    cartao("reflexo_e", a + Vector((-3.4, -1.2, 0.6)) * k, a, (0.7 * k, 5.0 * k), 6.0)
    cartao("reflexo_d", a + Vector((3.0, -2.0, 1.2)) * k, a, (0.45 * k, 4.0 * k), 4.0)


def chao_sombra(z, tam=30):
    """Chão que só guarda a sombra (shadow catcher): a sombra macia vem junto na camada transparente."""
    bpy.ops.mesh.primitive_plane_add(size=tam, location=(0, 0, z))
    o = bpy.context.active_object
    o.name = "chao"
    o.is_shadow_catcher = True
    o.data.materials.append(material("chao", (0.8, 0.8, 0.8, 1), rug=0.9))
    return o


def camera(dist, lente=70, elev=12.0, alvo=(0, 0, 0)):
    piv = bpy.data.objects.new("pivo", None)
    bpy.context.scene.collection.objects.link(piv)
    piv.location = alvo
    c = bpy.data.cameras.new("cam")
    c.lens = lente
    c.clip_start, c.clip_end = 0.05, 400
    if A.get("foco", True):
        c.dof.use_dof = True
        c.dof.focus_object = piv
        c.dof.aperture_fstop = float(A.get("abertura", 5.6))
    o = bpy.data.objects.new("cam", c)
    bpy.context.scene.collection.objects.link(o)
    o.parent = piv
    e = math.radians(elev)
    o.location = (0, -dist * math.cos(e), dist * math.sin(e))
    o.rotation_euler = (math.radians(90) - e, 0, 0)
    bpy.context.scene.camera = o
    return piv, o


def distancia_pra(raio, ocupa, lente):
    """Distância em que uma esfera de `raio` ocupa a fração `ocupa` da ALTURA do quadro."""
    sensor = 36.0
    larg, alt = A["largura"], A["altura"]
    fov_v = 2 * math.atan((sensor * (alt / larg if larg >= alt else 1)) / (2 * lente))
    return raio / (math.tan(fov_v / 2) * ocupa)


def suaviza_todas(obj, interp="BEZIER", easing="EASE_IN_OUT", back=None):
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    curvas = []
    act = ad.action
    if hasattr(act, "fcurves"):
        curvas = list(act.fcurves)
    else:  # ações em camadas (Blender 4.4+)
        for camada in act.layers:
            for faixa in camada.strips:
                for cb in faixa.channelbags:
                    curvas += list(cb.fcurves)
    for fc in curvas:
        for k in fc.keyframe_points:
            k.interpolation = interp
            k.easing = easing
            if back is not None:
                k.back = back


# ---------------------------------------------------------------- receitas
def heroi():
    sc = palco()
    H = A.get("heroi", {})
    tipo = H.get("objeto", "ladrilho")
    corpo = lin(H.get("cor") or COR["destaque"])
    tinta = lin(H.get("cor_logo") or COR.get("tinta", "#FFFFFF"))
    mt = H.get("material", "brilhante")
    raiz = bpy.data.objects.new("heroi", None)
    sc.collection.objects.link(raiz)
    partes = []
    if tipo == "ladrilho":  # ícone de app em pé, logo em relevo na frente
        t = caixa_arredondada("ladrilho", (2.0, 0.42, 2.0), 0.46, 10)
        t.data.materials.append(mat_tipo("corpo", corpo, mt))
        partes.append(t)
        lg = marca(H, 1.15, 0.07)
        if lg:
            lg.location = (0, -0.21 - 0.02, 0)
            lg.data.materials.append(material("logo", tinta, metal=0.0, rug=0.3, verniz=0.5))
            partes.append(lg)
    elif tipo == "chip":  # chip de produto: substrato escuro com componentes, tampa de metal grafite, marca brilhando
        base = caixa_arredondada("base", (2.3, 0.14, 2.3), 0.16, 6)
        base.location = (0, 0.1, 0)
        base.data.materials.append(material("base", (0.012, 0.014, 0.016, 1), rug=0.42, verniz=0.4))
        partes.append(base)
        comp = material("componente", (0.55, 0.47, 0.32, 1), metal=1.0, rug=0.3)
        for i in range(28):  # anel de componentes (capacitores) em volta da tampa
            lado, k = divmod(i, 7)
            t = -0.9 + k * 0.3
            x, z = [(t, 1.03), (1.03, -t), (-t, -1.03), (-1.03, t)][lado]
            c = caixa_arredondada(f"cap{i}", (0.1 if lado % 2 == 0 else 0.05, 0.05, 0.05 if lado % 2 == 0 else 0.1), 0.012, 2)
            c.location = (x, 0.005, z)
            c.data.materials.append(comp)
            partes.append(c)
        tampa = caixa_arredondada("tampa", (1.78, 0.12, 1.78), 0.09, 8)
        tampa.location = (0, -0.03, 0)
        tampa.data.materials.append(material("tampa", (0.05, 0.052, 0.06, 1), metal=1.0, rug=0.26))
        partes.append(tampa)
        lg = marca(H, 1.2 if H.get("texto") else 0.95, 0.012, 0.004)
        if lg:
            lg.location = (0, -0.092, 0)
            lg.data.materials.append(material("logo", mistura(corpo, (0, 0, 0), 0.8), metal=0.0, rug=0.3, verniz=0.25, emissao=1.0, emissao_cor=corpo))  # cor da marca exata (emissiva), sem lavar no reflexo
            partes.append(lg)
    elif tipo == "logo":  # o próprio logo, grosso e chanfrado
        lg = marca(H, 2.2, float(H.get("espessura", 0.32)), 0.03)
        lg.data.materials.append(mat_tipo("logo", corpo, mt))
        partes.append(lg)
    elif tipo in ("esfera", "toro", "capsula"):
        if tipo == "esfera":
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=96, ring_count=48)
        elif tipo == "toro":
            bpy.ops.mesh.primitive_torus_add(major_radius=0.9, minor_radius=0.34, major_segments=128, minor_segments=48)
            bpy.context.active_object.rotation_euler = (math.radians(70), 0, 0)
        else:
            bpy.ops.mesh.primitive_cylinder_add(radius=0.6, depth=1.6, vertices=96)
            bv = bpy.context.active_object.modifiers.new("chanfro", "BEVEL")
            bv.width, bv.segments = 0.58, 16
        o = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        o.data.materials.append(mat_tipo("corpo", corpo, mt))
        partes.append(o)
    elif tipo == "arquivo":
        imp, malhas = importa(H["arquivo"])
        if H.get("cor"):
            for m in malhas:
                m.data.materials.clear()
                m.data.materials.append(mat_tipo("corpo", corpo, mt))
        partes.append(imp)
    else:
        raise SystemExit(f"blender: objeto desconhecido: {tipo}")
    for p in partes:
        if p.parent is None:
            p.parent = raiz
    bpy.context.view_layer.update()
    # luz, chão, câmera
    luz_estudio(1.2)
    zchao = -1.18 if tipo not in ("ladrilho", "chip") else -1.12
    if A.get("sombra", True) and A.get("motor") == "cycles":  # o EEVEE não tem shadow catcher (o chão sairia branco)
        chao_sombra(zchao - float(H.get("flutua", 0.18)))
    lente = float(A.get("lente", 70))
    dist = distancia_pra(1.25, float(A.get("ocupa", 0.62)), lente)
    piv, cam = camera(dist, lente, float(A.get("elevacao", 10)))
    # movimento: entrada com assentamento (sobe, gira e cresce um pouco) e câmera orbitando devagar
    ent = float(H.get("entrada", 1.0))
    giro = float(A.get("giro", 40))
    q_ent = max(2, round(ent * FPS))
    pose = (math.radians(float(H.get("inclina", -56 if tipo == "chip" else 0))), 0, math.radians(float(H.get("vira", -18 if tipo == "chip" else 0))))
    raiz.rotation_euler = pose
    if ent > 0:
        raiz.location = (0, 0, -0.55)
        raiz.rotation_euler = (pose[0] + math.radians(-16), 0, pose[2] - math.radians(40))
        raiz.scale = (0.86,) * 3
        for prop in ("location", "rotation_euler", "scale"):
            raiz.keyframe_insert(prop, frame=1)
        raiz.location, raiz.rotation_euler, raiz.scale = (0, 0, 0), pose, (1, 1, 1)
        for prop in ("location", "rotation_euler", "scale"):
            raiz.keyframe_insert(prop, frame=1 + q_ent)
        suaviza_todas(raiz, "EXPO", "EASE_OUT")
    piv.rotation_euler = (0, 0, math.radians(-giro / 2))
    piv.keyframe_insert("rotation_euler", frame=1, index=2)
    piv.rotation_euler = (0, 0, math.radians(giro / 2))
    piv.keyframe_insert("rotation_euler", frame=NQ, index=2)
    suaviza_todas(piv, "SINE", "EASE_IN_OUT")
    return {}


def explodido():
    """Produto que se abre em camadas ao longo do eixo de profundidade. Peças procedurais (aparelho) ou um arquivo com
    várias malhas (cada malha vira uma camada, ordenadas de frente pra trás)."""
    sc = palco()
    E = A.get("explodido", {})
    dest, tinta = lin(COR["destaque"]), lin(COR.get("tinta", "#FFFFFF"))
    corpo = lin(E.get("cor") or COR["destaque"])
    pecas = []
    if E.get("arquivo"):
        imp, malhas = importa(E["arquivo"])
        bpy.context.view_layer.update()
        malhas.sort(key=lambda o: (o.matrix_world.translation.y))
        pecas = malhas
    else:  # "aparelho": camadas de um celular genérico (vidro, tela, moldura, placa, bateria, tampa)
        W, Hh = 1.5, 3.0
        vidro = caixa_arredondada("vidro", (W, 0.05, Hh), 0.2, 8)
        vidro.data.materials.append(mat_tipo("vidro", (0.9, 0.95, 1.0, 1), "vidro"))
        tela = caixa_arredondada("tela", (W - 0.06, 0.04, Hh - 0.06), 0.18, 8)
        tela.data.materials.append(material("tela", (0.01, 0.01, 0.015, 1), rug=0.15, emissao=1.6, emissao_cor=mistura(dest, (0, 0, 0), 0.35)))
        mold = caixa_arredondada("moldura", (W + 0.04, 0.2, Hh + 0.04), 0.24, 8)
        furo = caixa_arredondada("furo", (W - 0.12, 0.6, Hh - 0.12), 0.16, 6)
        bo = mold.modifiers.new("vazado", "BOOLEAN")
        bo.object, bo.operation = furo, "DIFFERENCE"
        furo.hide_render = furo.hide_viewport = True
        mold.data.materials.append(mat_tipo("moldura", (0.62, 0.63, 0.66, 1), "metal_escovado"))
        placa = caixa_arredondada("placa", (W - 0.3, 0.05, Hh * 0.42), 0.05, 3)
        placa.data.materials.append(material("placa", (0.03, 0.05, 0.04, 1), rug=0.45))
        for i, (x, z, s) in enumerate([(-0.25, 0.25, 0.42), (0.28, 0.35, 0.22), (0.2, -0.2, 0.3), (-0.3, -0.35, 0.18)]):
            ch = caixa_arredondada(f"chip{i}", (s, 0.06, s), 0.02, 2)
            ch.location = (x, 0.05, z)  # chips na face de trás da placa
            ch.data.materials.append(material(f"chip{i}", (0.05, 0.05, 0.06, 1), metal=0.3, rug=0.3))
            ch.parent = placa
        placa.location = (0, 0, Hh * 0.22)
        bat = caixa_arredondada("bateria", (W - 0.36, 0.08, Hh * 0.46), 0.08, 4)
        bat.location = (0, 0, -Hh * 0.2)
        bat.data.materials.append(material("bateria", (0.16, 0.16, 0.18, 1), metal=0.6, rug=0.35))
        tampa = caixa_arredondada("tampa", (W, 0.06, Hh), 0.2, 8)
        tampa.data.materials.append(mat_tipo("tampa", corpo, E.get("material", "brilhante")))
        lg = marca(E, 0.55, 0.012, 0.003)
        if lg:
            lg.rotation_euler = (0, 0, math.radians(180))
            lg.location = (0, 0.035, 0.45)
            lg.data.materials.append(material("logo", tinta, metal=0.8, rug=0.2))
            lg.parent = tampa
        pecas = [vidro, tela, mold, placa, bat, tampa]
        for o_, y_ in zip(pecas, (-0.08, -0.045, 0.0, 0.02, 0.035, 0.075)):  # montado: camadas na ordem, sem atravessar
            o_.location.y = y_
    n = len(pecas)
    raiz = bpy.data.objects.new("produto", None)
    sc.collection.objects.link(raiz)
    for p in pecas:
        if p.parent is None or p.parent not in pecas:
            p.parent = raiz
    # explode: cada peça anda no eixo Y (profundidade) com espaçamento igual, centrado
    passo = float(E.get("espaco", 0.75))
    q0, q1 = round(float(E.get("abre", 0.7)) * FPS) + 1, round(float(E.get("abre", 0.7)) * FPS + float(E.get("duracao_abre", 1.5)) * FPS) + 1
    for i, p in enumerate(pecas):
        y0 = p.location.y
        p.keyframe_insert("location", frame=q0, index=1)
        p.location.y = y0 + (i - (n - 1) / 2) * passo
        p.keyframe_insert("location", frame=q1, index=1)
        suaviza_todas(p, "QUINT", "EASE_IN_OUT")
    raiz.rotation_euler = (0, 0, math.radians(float(E.get("angulo", -52))))
    luz_estudio(2.0)
    lente = float(A.get("lente", 50))
    alto = 2.0 if E.get("arquivo") else 3.0  # altura do produto montado (o arquivo é normalizado pra 2)
    raio = max(alto / 2, n * passo * 0.5 * A["altura"] / A["largura"]) * 1.15  # aberto ele cresce na profundidade, não na altura
    dist = distancia_pra(raio, float(A.get("ocupa", 0.8)), lente)
    piv, cam = camera(dist, lente, float(A.get("elevacao", 16)))
    giro = float(A.get("giro", 16))
    piv.rotation_euler = (0, 0, math.radians(-giro / 2))
    piv.keyframe_insert("rotation_euler", frame=1, index=2)
    piv.rotation_euler = (0, 0, math.radians(giro / 2))
    piv.keyframe_insert("rotation_euler", frame=NQ, index=2)
    suaviza_todas(piv, "SINE", "EASE_IN_OUT")
    if A.get("sombra", True) and A.get("motor") == "cycles":
        chao_sombra(-1.9)
    nomes = E.get("rotulos") or [p.name for p in pecas]
    # âncora de cada peça: o canto de cima à direita da caixa (onde a linha da legenda encosta)
    return {"ancoras": [(p, nomes[i] if i < len(nomes) else p.name) for i, p in enumerate(pecas)]}


def comparacao():
    sc = palco()
    C = A.get("comparacao", {})
    vals = [float(x) for x in C["valores"]]
    n = len(vals)
    estilo = C.get("estilo", "colunas")
    dest = lin(COR["destaque"])
    neutro = lin(C.get("cor") or ("#3A3D46" if ESCURO else "#D9DBE1"))
    marca = C.get("destaque", vals.index(max(vals)))
    alt_max, larg, gap = 3.2, 0.62, 0.36
    tot = n * larg + (n - 1) * gap
    cols = []
    for i, v in enumerate(vals):
        h = max(0.04, alt_max * v / max(vals))
        x = -tot / 2 + larg / 2 + i * (larg + gap)
        o = caixa_arredondada(f"col{i}", (larg, larg, h), 0.06 if estilo == "colunas" else 0.02, 4, loc=(x, 0, h / 2))
        bpy.context.scene.cursor.location = (x, 0, 0)
        bpy.ops.object.origin_set(type="ORIGIN_CURSOR")  # origem no chão: cresce pra cima com a escala Z
        bpy.context.scene.cursor.location = (0, 0, 0)
        cor = dest if i == marca else neutro
        if estilo == "predios":
            m = material(f"p{i}", cor, rug=0.4, verniz=0.3)
            nt = m.node_tree
            br = nt.nodes.new("ShaderNodeTexBrick")
            br.inputs["Scale"].default_value = 14
            br.inputs["Color1"].default_value = mistura(cor, (1, 0.9, 0.7), 0.8)
            br.inputs["Color2"].default_value = mistura(cor, (1, 0.9, 0.7), 0.6)
            br.inputs["Mortar"].default_value = cor
            br.inputs["Mortar Size"].default_value = 0.035
            co = nt.nodes.new("ShaderNodeTexCoord")
            nt.links.new(co.outputs["Object"], br.inputs["Vector"])
            pb = nt.nodes["Principled BSDF"]
            nt.links.new(br.outputs["Color"], pb.inputs["Emission Color"])
            pb.inputs["Emission Strength"].default_value = 0.35
        else:
            m = material(f"c{i}", cor, rug=0.3, verniz=0.8)
        o.data.materials.append(m)
        cols.append((o, h))
    # crescer em cascata
    ini, dur, esc = float(C.get("inicio", 0.3)), float(C.get("cresce", 1.1)), float(C.get("cascata", 0.12))
    for i, (o, h) in enumerate(cols):
        q0 = round((ini + i * esc) * FPS) + 1
        o.scale = (1, 1, 0.001)
        o.keyframe_insert("scale", frame=q0, index=2)
        o.scale = (1, 1, 1)
        o.keyframe_insert("scale", frame=q0 + round(dur * FPS), index=2)
        suaviza_todas(o, "BACK", "EASE_OUT", back=0.9)
    luz_estudio(max(2.0, tot / 2), (0, 0, alt_max / 2))
    if A.get("sombra", True) and A.get("motor") == "cycles":
        chao_sombra(0.0)
    lente = float(A.get("lente", 50))
    raio = max(tot / 2 * (A["altura"] / A["largura"]) * 1.25, alt_max / 2) * 1.15
    dist = distancia_pra(raio, float(A.get("ocupa", 0.8)), lente)
    piv, cam = camera(dist, lente, float(A.get("elevacao", 14)), (0, 0, alt_max * 0.46))
    giro = float(A.get("giro", 18))
    piv.rotation_euler = (0, 0, math.radians(-giro / 2 - 10))
    piv.keyframe_insert("rotation_euler", frame=1, index=2)
    piv.rotation_euler = (0, 0, math.radians(giro / 2 - 10))
    piv.keyframe_insert("rotation_euler", frame=NQ, index=2)
    suaviza_todas(piv, "SINE", "EASE_IN_OUT")
    rot = C.get("rotulos") or [str(v) for v in C["valores"]]
    return {"topos": [(o, rot[i] if i < len(rot) else "") for i, (o, h) in enumerate(cols)]}


# ---------------------------------------------------------------- render + posições 2D
def tela(sc, cam, pt):
    c = world_to_camera_view(sc, cam, pt)
    return [round(c.x * A["largura"], 1), round((1 - c.y) * A["altura"], 1), round(c.z, 3)]


def ancora_topo_direita(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return max(bb, key=lambda p: p.z * 0.6 + p.x)


def principal():
    rec = A["receita"]
    info = {"heroi": heroi, "explodido": explodido, "comparacao": comparacao}[rec]()
    sc = bpy.context.scene
    cam = sc.camera
    (OUT / "quadros").mkdir(parents=True, exist_ok=True)
    quadros = A.get("quadros") or list(range(1, NQ + 1))
    meta = {"receita": rec, "largura": A["largura"], "altura": A["altura"], "fps": FPS, "quadros": NQ, "motor": sc.render.engine,
            "pontos": {}}
    # posições 2D por quadro (todos os quadros, rápido: não renderiza)
    if info:
        chaves = info.get("ancoras") or info.get("topos")
        for o, nome in chaves:
            meta["pontos"][nome] = []
        for f in range(1, NQ + 1):
            sc.frame_set(f)
            for o, nome in chaves:
                if "topos" in info:
                    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
                    zt = max(p.z for p in bb)
                    cx = sum(p.x for p in bb) / 8
                    cy = sum(p.y for p in bb) / 8
                    pt = Vector((cx, cy, zt))
                else:
                    pt = ancora_topo_direita(o)
                meta["pontos"][nome].append(tela(sc, cam, pt))
    t0 = time.time()
    for f in quadros:
        sc.frame_set(f)
        sc.render.filepath = str(OUT / "quadros" / f"{f:04d}.png")
        bpy.ops.render.render(write_still=True)
    meta["segundos_render"] = round(time.time() - t0, 2)
    meta["seg_por_quadro"] = round((time.time() - t0) / max(1, len(quadros)), 3)
    meta["quadros_renderizados"] = len(quadros)
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    print(f"[blender] {rec} · {sc.render.engine} · {len(quadros)} quadros · {meta['seg_por_quadro']} s/quadro")


principal()
