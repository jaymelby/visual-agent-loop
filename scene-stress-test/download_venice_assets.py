import json
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "visual-agent-loop/1.0"}


def fetch_json(url: str):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def download_file(url: str, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        print(f"  [cached] {dest.relative_to(BASE_DIR)} ({dest.stat().st_size // 1024} KB)")
        return
    req = urllib.request.Request(url, headers=UA)
    data = urllib.request.urlopen(req, timeout=60).read()
    dest.write_bytes(data)
    print(f"  [saved]  {dest.relative_to(BASE_DIR)} ({len(data) // 1024} KB)")


def download_hdri(asset_id: str, res: str = "2k"):
    print(f"Fetching HDRI: {asset_id} ({res})")
    files = fetch_json(f"https://api.polyhaven.com/files/{asset_id}")
    hdr = files["hdri"][res]["hdr"]
    download_file(hdr["url"], ASSETS_DIR / "hdri" / f"{asset_id}_{res}.hdr")


def download_pbr_texture(asset_id: str, res: str = "2k"):
    print(f"Fetching PBR texture: {asset_id} ({res})")
    files = fetch_json(f"https://api.polyhaven.com/files/{asset_id}")
    out_dir = ASSETS_DIR / "textures" / asset_id
    for map_key, fname in [
        ("Diffuse", "diff.jpg"),
        ("nor_gl", "nor_gl.jpg"),
        ("Rough", "rough.jpg"),
    ]:
        if map_key in files and res in files[map_key]:
            entry = files[map_key][res].get("jpg") or files[map_key][res].get("png")
            if entry:
                ext = ".png" if entry["url"].endswith(".png") else ".jpg"
                download_file(entry["url"], out_dir / (fname.rsplit(".", 1)[0] + ext))


def download_gltf_model(asset_id: str, res: str = "1k"):
    print(f"Fetching glTF model: {asset_id} ({res})")
    files = fetch_json(f"https://api.polyhaven.com/files/{asset_id}")
    g = files["gltf"][res]["gltf"]
    out_dir = ASSETS_DIR / "models" / asset_id
    gltf_name = Path(g["url"]).name
    download_file(g["url"], out_dir / gltf_name)
    for rel_path, info in g.get("include", {}).items():
        download_file(info["url"], out_dir / rel_path)


def main():
    download_hdri("vignaioli_night", "2k")
    download_pbr_texture("rough_plaster_brick", "2k")
    download_pbr_texture("worn_mossy_plasterwall", "2k")
    download_pbr_texture("stone_wall_04", "2k")
    download_pbr_texture("cobblestone_01", "2k")
    download_gltf_model("street_lamp_02", "1k")
    download_gltf_model("street_lamp_01", "1k")
    download_gltf_model("Lantern_01", "1k")
    download_gltf_model("potted_plant_01", "1k")
    download_gltf_model("outdoor_table_chair_set_01", "1k")
    download_gltf_model("wine_barrel_01", "1k")
    print("\nALL_VENICE_CC0_ASSETS_READY!")


if __name__ == "__main__":
    main()
