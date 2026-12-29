"""
Baixa automaticamente o pacote fotogramétrico CC0 2K do Poly Haven (texturas PBR, modelos 3D
escaneados africanos de Namaqualand, raízes, capim e HDRI solar) para `assets_3d/polyhaven/`.
Idempotente: pula arquivos já baixados (ideal para rodar local e com cache no GitHub Actions).
"""
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "assets_3d" / "polyhaven"
UA = {"User-Agent": "OyoHistoricalDocPipeline/1.0"}

TEXTURES = [
    # --- PEDRA, ALVENARIA, REBOCO DESCASCANDO E RUÍNAS ---
    "plastered_stone_wall",      # Parede de pedra com reboco descascando real!
    "rustic_stone_wall_02",      # Alvenaria rústica de pedra com juntas profundas!
    "rough_block_wall",          # Blocos brutos de pedra erodidos!
    "stone_wall",                # Parede de pedra natural!
    "sandstone_cracks",          # Rachaduras profundas em pedra arenítica!
    "rock_boulder_cracked",      # Pedra rachada para fundações e blocos!
    "rock_face_03",              # Face rochosa escarpada!
    "rock_pitted_mossy",         # Rocha corroída com líquen/musgo!
    "cliff_side",                # Granito africano real (Namaqualand)!
    # --- TERRA VERMELHA LATERÍTICA E BARRO RACHADO ---
    "red_laterite_soil_stones",  # Solo vermelho laterítico real com pedregulhos!
    "cracked_red_ground",        # Barro vermelho rachado!
    "red_plaster_weathered",     # Reboco/barro terracota desgastado!
    "red_mud_stones",            # Barro vermelho com pedras incrustadas!
    "dry_ground_01",             # Solo seco da savana!
    # --- MADEIRA GASTA, CASCA E RAÍZES ---
    "bark_brown_02",             # Casca orgânica profunda de raízes/troncos!
    "fever_tree_bark",           # Casca de árvore africana (Fever Tree)!
    "knotted_pine_bark",         # Casca nodosa e rachada!
    "rough_wood",                # Madeira dura áspera para pilares Opón e lanças!
    "weathered_brown_planks",    # Madeira envelhecida e lascada!
    # --- METAL ARRANHADO, COURO MARCADO E TECIDOS DE TEAR (PERSONAGENS E ARMAS!) ---
    "metal_plate_02",            # Metal arranhado/gasto (arranhaduras contra a luz!)
    "rusty_metal_04",            # Ferro batido oxidado e marcado!
    "rust_coarse_01",            # Oxidação e micro-imperfeições metálicas!
    "leather_red_02",            # Couro curtido envelhecido com vincos e marcas!
    "leather_white",             # Couro cru para escudos Ẹṣọ́!
    "hessian_380",               # Tecido rústico de trama grossa (armadura Lifidi)!
    "rough_linen",               # Algodão/linho artesanal (Aṣọ Òkè e faixas)!
    "fabric_pattern_07",         # Tecido estampado/trançado artesanal!
]

MODELS = [
    "namaqualand_cliff_01",      # Afloramento rochoso africano (Òkè Ajaka)!
    "namaqualand_cliff_02",      # Segundo afloramento rochoso africano!
    "namaqualand_boulder_02",    # Matacões / blocos rochosos africanos!
    "namaqualand_boulder_03",    # Matacões / escombros rochosos!
    "rock_moss_set_01",          # Pedras/escombros com musgo e textura real!
    "pine_roots",                # Raízes gigantes escaneadas reais!
    "searsia_burchellii",        # Árvore/arbusto africano real da savana!
    "wild_rooibos_bush",         # Arbusto seco africano!
    "grass_medium_01",           # Touceiras de capim real escaneado!
    "grass_bermuda_01",          # Capim baixo/médio de cobertura!
    "dead_tree_trunk",           # Tronco morto / galho caído escaneado!
    "dry_branches_medium_01",    # Galhos secos espalhados no solo!
    "bark_debris_01",            # Detritos de casca/folhas secas no chão!
]

HDRIS = [
    "goegap_road",               # Céu africano real (Namaqualand golden hour)!
]


def fetch_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def download_file(url, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 1024:
        return False
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    dest.write_bytes(data)
    return True


def download_texture(asset_id, res="2k"):
    info = fetch_json(f"https://api.polyhaven.com/files/{asset_id}")
    tdir = OUT_DIR / "textures" / asset_id
    maps = {}
    # Poly Haven agrupa mapas como Diffuse, nor_gl, Rough, Displacement (ou arm/ao)
    for map_key in ("Diffuse", "nor_gl", "Rough", "Displacement", "AO", "arm"):
        if map_key not in info:
            continue
        res_block = info[map_key].get(res) or info[map_key].get("1k")
        if not res_block:
            continue
        fmt_block = res_block.get("jpg") or res_block.get("png") or res_block.get("exr")
        if not fmt_block:
            continue
        url = fmt_block["url"]
        fname = url.split("/")[-1]
        dest = tdir / fname
        downloaded = download_file(url, dest)
        maps[map_key] = str(dest.relative_to(OUT_DIR))
        status = "DL" if downloaded else "OK"
        print(f"  [TEX {status}] {asset_id}/{fname}", flush=True)
    (tdir / "manifest.json").write_text(json.dumps(maps, indent=2), encoding="utf-8")


def download_model(asset_id, res="2k"):
    info = fetch_json(f"https://api.polyhaven.com/files/{asset_id}")
    mdir = OUT_DIR / "models" / asset_id
    blend_block = (info.get("blend") or {}).get(res) or (info.get("blend") or {}).get("1k")
    if not blend_block or "blend" not in blend_block:
        print(f"  [WARN] {asset_id} sem pacote .blend", flush=True)
        return
    entry = blend_block["blend"]
    main_url = entry["url"]
    main_name = main_url.split("/")[-1]
    main_dest = mdir / main_name
    dl = download_file(main_url, main_dest)
    print(f"  [MOD {'DL' if dl else 'OK'}] {asset_id}/{main_name}", flush=True)
    # Baixa todas as texturas incluídas relativas ao .blend!
    for rel_inc, inc_info in (entry.get("include") or {}).items():
        inc_dest = mdir / rel_inc
        download_file(inc_info["url"], inc_dest)
    (mdir / "manifest.json").write_text(
        json.dumps({"blend": str(main_dest.relative_to(OUT_DIR))}, indent=2),
        encoding="utf-8",
    )


def download_hdri(asset_id, res="2k"):
    info = fetch_json(f"https://api.polyhaven.com/files/{asset_id}")
    hdir = OUT_DIR / "hdris" / asset_id
    h_block = (info.get("hdri") or {}).get(res) or (info.get("hdri") or {}).get("1k")
    if not h_block:
        return
    entry = h_block.get("exr") or h_block.get("hdr")
    url = entry["url"]
    fname = url.split("/")[-1]
    dest = hdir / fname
    dl = download_file(url, dest)
    print(f"  [HDR {'DL' if dl else 'OK'}] {asset_id}/{fname}", flush=True)
    (hdir / "manifest.json").write_text(
        json.dumps({"hdri": str(dest.relative_to(OUT_DIR))}, indent=2),
        encoding="utf-8",
    )


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("=== Baixando texturas PBR 2K CC0 (Poly Haven) ===", flush=True)
    for t in TEXTURES:
        download_texture(t, res="2k")
    print("=== Baixando modelos 3D escaneados 2K CC0 (Poly Haven) ===", flush=True)
    for m in MODELS:
        download_model(m, res="2k")
    print("=== Baixando HDRI africano 2K CC0 (Poly Haven) ===", flush=True)
    for h in HDRIS:
        download_hdri(h, res="2k")
    print("✓ Pacote fotogramétrico CC0 de Old Oyo pronto em:", OUT_DIR, flush=True)


if __name__ == "__main__":
    main()
