"""
photo-to-blender/download_assets.py — CC0 Poly Haven Asset Fetcher for Photo-to-Blender Scenes.

Downloads matched 2K PBR texture scans, indoor HDRI lighting, and photogrammetry glTF models
from the public CC0 Poly Haven API into photo-to-blender/assets/ (git-ignored).
"""

import json
import sys
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
HEADERS = {"User-Agent": "visual-agent-loop-blender/1.0"}


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def download_file(url: str, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return False
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as resp:
        dest.write_bytes(resp.read())
    return True


def fetch_hdri(asset_id: str, res: str = "2k"):
    files = fetch_json(f"https://api.polyhaven.com/files/{asset_id}")
    hdr_info = files.get("hdri", {}).get(res, {}).get("hdr")
    if not hdr_info:
        raise RuntimeError(f"HDRI {asset_id} ({res}) not found")
    dest = ASSETS_DIR / "hdri" / f"{asset_id}_{res}.hdr"
    fresh = download_file(hdr_info["url"], dest)
    print(f"  [HDRI] {asset_id} -> {dest.name} ({'downloaded' if fresh else 'cached'})")
    return dest


def fetch_texture(asset_id: str, res: str = "2k", maps=("Diffuse", "nor_gl", "Rough")):
    files = fetch_json(f"https://api.polyhaven.com/files/{asset_id}")
    out_dir = ASSETS_DIR / "textures" / asset_id
    saved = []
    for m_key in maps:
        m_obj = files.get(m_key, {}).get(res, {})
        fmt = m_obj.get("jpg") or m_obj.get("png")
        if not fmt:
            continue
        ext = "jpg" if "jpg" in m_obj else "png"
        dest = out_dir / f"{m_key.lower()}.{ext}"
        fresh = download_file(fmt["url"], dest)
        saved.append(f"{dest.name}({'new' if fresh else 'cached'})")
    print(f"  [PBR]  {asset_id} -> {', '.join(saved)}")


def fetch_gltf_model(asset_id: str, res: str = "1k"):
    files = fetch_json(f"https://api.polyhaven.com/files/{asset_id}")
    g_obj = files.get("gltf", {}).get(res, {}).get("gltf")
    if not g_obj:
        raise RuntimeError(f"glTF {asset_id} ({res}) not found")
    out_dir = ASSETS_DIR / "models" / asset_id
    main_dest = out_dir / f"{asset_id}_{res}.gltf"
    fresh_main = download_file(g_obj["url"], main_dest)
    inc = g_obj.get("include", {})
    extra_cnt = 0
    for rel_path, info in inc.items():
        if download_file(info["url"], out_dir / rel_path):
            extra_cnt += 1
    print(f"  [GLTF] {asset_id} -> {main_dest.name} ({'new' if fresh_main else 'cached'}, +{extra_cnt} deps)")


def main():
    print("Downloading CC0 Poly Haven assets for Photo-to-Blender workspace scenes...")
    # 1. Soft studio indoor HDRI
    fetch_hdri("brown_photostudio_02", "2k")

    # 2. Scanned 2K PBR Materials (walnut, leather, plaster, acoustic felt + Desk-3 oak, oak floor, wool rug, linen curtain, concrete)
    fetch_texture("natural_walnut_veneer", "2k", ("Diffuse", "nor_gl", "Rough"))
    fetch_texture("leather_white", "2k", ("nor_gl", "Rough"))
    fetch_texture("painted_plaster_wall", "2k", ("Diffuse", "nor_gl", "Rough"))
    fetch_texture("fabric_pattern_07", "2k", ("nor_gl", "Rough"))
    fetch_texture("oak_veneer_01", "2k", ("Diffuse", "nor_gl", "Rough"))
    fetch_texture("laminate_floor_02", "2k", ("Diffuse", "nor_gl", "Rough"))
    fetch_texture("wool_boucle", "2k", ("Diffuse", "nor_gl", "Rough"))
    fetch_texture("rough_linen", "2k", ("Diffuse", "nor_gl", "Rough"))
    fetch_texture("brushed_concrete", "2k", ("Diffuse", "nor_gl", "Rough"))

    # 3. Photogrammetry 3D glTF Props (tropical leaf plant, succulents, stationery pens)
    fetch_gltf_model("calathea_orbifolia_01", "1k")
    fetch_gltf_model("potted_plant_04", "1k")
    fetch_gltf_model("cheiridopsis_succulent", "1k")
    fetch_gltf_model("stationery_supplies", "1k")

    print("ASSETS_READY: photo-to-blender/assets/")


if __name__ == "__main__":
    main()
