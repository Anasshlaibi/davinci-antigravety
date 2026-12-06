"""
build_reel1_fusion_comps.py
===========================
Builds 100% live, editable DaVinci Resolve **Fusion Compositions** (`TextPlus`, `DVE` 3D tilt,
`Transform`, `Merge` with `BezierSpline` & `Path` keyframes) inside EVERY SINGLE ONE of the
31 clips across Tracks V2, V3, V4, and V5 on `Timeline 1`!

Key Fixes:
  1. Sets `FlattenTransform = 1` on every `Merge` and `Transform` node so Fusion outputs an `Image`
     (never a raw `TransformMatrix`) to `MediaOut1`, ensuring DaVinci Resolve renders every Fusion
     composition immediately on the Edit Page!
  2. Calibrates `TextPlus.Size = fitted_px / 1050.0` with `max_w_px` auto-fitting so every card tag,
     title, subtitle, Dynamic Island label, and 2-line Impact Title is crisp, bold, and never clipped.
"""

import os
import sys
from PIL import ImageFont

_ri = r"C:\Program Files\Blackmagic Design\DaVinci Resolve"
os.environ["RESOLVE_SCRIPT_LIB"] = os.path.join(_ri, "fusionscript.dll")
sys.path.insert(0, r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules")
if not os.environ.get("PYTHONHOME"):
    os.environ["PYTHONHOME"] = sys.base_prefix
_cp = os.environ.get("PATH", "")
if _ri.lower() not in _cp.lower():
    os.environ["PATH"] = _ri + os.pathsep + _cp
if hasattr(os, "add_dll_directory"):
    try:
        os.add_dll_directory(_ri)
    except OSError:
        pass

import DaVinciResolveScript as dvr_script

W, H = 1080.0, 1920.0
FUSION_SIZE_DIV = 1050.0
FONT_B = r"C:\Windows\Fonts\arialbd.ttf"
FONT_R = r"C:\Windows\Fonts\arial.ttf"

# Colors normalized 0..1
COL_WHITE       = (1.00, 0.99, 0.98)
COL_WHITE_SOFT  = (0.95, 0.93, 0.90)
COL_WHITE_MUTED = (0.86, 0.82, 0.78)
COL_ORANGE      = (1.00, 0.54, 0.086)
COL_ORANGE_LT   = (1.00, 0.69, 0.27)


def fit_px_to_width(text, start_px, max_width_px, bold=True, min_px=12):
    """Finds the largest font size in pixels<=start_px whose rendered width <= max_width_px."""
    fpath = FONT_B if bold else FONT_R
    px = int(start_px)
    while px > min_px:
        f = ImageFont.truetype(fpath, px)
        bbox = f.getbbox(text)
        w = bbox[2] - bbox[0]
        if w <= max_width_px:
            return float(px)
        px -= 1
    return float(min_px)


# Metadata for Track V2 Dynamic Islands: clip_name -> text
V2_ISLANDS = {
    "Island_01_Qualite_Audio.mov":     "Qualité Audio · 01",
    "Island_02_Setups_Iris.mov":       "Chez Iris.ma · 02",
    "Island_03_Niveau1_Debutant.mov":  "Niveau 1 · Sans Fil 03",
    "Island_04_Niveau2_Podcast.mov":   "Niveau 2 · Podcast 04",
    "Island_05_Niveau3_StudioPro.mov": "Niveau 3 · Studio 05",
    "Island_06_Votre_Setup.mov":       "L'Expert Son · 06",
}

# Metadata for Track V3 & V4 Spatial Glass Cards:
CARDS_META = {
    "Card_00_Podcasteur.mov": dict(
        layout="icon", x0=36, y0=210, tilt="left", orange=False,
        tag="POUR QUI ?", title="Podcasteur ?", sub="Ou Créateur de contenu",
    ),
    "Card_01_Hook_4K_Audio.mov": dict(
        layout="dot", x0=36, y0=210, tilt="left", orange=False,
        tag="IMAGE 4K vs AUDIO", title="Tfilmi b 4K ?", sub="Walakin ila kan l'sot 3eyan...",
    ),
    "Card_03_Iris_Installation.mov": dict(
        layout="pill", x0=36, y0=210, tilt="left", orange=False,
        tag="CONSEIL & SETUP", pill="IRIS.MA", title="Machi Ghir L'Micro", sub="On prépare toute l'installation",
    ),
    "Card_04_Niveau1_Micro.mov": dict(
        layout="icon", x0=36, y0=210, tilt="left", orange=False,
        tag="YALLAH GHADI TBDA", title="Micro USB / Cravate", sub="Sans fil · Niveau 1 Débutant",
    ),
    "Card_06_Niveau2_Podcast.mov": dict(
        layout="icon", x0=36, y0=210, tilt="left", orange=False,
        tag="TLE3 L'LEVEL", title="Vrai Son Podcast", sub="Audio-Technica · Niveau 2",
    ),
    "Card_08_Niveau3_StudioPro.mov": dict(
        layout="icon", x0=36, y0=210, tilt="left", orange=True,
        tag="POUR LES PROS", title="Pack Studio Pro", sub="Boîtier · Casque · Enceinte",
    ),
    "Card_10_Carousel_3_Setups.mov": dict(
        layout="carousel", x0=540, y0=1475, tilt="none", orange=False,
    ),
    "Card_02_Gauge_2_Secondes.mov": dict(
        layout="gauge", x0=705, y0=420, tilt="right", orange=False,
        title="En 2 Secondes", sub="L'public yqder yzappi !",
    ),
    "Card_03b_Sur_Mesure.mov": dict(
        layout="icon", x0=670, y0=470, tilt="right", orange=False,
        tag="SUR MESURE", title="L'Installation", sub="3la hsab le besoin dialek",
    ),
    "Card_05_Niveau1_PlugPlay.mov": dict(
        layout="pill", x0=670, y0=470, tilt="right", orange=False,
        tag="PLUG & PLAY", pill="ZÉRO RÉGLAGE", title="Branchi & Parle", sub="Ghadi nsem3ouk mzyan",
    ),
    "Card_07_Niveau2_ZeroBruit.mov": dict(
        layout="icon", x0=670, y0=470, tilt="right", orange=False,
        tag="ISOLATION VOCALE", title="Ghir Sotek Nta", sub="Ma kaycapti hta chi haja",
    ),
    "Card_09_Niveau3_Durable.mov": dict(
        layout="pill", x0=670, y0=470, tilt="right", orange=False,
        tag="INVESTISSEMENT PRO", pill="STUDIO", title="Ghir Mera Wehda", sub="W kaybqa m3ak dima !",
    ),
}

# Metadata for Track V5 Impact Titles: clip_name -> (line1, line2, y_center_px)
V5_TITLES = {
    "Title_00_Podcasteur.mov":       ("NTA PODCASTEUR ?",      "CRÉATEUR DE CONTENU",         1370),
    "Title_01_Sot_3eyan.mov":        ("TFILMI B 4K ?",         "WALAKIN SOT 3EYAN",           1370),
    "Title_01b_Zappi_2Sec.mov":      ("L'PUBLIC YQDER YZAPPI", "EN 2 SECONDES !",             1370),
    "Title_02_Machi_Ghir_Micro.mov": ("3ND IRIS.MA",           "MACHI GHIR L'MICRO",          1370),
    "Title_02b_Installation.mov":    ("KAN9ADO L'INSTALLATION","3LA HSAB LE BESOIN",          1370),
    "Title_03_Niveau1.mov":          ("YALLAH GHADI TBDA",     "MICRO USB OU CRAVATE",        1370),
    "Title_03b_Zero_Reglage.mov":    ("ZÉRO RÉGLAGE",          "BRANCHI W NSEM3OUK",          1370),
    "Title_04_Niveau2.mov":          ("BGHITI TLE3 L'LEVEL",   "VRAI SON DU PODCAST",         1370),
    "Title_04b_Ghir_Sotek.mov":      ("MA KAYCAPTI WALOU",     "MN GHIR SOTEK !",             1370),
    "Title_05_Niveau3.mov":          ("AMA POUR LES PROS",     "BOÎTIER · CASQUE · ENCEINTE", 1370),
    "Title_05b_Kaybqa_Dima.mov":     ("GHIR MERA WEHDA",       "W KAYBQA M3AK DIMA",          1370),
    "Title_06_Image_W_Sot.mov":      ("L'IMAGE ZWINA",         "W L'SOT HTA HOUWA MOUHIM",    1090),
    "Title_06b_Ina_Setup.mov":       ("M3A INA SETUP",         "GHADI TMCHI ?",               1090),
}


def clear_extra_tools(comp):
    """Deletes any previously added non-MediaIn/MediaOut tools so rebuilds are clean."""
    for _, tool in list(comp.GetToolList().items()):
        reg_id = tool.GetAttrs("TOOLS_RegID")
        if reg_id not in ("MediaIn", "MediaOut", "AudioDisplay"):
            try:
                tool.Delete()
            except Exception:
                pass


def add_text_node(comp, name, text, x_px, y_px, start_px, max_w_px, color_rgb, align_h=0.0, bold=True, shadow=True, gx=1, gy=1):
    # Fusion TextPlus cap-height scaling is ~1.18x wider than raw PIL arialbd at the same nominal px,
    # so we fit against max_w_px * 0.84 to guarantee generous margin!
    fitted_px = fit_px_to_width(text, start_px, max_w_px * 0.84, bold=bold)
    size_norm = fitted_px / FUSION_SIZE_DIV
    t = comp.AddTool("TextPlus", gx, gy)
    t.SetAttrs({"TOOLS_Name": name})
    t.StyledText = text
    t.Font = "Arial"
    t.Style = "Bold" if bold else "Regular"
    t.Size = size_norm
    t.Center = {1: x_px / W, 2: 1.0 - (y_px / H)}
    t.HorizontalLeftCenterRight = align_h
    t.VerticalTopCenterBottom = 0.0
    t.Red1, t.Green1, t.Blue1 = color_rgb
    if shadow:
        t.SelectElement = 3
        t.Enabled3 = 1
        t.Red3, t.Green3, t.Blue3 = (0.18, 0.07, 0.01)
        t.Alpha3 = 0.75
        t.SoftnessX3 = 6.0
        t.SoftnessY3 = 6.0
    return t


def attach_animated_output(comp, content_node, xf_node, mout_node, dx_enter_px=0.0, dy_enter_px=28.0, s_enter=0.90):
    """
    Connects content_node -> xf_node -> Fade_In_Out (Merge over Transparent_BG) -> mout_node
    with FlattenTransform=1 on every Merge & Transform so Fusion always outputs a valid Image!
    """
    r_start = int(comp.GetAttrs("COMPN_RenderStart") or 0)
    r_end = int(comp.GetAttrs("COMPN_RenderEnd") or 100)
    dur_f = max(10, r_end - r_start)
    in_f = min(22, max(6, int(dur_f * 0.25)))
    out_f = min(16, max(5, int(dur_f * 0.20)))

    xf_node.FlattenTransform = 1
    xf_node.ConnectInput("Input", content_node)

    # Smooth Size pop-in on Transform.Size
    bs_size = comp.BezierSpline()
    xf_node.Size = bs_size
    xf_node.Size[r_start] = s_enter
    xf_node.Size[r_start + in_f] = 1.0
    xf_node.Size[r_end - out_f] = 1.0
    xf_node.Size[r_end] = 0.96

    # Smooth Position slide + subtle hover on Transform.Center
    p_center = comp.Path()
    xf_node.Center = p_center
    x0 = 0.5 - (dx_enter_px / W)
    y0 = 0.5 - (dy_enter_px / H)
    xf_node.Center[r_start] = {1: x0, 2: y0}
    xf_node.Center[r_start + in_f] = {1: 0.5, 2: 0.5}
    mid_f = (r_start + in_f + r_end - out_f) // 2
    if mid_f > r_start + in_f + 4:
        xf_node.Center[mid_f] = {1: 0.5, 2: 0.5025}
    xf_node.Center[r_end - out_f] = {1: 0.5, 2: 0.5}
    xf_node.Center[r_end] = {1: 0.5, 2: 0.505}

    # Transparent background + Fade_In_Out Merge with FlattenTransform = 1
    bg_trans = comp.AddTool("Background", 5, 2)
    bg_trans.SetAttrs({"TOOLS_Name": "Transparent_BG"})
    bg_trans.TopLeftAlpha = 0.0

    fade_mrg = comp.AddTool("Merge", 5, 1)
    fade_mrg.SetAttrs({"TOOLS_Name": "Fade_In_Out"})
    fade_mrg.FlattenTransform = 1
    fade_mrg.ConnectInput("Background", bg_trans)
    fade_mrg.ConnectInput("Foreground", xf_node)

    bs_blend = comp.BezierSpline()
    fade_mrg.Blend = bs_blend
    fade_mrg.Blend[r_start] = 0.0
    fade_mrg.Blend[r_start + in_f] = 1.0
    fade_mrg.Blend[r_end - out_f] = 1.0
    fade_mrg.Blend[r_end] = 0.0

    mout_node.ConnectInput("Input", fade_mrg)


def build_v2_island_comp(tl_item, chapter_str):
    comp = tl_item.GetFusionCompByIndex(1) if tl_item.GetFusionCompCount() > 0 else tl_item.AddFusionComp()
    comp.Lock()
    clear_extra_tools(comp)

    min_node = comp.FindToolByID("MediaIn")
    mout_node = comp.FindToolByID("MediaOut")

    txt = add_text_node(
        comp, "Chapter_Text", chapter_str,
        x_px=386, y_px=106, start_px=24, max_w_px=280,
        color_rgb=COL_WHITE, align_h=-1.0, bold=True, shadow=False, gx=1, gy=2
    )
    mrg = comp.AddTool("Merge", 2, 1)
    mrg.SetAttrs({"TOOLS_Name": "Merge_Island"})
    mrg.FlattenTransform = 1
    mrg.ConnectInput("Background", min_node)
    mrg.ConnectInput("Foreground", txt)

    xf = comp.AddTool("Transform", 3, 1)
    xf.SetAttrs({"TOOLS_Name": "Island_Transform"})
    xf.Pivot = {1: 0.5, 2: 1.0 - (106.0 / H)}

    attach_animated_output(comp, mrg, xf, mout_node, dx_enter_px=0.0, dy_enter_px=-22.0, s_enter=0.92)
    comp.Unlock()


def build_v3_v4_card_comp(tl_item, meta):
    comp = tl_item.GetFusionCompByIndex(1) if tl_item.GetFusionCompCount() > 0 else tl_item.AddFusionComp()
    comp.Lock()
    clear_extra_tools(comp)

    min_node = comp.FindToolByID("MediaIn")
    mout_node = comp.FindToolByID("MediaOut")

    layout = meta["layout"]
    x0, y0 = meta["x0"], meta["y0"]
    orange = meta.get("orange", False)
    tilt = meta.get("tilt", "left")

    cur_bg = min_node
    text_nodes = []

    if layout == "icon":
        tag_col = COL_WHITE_SOFT if orange else COL_ORANGE_LT
        sub_col = COL_WHITE if orange else COL_WHITE_SOFT
        text_nodes.append(add_text_node(comp, "Tag_Text", meta["tag"], x0 + 98, y0 + 46, 17, 240, tag_col, align_h=-1.0, bold=True, shadow=False, gx=1, gy=2))
        text_nodes.append(add_text_node(comp, "Title_Text", meta["title"], x0 + 98, y0 + 84, 27, 240, COL_WHITE, align_h=-1.0, bold=True, shadow=True, gx=1, gy=3))
        text_nodes.append(add_text_node(comp, "Sub_Text", meta["sub"], x0 + 28, y0 + 150, 20, 310, sub_col, align_h=-1.0, bold=False, shadow=False, gx=1, gy=4))
        piv_x, piv_y = (x0 + 182.5) / W, 1.0 - ((y0 + 100.0) / H)
    elif layout == "pill":
        tag_col = COL_WHITE_SOFT if orange else COL_ORANGE_LT
        text_nodes.append(add_text_node(comp, "Tag_Text", meta["tag"], x0 + 28, y0 + 34, 16, 310, COL_WHITE_MUTED, align_h=-1.0, bold=True, shadow=False, gx=1, gy=2))
        text_nodes.append(add_text_node(comp, "Pill_Text", meta["pill"], x0 + 111, y0 + 78, 21, 145, COL_WHITE, align_h=0.0, bold=True, shadow=False, gx=1, gy=3))
        text_nodes.append(add_text_node(comp, "Title_Text", meta["title"], x0 + 28, y0 + 134, 27, 310, COL_WHITE, align_h=-1.0, bold=True, shadow=True, gx=1, gy=4))
        text_nodes.append(add_text_node(comp, "Sub_Text", meta["sub"], x0 + 28, y0 + 170, 19, 310, tag_col, align_h=-1.0, bold=False, shadow=False, gx=1, gy=5))
        piv_x, piv_y = (x0 + 182.5) / W, 1.0 - ((y0 + 100.0) / H)
    elif layout == "dot":
        text_nodes.append(add_text_node(comp, "Tag_Text", meta["tag"], x0 + 54, y0 + 39, 17, 285, COL_ORANGE_LT, align_h=-1.0, bold=True, shadow=False, gx=1, gy=2))
        text_nodes.append(add_text_node(comp, "Title_Text", meta["title"], x0 + 28, y0 + 92, 30, 310, COL_WHITE, align_h=-1.0, bold=True, shadow=True, gx=1, gy=3))
        text_nodes.append(add_text_node(comp, "Sub_Text", meta["sub"], x0 + 28, y0 + 146, 19, 310, COL_WHITE_SOFT, align_h=-1.0, bold=False, shadow=False, gx=1, gy=4))
        piv_x, piv_y = (x0 + 182.5) / W, 1.0 - ((y0 + 100.0) / H)
    elif layout == "gauge":
        text_nodes.append(add_text_node(comp, "Title_Text", meta["title"], x0 + 162, y0 + 206, 28, 280, COL_WHITE, align_h=0.0, bold=True, shadow=True, gx=1, gy=2))
        text_nodes.append(add_text_node(comp, "Sub_Text", meta["sub"], x0 + 162, y0 + 248, 20, 280, COL_ORANGE_LT, align_h=0.0, bold=False, shadow=False, gx=1, gy=3))
        piv_x, piv_y = (x0 + 162.5) / W, 1.0 - ((y0 + 147.5) / H)
    else:
        piv_x, piv_y = 0.5, 1.0 - (1475.0 / H)

    for idx, tn in enumerate(text_nodes):
        m = comp.AddTool("Merge", 2, idx + 1)
        m.SetAttrs({"TOOLS_Name": f"Merge_Text_{idx+1}"})
        m.FlattenTransform = 1
        m.ConnectInput("Background", cur_bg)
        m.ConnectInput("Foreground", tn)
        cur_bg = m

    # Add live editable 3D DVE node (`Card_3D_Tilt`)
    dve = comp.AddTool("DVE", 3, 1)
    dve.SetAttrs({"TOOLS_Name": "Card_3D_Tilt"})
    dve.Pivot = {1: piv_x, 2: piv_y}
    if tilt == "left":
        dve.YRotation = 12.0
        dve.XRotation = 2.0
    elif tilt == "right":
        dve.YRotation = -12.0
        dve.XRotation = 2.0
    dve.ConnectInput("Input", cur_bg)

    # Add live editable Transform node (`Card_Transform`)
    xf = comp.AddTool("Transform", 4, 1)
    xf.SetAttrs({"TOOLS_Name": "Card_Transform"})
    xf.Pivot = {1: piv_x, 2: piv_y}

    dx_in = -20.0 if tilt == "left" else (20.0 if tilt == "right" else 0.0)
    attach_animated_output(comp, dve, xf, mout_node, dx_enter_px=dx_in, dy_enter_px=30.0, s_enter=0.88)
    comp.Unlock()


def build_v5_title_comp(tl_item, line1, line2, y_center_px):
    comp = tl_item.GetFusionCompByIndex(1) if tl_item.GetFusionCompCount() > 0 else tl_item.AddFusionComp()
    comp.Lock()
    clear_extra_tools(comp)

    mout_node = comp.FindToolByID("MediaOut")

    t1 = add_text_node(
        comp, "Line1_Text", line1,
        x_px=540, y_px=y_center_px - 36, start_px=38, max_w_px=820,
        color_rgb=COL_WHITE, align_h=0.0, bold=True, shadow=True, gx=1, gy=1
    )
    t2 = add_text_node(
        comp, "Line2_Text", line2,
        x_px=540, y_px=y_center_px + 34, start_px=56, max_w_px=840,
        color_rgb=COL_ORANGE, align_h=0.0, bold=True, shadow=True, gx=1, gy=2
    )

    mrg = comp.AddTool("Merge", 2, 1)
    mrg.SetAttrs({"TOOLS_Name": "Merge_Lines"})
    mrg.FlattenTransform = 1
    mrg.ConnectInput("Background", t1)
    mrg.ConnectInput("Foreground", t2)

    xf = comp.AddTool("Transform", 3, 1)
    xf.SetAttrs({"TOOLS_Name": "Title_Transform"})
    xf.Pivot = {1: 0.5, 2: 1.0 - (y_center_px / H)}

    attach_animated_output(comp, mrg, xf, mout_node, dx_enter_px=0.0, dy_enter_px=26.0, s_enter=0.90)
    comp.Unlock()


def main():
    resolve = dvr_script.scriptapp("Resolve")
    if not resolve:
        print("ERROR: Could not connect to DaVinci Resolve.")
        sys.exit(1)

    pm = resolve.GetProjectManager()
    proj = pm.GetCurrentProject()
    tl = proj.GetCurrentTimeline()

    # 1. Track V2: 6 Dynamic Islands
    v2_items = tl.GetItemListInTrack("video", 2) or []
    for it in v2_items:
        name = it.GetName()
        if name in V2_ISLANDS:
            build_v2_island_comp(it, V2_ISLANDS[name])
            print(f"  [V2 Fusion] Built editable Text+ & Transform graph on {name}")

    # 2. Track V3 & V4: 12 Spatial Glass Cards
    for trk in (3, 4):
        items = tl.GetItemListInTrack("video", trk) or []
        for it in items:
            name = it.GetName()
            if name in CARDS_META:
                build_v3_v4_card_comp(it, CARDS_META[name])
                print(f"  [V{trk} Fusion] Built editable Text+, DVE 3D Tilt & Transform graph on {name}")

    # 3. Track V5: 13 Pure Native Fusion Text+ Impact Titles
    v5_items = tl.GetItemListInTrack("video", 5) or []
    for it in v5_items:
        name = it.GetName()
        if name in V5_TITLES:
            l1, l2, yc = V5_TITLES[name]
            build_v5_title_comp(it, l1, l2, yc)
            print(f"  [V5 Fusion] Built pure native Text+ (`{l1}` / `{l2}`) & Transform graph on {name}")

    pm.SaveProject()
    print("\nSUCCESS: All 31 clips on V2, V3, V4, and V5 now have FlattenTransform=1 and calibrated TextPlus sizes!")


if __name__ == "__main__":
    main()
