#!/usr/bin/env python3
"""Build an offline HTML picker to look through photos and videos and tag them Use / Ref / Avoid with notes.

One self-contained HTML page (plus a thumbnail folder next to it) that opens from disk, no server needed.
The human clicks through the archive, tags each item with keys 1/2/3 (0 clears), writes notes, and presses
"Export JSON" to hand the choices back to the agent. Choices are kept in the browser (localStorage) until then.

- Photos: every image in --src; videos: files matching --videos-glob, with a poster frame from the middle.
- --captions: optional JSON with a description per file, {"name.jpg": "text"} or
  {"name.jpg": {"description": "...", "taken": "2026-05-04 09:12"}} (also accepted under a "photos" key).
- --preset: optional JSON {"name.jpg": {"tag": "use|ref|avoid", "note": "..."}} with the agent's suggestions;
  the page starts from them and "Reset to suggestions" goes back to them.
- Thumbnails go to <out stem>_thumbs/ next to the page; originals are never touched, the page links to them
  with relative paths (keep the page and the source folder on the same drive).
- --proxy makes small H.264 preview copies for videos a browser cannot play (e.g. HEVC phone footage).

Exported JSON: {"title", "exported", "choices": {"name.jpg": {"tag": "use", "note": "..."}}}.
Requires Pillow; ffmpeg and ffprobe on PATH only for videos.
"""
import argparse
import html
import json
import os
import subprocess
import sys
from pathlib import Path

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}

PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>__TITLE__ - picker</title>
<style>
:root{--bg:#111;--card:#1c1c1c;--fg:#eee;--mut:#999;--use:#2e9d55;--ref:#3a7bd5;--avoid:#c0392b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:14px system-ui,Segoe UI,sans-serif}
header{position:sticky;top:0;z-index:5;background:#000d;padding:10px 14px;display:flex;gap:10px;flex-wrap:wrap;align-items:center;border-bottom:1px solid #333}
header h1{font-size:16px;margin:0 10px 0 0}input,select,button{background:#222;color:var(--fg);border:1px solid #444;border-radius:6px;padding:6px 9px;font:inherit}
button{cursor:pointer}button:hover{border-color:#888}.count,.help{color:var(--mut)}.help{font-size:12px}
main{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px;padding:14px}
.card{background:var(--card);border-radius:10px;overflow:hidden;border:3px solid transparent;display:flex;flex-direction:column}
.card.use{border-color:var(--use)}.card.ref{border-color:var(--ref)}.card.avoid{border-color:var(--avoid);opacity:.55}
.thumb{position:relative;background:#000;aspect-ratio:4/3;display:flex;align-items:center;justify-content:center;cursor:zoom-in}
.thumb img{max-width:100%;max-height:100%;object-fit:contain}
.badge{position:absolute;top:6px;left:6px;background:#000b;padding:2px 7px;border-radius:5px;font-size:12px}
.meta{padding:8px 10px;font-size:12px;color:var(--mut)}.meta b{color:var(--fg);font-weight:600}.desc{margin-top:4px;color:#ccc}
.btns{display:flex;gap:6px;padding:0 10px 8px}.btns button{flex:1;padding:5px 0}
.btns .on.use{background:var(--use)}.btns .on.ref{background:var(--ref)}.btns .on.avoid{background:var(--avoid)}
textarea{margin:0 10px 10px;background:#111;color:var(--fg);border:1px solid #333;border-radius:6px;padding:5px;font:12px inherit;resize:vertical;min-height:30px}
#view{position:fixed;inset:0;background:#000e;z-index:10;display:none;align-items:center;justify-content:center;flex-direction:column;gap:10px}
#view img,#view video{max-width:96vw;max-height:84vh}#view .bar{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
</style></head><body>
<header><h1>__TITLE__</h1>
<input id="q" placeholder="search names and descriptions" size="28">
<select id="fkind"><option value="">photos + videos</option><option value="photo">photos</option><option value="video">videos</option></select>
<select id="ftag"><option value="">all tags</option><option value="use">use</option><option value="ref">ref</option><option value="avoid">avoid</option><option value="none">untagged</option></select>
<button id="exp">Export JSON</button><button id="imp">Import</button><input type="file" id="file" accept=".json" hidden>
<button id="reset" title="drop your choices, go back to the suggestions">Reset to suggestions</button>
<span class="count" id="count"></span>
<span class="help">Click a picture to open it. In the viewer: left/right = previous/next, 1 use, 2 ref, 3 avoid, 0 clear, Esc close.</span></header>
<main id="grid"></main>
<div id="view"><div id="vbox"></div><div class="bar"><span id="vname"></span>
<button data-t="use">Use (1)</button><button data-t="ref">Ref (2)</button><button data-t="avoid">Avoid (3)</button><button data-t="">Clear (0)</button><button id="vclose">Close (Esc)</button></div></div>
<script>
const ITEMS=__ITEMS__, PRESET=__PRESET__, KEY="picker:"+__KEY__;
let st=JSON.parse(localStorage.getItem(KEY)||"null")||structuredClone(PRESET);
const save=()=>localStorage.setItem(KEY,JSON.stringify(st));
const esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const g=document.getElementById("grid");let shown=[],cur=-1;
function card(it){const s=st[it.id]||{};const d=document.createElement("div");d.className="card "+(s.tag||"");
d.innerHTML=`<div class="thumb"><img loading="lazy" src="${esc(it.thumb)}"><span class="badge">${it.kind==="video"?"video ":""}${esc(it.n)}</span></div>
<div class="meta"><b>${esc(it.id)}</b> ${esc(it.when)}<div class="desc">${esc(it.desc)}</div></div>
<div class="btns">${["use","ref","avoid"].map(t=>`<button data-t="${t}" class="${s.tag===t?"on "+t:""}">${t[0].toUpperCase()+t.slice(1)}</button>`).join("")}</div>
<textarea placeholder="note (e.g. crop to 16:9; good light for the kitchen)">${esc(s.note)}</textarea>`;
d.querySelector(".thumb").onclick=()=>openView(shown.indexOf(it));
d.querySelectorAll(".btns button").forEach(b=>b.onclick=()=>setTag(it.id,b.dataset.t));
d.querySelector("textarea").oninput=e=>{(st[it.id]=st[it.id]||{}).note=e.target.value;save()};return d}
function setTag(id,t){const s=(st[id]=st[id]||{});s.tag=(s.tag===t||!t)?"":t;save();render();if(cur>=0)openView(cur)}
function render(){const q=document.getElementById("q").value.toLowerCase(),fk=fkind.value,ft=ftag.value;
shown=ITEMS.filter(it=>(!fk||it.kind===fk)&&(!q||(it.id+" "+it.desc).toLowerCase().includes(q))&&
(!ft||(ft==="none"?!(st[it.id]||{}).tag:(st[it.id]||{}).tag===ft)));
g.replaceChildren(...shown.map(card));const c={use:0,ref:0,avoid:0};Object.values(st).forEach(s=>s.tag&&c[s.tag]++);
count.textContent=`${shown.length} shown | use ${c.use} | ref ${c.ref} | avoid ${c.avoid}`}
function openView(i){if(i<0||i>=shown.length)return;cur=i;const it=shown[i],s=st[it.id]||{};
vbox.innerHTML=it.kind==="video"?`<video src="${esc(it.full)}" controls autoplay></video>`:`<img src="${esc(it.full)}">`;
vname.textContent=`${it.n} | ${it.id} | ${s.tag||"untagged"} | ${it.desc||""}`.slice(0,220);view.style.display="flex"}
function closeView(){view.style.display="none";vbox.innerHTML="";cur=-1}
view.querySelectorAll(".bar button[data-t]").forEach(b=>b.onclick=()=>setTag(shown[cur].id,b.dataset.t));vclose.onclick=closeView;
document.addEventListener("keydown",e=>{if(cur<0||e.target.tagName==="TEXTAREA")return;
if(e.key==="Escape")closeView();else if(e.key==="ArrowRight")openView(cur+1);else if(e.key==="ArrowLeft")openView(cur-1);
else if(["1","2","3","0"].includes(e.key)){const t={"1":"use","2":"ref","3":"avoid","0":""}[e.key];
(st[shown[cur].id]=st[shown[cur].id]||{}).tag=t;save();render();openView(cur)}});
["q","fkind","ftag"].forEach(id=>document.getElementById(id).oninput=render);
exp.onclick=()=>{const out={title:__KEY__,exported:new Date().toISOString(),
choices:Object.fromEntries(Object.entries(st).filter(([k,v])=>v.tag||v.note))};
const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([JSON.stringify(out,null,1)],{type:"application/json"}));
a.download="choices.json";a.click()};
imp.onclick=()=>file.click();file.onchange=async()=>{const j=JSON.parse(await file.files[0].text());st=j.choices||j;save();render()};
reset.onclick=()=>{if(confirm("Drop your choices and go back to the suggested tags?")){st=structuredClone(PRESET);save();render()}};
render();
</script></body></html>"""


def to_js(obj) -> str:
    """JSON safe to embed inside a <script> element."""
    return json.dumps(obj, ensure_ascii=True).replace("</", "<\\/")


def link(target: Path, base: Path) -> str:
    try:
        return Path(os.path.relpath(target.resolve(), base.resolve())).as_posix()
    except ValueError:                     # different drive on Windows
        print(f"note: {target.name} is on another drive; linking it by absolute file URL", file=sys.stderr)
        return target.resolve().as_uri()


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def main():
    ap = argparse.ArgumentParser(
        description="Build an offline HTML page to tag photos and videos Use / Ref / Avoid, with notes.",
        epilog="Example: python tools/make_picker.py --src refs/harbour_shoot --out review/picker/harbour.html "
               "--title \"Harbour shoot\"")
    ap.add_argument("--src", required=True, help="folder with photos and/or videos")
    ap.add_argument("--out", required=True, help="output HTML file")
    ap.add_argument("--title", default="Picker", help="page title; also the key the browser stores choices under")
    ap.add_argument("--captions", help="JSON with a description (and time taken) per file")
    ap.add_argument("--preset", help="JSON with suggested tags and notes per file")
    ap.add_argument("--videos-glob", default="*.mp4", help="which files are videos (default: *.mp4)")
    ap.add_argument("--no-videos", action="store_true", help="photos only")
    ap.add_argument("--thumb", type=int, default=480, help="thumbnail size in pixels (default: 480)")
    ap.add_argument("--proxy", action="store_true", help="make small H.264 preview copies of videos (720p, CRF 26)")
    ap.add_argument("--ffmpeg", default="ffmpeg", help="ffmpeg executable (default: on PATH)")
    ap.add_argument("--ffprobe", default="ffprobe", help="ffprobe executable (default: on PATH)")
    a = ap.parse_args()

    from PIL import Image, ImageOps

    src, out = Path(a.src), Path(a.out)
    if not src.is_dir():
        sys.exit(f"not a folder: {src}")
    out.parent.mkdir(parents=True, exist_ok=True)
    thumbs = out.parent / f"{out.stem}_thumbs"
    thumbs.mkdir(exist_ok=True)
    caps = json.loads(Path(a.captions).read_text(encoding="utf-8")) if a.captions else {}
    caps = caps.get("photos", caps)
    preset = json.loads(Path(a.preset).read_text(encoding="utf-8")) if a.preset else {}

    items = []
    photos = sorted(p for p in src.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXT)
    for i, p in enumerate(photos, 1):
        t = thumbs / (p.stem + "_" + p.suffix.lower().lstrip(".") + ".jpg")
        if not t.exists():
            try:
                im = ImageOps.exif_transpose(Image.open(p)).convert("RGB")
            except Exception as e:  # noqa: BLE001
                print(f"skipped {p.name}: {e}", file=sys.stderr)
                continue
            im.thumbnail((a.thumb, a.thumb))
            im.save(t, format="JPEG", quality=82)
        c = caps.get(p.name, {})
        c = {"description": c} if isinstance(c, str) else c
        items.append({"id": p.name, "kind": "photo", "n": f"#{i:02d}", "thumb": link(t, out.parent),
                      "full": link(p, out.parent), "when": str(c.get("taken", "")),
                      "desc": str(c.get("description", ""))})
    videos = [] if a.no_videos else sorted(v for v in src.glob(a.videos_glob) if v.is_file())
    for v in videos:
        r = run([a.ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(v)])
        try:
            d = float(r.stdout.strip())
        except ValueError:
            print(f"skipped {v.name}: ffprobe could not read it", file=sys.stderr)
            continue
        if d < 1:
            continue
        t = thumbs / (v.stem + "_poster.jpg")
        if not t.exists():
            run([a.ffmpeg, "-y", "-v", "error", "-ss", f"{d / 2:.2f}", "-i", str(v), "-frames:v", "1",
                 "-vf", f"scale={a.thumb}:{a.thumb}:force_original_aspect_ratio=decrease", str(t)])
        full = link(v, out.parent)
        if a.proxy:
            px = thumbs / (v.stem + "_preview.mp4")
            if not px.exists():
                tmp = px.with_name(px.stem + ".part.mp4")
                vf = "scale='if(gt(iw,ih),-2,720)':'if(gt(iw,ih),720,-2)'"   # 720 on the short side, any orientation
                r = run([a.ffmpeg, "-y", "-v", "error", "-i", str(v), "-vf", vf, "-c:v", "libx264", "-crf", "26",
                         "-preset", "veryfast", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(tmp)])
                if r.returncode == 0:
                    os.replace(tmp, px)
                elif tmp.exists():
                    tmp.unlink()
            if px.exists():
                full = link(px, out.parent)
        c = caps.get(v.name, {})
        c = {"description": c} if isinstance(c, str) else c
        items.append({"id": v.name, "kind": "video", "n": f"{d:.0f}s", "thumb": link(t, out.parent), "full": full,
                      "when": str(c.get("taken", "")), "desc": str(c.get("description", ""))})

    page = (PAGE.replace("__TITLE__", html.escape(a.title)).replace("__KEY__", to_js(a.title))
            .replace("__ITEMS__", to_js(items)).replace("__PRESET__", to_js(preset)))
    tmp = out.with_name(out.name + ".part")
    tmp.write_text(page, encoding="utf-8")
    os.replace(tmp, out)
    print(f"{len(items)} items -> {out.as_posix()} (thumbnails in {thumbs.name}/)")


if __name__ == "__main__":
    main()
