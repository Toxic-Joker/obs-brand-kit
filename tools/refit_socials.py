"""Swap re-rendered socials assets into a personal (Live) OBS collection without rebuilding it.

usage: python tools/refit_socials.py <collection.json> <new-assets-dir> [--dry-run]

For each source named "Socials Row" / "Socials Column" / "Socials Rotator" in the collection:
- copies the new file from <new-assets-dir> over the file the source points at;
- refits every scene item of it to the box the old file filled (row: scaled to fit inside the old box, centred in it;
  column: same height, centred, may grow sideways; rotator: same scale, keeps its left edge, or its right edge when it sits on the right half).
Positions and scales are rewritten in both absolute and relative (pos_rel/scale_rel) form, so items on the
vertical plugin canvas keep working. A .before-socials copy of the collection is written first.
Close OBS before running: OBS overwrites the collection file on exit.
"""
import json, os, shutil, struct, sys

NAMES = {"Socials Row": "socials_row.png", "Socials Column": "socials_col.png", "Socials Rotator": "socials_rotator.webm"}


def png_size(p):
    with open(p, "rb") as f:
        h = f.read(24)
    return struct.unpack(">II", h[16:24])


def webm_size(p):
    import subprocess
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                          "-of", "csv=p=0", p], capture_output=True, text=True, check=True).stdout.strip()
    w, h = out.split(",")[:2]
    return int(w), int(h)


def size(p):
    return png_size(p) if p.endswith(".png") else webm_size(p)


def set_xform(it, x, y, sx, sy):
    rw, rh = it["scale_ref"]["x"], it["scale_ref"]["y"]
    it["pos"] = {"x": float(x), "y": float(y)}
    it["pos_rel"] = {"x": (x - rw / 2) / (rh / 2), "y": (y - rh / 2) / (rh / 2)}
    it["scale"] = {"x": float(sx), "y": float(sy)}
    it["scale_rel"] = {"x": float(sx), "y": float(sy)}


def main():
    coll, new_dir = sys.argv[1], sys.argv[2]
    dry = "--dry-run" in sys.argv
    d = json.load(open(coll, encoding="utf-8"))
    files = {}
    for s in d["sources"]:
        if s["name"] in NAMES:
            cur = s["settings"].get("file") or s["settings"].get("local_file")
            new = os.path.join(new_dir, NAMES[s["name"]])
            if not cur or not os.path.exists(new):
                print("skip", s["name"], "(no file)"); continue
            files[s["name"]] = (cur, new, size(cur), size(new))
    report = []
    for s in d["sources"]:
        for it in (s.get("settings", {}).get("items") or []):
            if it["name"] not in files or it.get("bounds_type", 0) != 0 or it.get("rot", 0) != 0:
                continue
            _, _, (ow, oh), (nw, nh) = files[it["name"]]
            x, y = it["pos"]["x"], it["pos"]["y"]
            sx, sy = it["scale"]["x"], it["scale"]["y"]
            bw, bh = ow * sx, oh * sy  # the box the old asset filled on the canvas
            if it["name"] == "Socials Rotator":
                cw = it["scale_ref"]["x"]
                nx = x if x + bw / 2 < cw / 2 else x + bw - nw * sx
                set_xform(it, round(nx), y, sx, sy)
            elif it["name"] == "Socials Column":  # portrait canvas has room sideways: keep its height, centre it
                k = min(bh / nh, (it["scale_ref"]["x"] - 80) / nw)
                set_xform(it, round(x + (bw - nw * k) / 2, 1), round(y + (bh - nh * k) / 2, 1), k, k)
            else:
                k = min(bw / nw, bh / nh)
                set_xform(it, round(x + (bw - nw * k) / 2, 1), round(y + (bh - nh * k) / 2, 1), k, k)
            report.append(f"  {s['name'][:24]:24} {it['name']:16} box {bw:.0f}x{bh:.0f} at {x:.0f},{y:.0f} -> "
                          f"{nw * it['scale']['x']:.0f}x{nh * it['scale']['y']:.0f} at {it['pos']['x']:.0f},{it['pos']['y']:.0f}")
    print("\n".join(report))
    if dry:
        print("dry run: nothing written"); return
    shutil.copy2(coll, coll + ".before-socials")
    for name, (cur, new, _, _) in files.items():
        shutil.copy2(new, cur)
    tmp = coll + ".tmp"
    json.dump(d, open(tmp, "w", encoding="utf-8"), indent=4, ensure_ascii=False)
    os.replace(tmp, coll)
    print("ok", coll)


if __name__ == "__main__":
    main()
