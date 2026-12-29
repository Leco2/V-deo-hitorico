"""
Descobre automaticamente as URLs oficiais nos catálogos CC0 do MakeHuman Community
(`makehuman_system_assets` + `skins01` + `skins02`) e baixa as texturas reais de pele
humana africana, sobrancelhas, cílios e olhos diretamente para `assets_3d/mpfb2_skins/`.
"""
import re
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "assets_3d" / "mpfb2_skins"
UA = {"User-Agent": "OyoHistoricalDocPipeline/1.0"}

PAGES = [
    ("makehuman_system_assets", "https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html"),
    ("skins02", "https://static.makehumancommunity.org/assets/assetpacks/skins02.html"),
    ("skins01", "https://static.makehumancommunity.org/assets/assetpacks/skins01.html"),
]


def resolve_zip_urls(page_url):
    req = urllib.request.Request(page_url, headers=UA)
    html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", errors="ignore")
    urls = re.findall(r"https?://[^\s\"'<>]+\.zip", html)
    return list(dict.fromkeys(urls))


def download_and_extract(name, page_url):
    target_dir = OUT_DIR / name
    marker = target_dir / ".extracted_ok"
    if marker.exists():
        print(f"  [SKIN OK] {name} já extraído em {target_dir}", flush=True)
        return True
    urls = resolve_zip_urls(page_url)
    print(f"  [SKIN URLS] {name}: {urls}", flush=True)
    if not urls:
        return False

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = OUT_DIR / f"{name}.zip"
    if not zip_path.exists() or zip_path.stat().st_size < 10000:
        for u in urls:
            try:
                print(f"  [SKIN DL] {u} ...", flush=True)
                req = urllib.request.Request(u, headers=UA)
                with urllib.request.urlopen(req, timeout=180) as r:
                    data = r.read()
                zip_path.write_bytes(data)
                print(f"  [SKIN DL OK] {name}.zip ({len(data)/1048576:.1f} MB)", flush=True)
                break
            except Exception as e:
                print(f"  [WARN] Falhou {u}: {e}", flush=True)

    if not zip_path.exists() or zip_path.stat().st_size < 10000:
        return False

    target_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(target_dir)
    zip_path.unlink(missing_ok=True)
    marker.write_text("ok", encoding="utf-8")
    print(f"  [SKIN EXTRACTED] {target_dir}", flush=True)
    return True


def main():
    for name, page_url in PAGES:
        try:
            download_and_extract(name, page_url)
        except Exception as e:
            print(f"  [ERR] {name}: {e}", flush=True)
    found = sorted(
        p for p in OUT_DIR.rglob("*")
        if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".mhmat")
        and any(k in str(p).lower() for k in ("african", "dark", "black", "eyebrow", "eyelash", "brown_eye"))
    )
    print(f"✓ Total de arquivos de pele africana/faciais encontrados: {len(found)}", flush=True)
    for p in found[:45]:
        print("   ", p.relative_to(OUT_DIR), flush=True)


if __name__ == "__main__":
    main()
