"""A rendereléshez kellő BodyParts3D-modellek letöltése (részleges klón: csak a felsorolt fájlok jönnek le).

python render/fetch_models.py            # minden beállítófájlhoz + a teljes csontvázhoz
"""
import json
import pathlib
import subprocess

import skeleton

HERE = pathlib.Path(__file__).parent
REPO = "https://github.com/Kevin-Mattheus-Moerman/BodyParts3D"
DIR = HERE / "bodyparts3d"
STL = "assets/BodyParts3D_data/stl"


def needed():
    ids = {i for models, _ in skeleton.BONES.values() for i in models}
    for f in (HERE / "muscles").glob("*.json"):
        for h in json.loads(f.read_text(encoding="utf-8")).get("heads", []):
            ids |= set(h["models"])
    return sorted(ids)


if __name__ == "__main__":
    if not (DIR / ".git").exists():
        subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", "--depth", "1", REPO, str(DIR)], check=True)
    miss = [f"{STL}/{i}.stl" for i in needed() if not (DIR / STL / f"{i}.stl").exists()]
    if miss:
        subprocess.run(["git", "-C", str(DIR), "checkout", "HEAD", "--", *miss], check=True)
    print(f"{len(needed())} modell megvan, ebből most letöltve: {len(miss)}")
