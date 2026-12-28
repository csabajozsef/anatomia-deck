# 3D-s ábrák

Minden ábra a BodyParts3D csont- és izommodelljeiből készül (© DBCLS, CC BY-SA 2.1 JP). Anatómiát nem rajzolunk: az eredés és a tapadás foltja ott van, ahol az izom modellje a csontéhoz ér.

```bash
python3.13 -m venv render/.venv && render/.venv/bin/python -m ensurepip   # bpy 5.1.2, numpy, scipy, pillow
render/.venv/bin/python render/fetch_models.py                            # modellek (csak a szükségesek)
render/.venv/bin/python render/scene.py --preview render/muscles/<izom>.json   # 3 képkocka: render/out/<izom>/
render/.venv/bin/python render/sheet.py lap.png <izom> …                  # áttekintő lap az előnézetekből
render/.venv/bin/python render/scene.py render/muscles/<izom>.json        # végleges: site/frames/<izom>/
render/.venv/bin/python render/stale.py --stamp                           # ujjlenyomat + index.json
```

A `render.yml` workflow a `lab` ágon ugyanezt teszi a megváltozott beállítófájlokkal. Átnézés: `/labor/abrak.html`.

## A fájlok

- `skeleton.py` – csontok, feliratok, ízületek: a szögekből csontonként egy elmozdulás.
- `deform.py` – az izom alakváltása: a két vége a csonttal megy, az ín hossza állandó, a rövidülő has vastagszik, a csontból kitolódik.
- `scene.py` – jelenet, kamera, kép, jelölők és feliratok (`figure.json`).

## Beállítófájl

| Mező | Jelentés |
|---|---|
| `muscle`, `hu`, `motion_hu` | latin és magyar név, a mozgás neve |
| `motion` | szög: `[kezdet, vég]`; kulcsok: `skeleton.py`, `Skeleton.transforms` |
| `pose` | a mozgás alatt állandó szögek |
| `static: true` | egyetlen állókép, mozgás nélkül |
| `bones` | a látható csontok vagy csontcsoportok (`skeleton.SETS`) |
| `heads[]` | fejenként: `models`, `origin`, `insertion` (csontok), feliratok (`org_hu/la`, `ins_hu/la`) |
| `heads[].tendon` | `[alsó, felső]`: e két érték között izomhas, azon kívül ín (0 = eredés, 1 = tapadás) |
| `heads[].limits` | `origin_z`, `insertion_z`, `origin_x`, `insertion_x`: hol számítson az érintkezés (mm) |
| `heads[].tol`, `grip`, `bulge` | érintkezési távolság; a mereven mozgó vég aránya; vastagodás mértéke |
| `heads[].origin_mark`, `insertion_mark` | melyik csontnál legyen az E, illetve a T jel |
| `heads[].marker: false` | jel nélküli részlet |
| `camera` | `az` (0 elöl, 90 jobb oldal, 180 hátul), `el`, `fill`, `focus`, `shift`, `name` |
| `mini_on` | a kis figurán hol legyen a színes izom (`site/js/mini.js`) |

Nem csontos végek: `@linea` (fehér vonal), `@low:<csont>` (az izom alsó vége a csonttal együtt), `@low:<csont>~` (csak elmozdul vele, nem fordul).

A `biceps-brachii` az első, kézzel beállított izom: a képei a régi szkripttel készültek (git-előzmény), a beállítófájlja csak emlékeztető.
