#!/usr/bin/env python3
"""Browser animatic from the script data: index.html + shots.js, played in any browser, nothing to install.

For every shot the player shows the best picture that exists: the accepted clip, real footage, or the approved
first frame (<frames>/<SHOT>/<SHOT>_frame_APPROVED.png) with the planned camera move (motion.move: push, static,
panL, panR, tiltUp, tiltDown, with start/end scale s0/s1) done as a CSS transform. A shot without a frame yet gets
a placeholder card with its ID, title and action, so the film is watchable end to end from day one.
On top: the timed action beats (the prompt's event script, scaled from generated to edit seconds), stamps, name
cards and cards from the script, subtitles, and a scratch voice per line (the browser's speech synthesis, or the
line's "audio" recording). Music cues from the script play under it, ducked under speech and clips.
The side panel shows the shot's video prompt (Seedance 2.5 and 2.0 fast tabs) from prompts/video_prompts.json,
written by tools/build_script.py: the preview is the prompt, visualised, so approving one approves the other.

Outputs (default edit/animatic/): index.html (player, generated) and shots.js (window.FILM data, generated).
Paths inside shots.js are relative to the output folder.

Video seeking needs a server that answers HTTP Range requests (Python's plain http.server always sends the whole
file, so the player cannot jump inside a clip). --serve starts a small Range-aware server on 127.0.0.1 over --root.
Standard library only.
"""
import argparse
import html
import json
import os
import re
import sys
from pathlib import Path

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


def load_script(path):
    try:
        sc = json.loads(Path(path).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError) as e:
        sys.exit(f"cannot read script {path}: {e}")
    t = 0.0
    for s in sc.get("shots", []):
        s["start"] = round(t, 3)
        t += float(s["dur_s"])
    sc["total"] = round(t, 3)
    return sc


def rel(p, base):
    return Path(os.path.relpath(Path(p).resolve(), Path(base).resolve())).as_posix()


def build_data(sc, root, frames, out, prompts):
    chars = sc.get("characters", {})
    starts = {s["id"]: s["start"] for s in sc["shots"]}
    starts["END"] = sc["total"]
    shots, missing = [], []
    for s in sc["shots"]:
        sid, dur = s["id"], float(s["dur_s"])
        gen = float(s.get("gen_s") or dur)
        d = dict(id=sid, act=s.get("act", ""), title=s.get("title", ""), start=s["start"], dur=dur, kind=s["kind"],
                 loc=s.get("location", ""), tag=s.get("tag", ""), frame="", media="", media_in=0, src="slate",
                 pending=False, move=None, beats=[], lines=[], text=s.get("text", []),
                 action=(s.get("motion") or {}).get("goal") or s.get("action", ""))
        clip = frames / sid / f"{sid}_clip_APPROVED.mp4"
        frame = frames / sid / f"{sid}_frame_APPROVED.png"
        media = root / s["media"] if s.get("media") else None
        if s["kind"] == "CARD":
            d["src"] = "card"
        elif clip.is_file():
            d.update(src="clip", media=rel(clip, out))
        elif media and media.is_file() and media.suffix.lower() not in IMAGE_EXT:
            d.update(src="real", media=rel(media, out), media_in=float(s.get("media_in", 0)))
        elif frame.is_file():
            d.update(src="frame", frame=rel(frame, out))
        elif media and media.is_file():
            d.update(src="still", frame=rel(media, out))
        elif s.get("ref") and (root / s["ref"]).is_file():
            d.update(src="ref", frame=rel(root / s["ref"], out), pending=True)
        else:
            d.update(pending=True)
            missing.append(sid)
        mo = s.get("motion") or {}
        d["move"] = mo.get("move") or ({"cam": "push", "s0": 1.0, "s1": 1.06} if d["src"] in ("frame", "still", "ref") else None)
        k = dur / gen
        names = {c: v.get("name", c) for c, v in chars.items()}
        for j, (a, b, txt) in enumerate(mo.get("beats", [])):
            said = " ".join(f"{names.get(ln['who'], ln['who'])}: \"{ln['text']}\"" for ln in s.get("lines", [])
                            if int(ln.get("beat", 0)) == j)
            txt = txt.replace("{SAY}", said) if "{SAY}" in txt else (txt + " " + said).strip()
            d["beats"].append([round(a * k, 2), round(b * k, 2), " ".join(txt.split())])
        for ln in s.get("lines", []):
            if "at" in ln:
                at = float(ln["at"])
            elif mo.get("beats"):
                at = mo["beats"][int(ln.get("beat", 0))][0] * k + 0.3
            else:
                at = 0.3
            audio = rel(root / ln["audio"], out) if ln.get("audio") and (root / ln["audio"]).is_file() else ""
            d["lines"].append([ln["who"], ln.get("delivery", ""), ln["text"], round(at, 2), audio])
        p = prompts.get(sid, {})
        d["prompt25"], d["prompt20"] = p.get("prompt_25", ""), p.get("prompt_20", "")
        d["refs"] = [f"{r['label']}: {r['file']}" for r in p.get("refs", [])]
        shots.append(d)
    tracks = sc.get("music_tracks", {})
    cues = []
    for c in sc.get("cues", []):
        path = root / tracks.get(c["track"], c["track"])
        if c.get("from_shot") not in starts or c.get("to_shot") not in starts:
            continue
        a = max(0.0, starts[c["from_shot"]] + float(c.get("start_shift_s") or 0))
        cues.append(dict(cue=c.get("cue", ""), src=rel(path, out) if path.is_file() else "", a=a, b=starts[c["to_shot"]],
                         off=float(c.get("offset_in_track_s") or 0), gain=float(c.get("gain_db") or 0)))
    voices = {c: v.get("scratch_voice", {}) for c, v in chars.items()}
    film = dict(title=sc.get("title", "Untitled"), total=sc["total"], names={c: v.get("name", c) for c, v in chars.items()},
                voices=voices, cues=cues, shots=shots)
    return film, missing


SHOTS_JS = "// generated by tools/build_animatic.py - do not edit by hand\nwindow.FILM = /*FILM_JSON*/;\n"

INDEX_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<!-- generated by tools/build_animatic.py - do not edit by hand -->
<title>/*TITLE*/ - animatic</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root { --bg:#0e1113; --panel:#171b1f; --ink:#e8e4dc; --dim:#8b9096; --clip:#3f9c94; --frame:#5b7fb3; --real:#d39a3d; --none:#6b3a3a; --card:#555; --accent:#e8c46a; }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--ink); font:15px/1.45 system-ui, "Segoe UI", sans-serif; }
header { padding:12px 20px 0; } h1 { margin:0; font-size:20px; font-weight:600; } .note { color:var(--dim); font-size:13px; margin:4px 0 0; }
main { display:grid; grid-template-columns:minmax(0,1fr) 380px; gap:16px; padding:12px 20px 24px; }
@media (max-width:1100px) { main { grid-template-columns:1fr; } }
.stage { position:relative; width:100%; aspect-ratio:16/9; background:#000; overflow:hidden; border-radius:6px; }
.layer { position:absolute; inset:0; width:100%; height:100%; }
#img { object-fit:cover; transform-origin:50% 45%; will-change:transform; opacity:0; transition:opacity .3s; }
#vid { object-fit:cover; opacity:0; background:#000; } .on { opacity:1 !important; }
#ph { display:none; flex-direction:column; align-items:center; justify-content:center; text-align:center; padding:0 10%; background:#12161c; }
#ph.on { display:flex; } #ph b { font-size:clamp(14px,2vw,28px); } #ph span { color:var(--dim); font-size:clamp(11px,1.2vw,16px); margin-top:8px; }
.stamp { position:absolute; left:4%; top:6%; font:500 clamp(11px,1.6vw,22px)/1.25 Georgia, serif; text-shadow:0 1px 4px #000; opacity:0; transition:opacity .4s; white-space:pre-line; }
.caption { position:absolute; left:10%; right:10%; top:5%; text-align:center; background:rgba(0,0,0,.55); padding:6px; font-size:clamp(11px,1.4vw,20px); opacity:0; transition:opacity .3s; white-space:pre-line; }
.card { position:absolute; inset:0; display:flex; align-items:center; justify-content:center; text-align:center; padding:0 12%; font:400 clamp(13px,2vw,30px)/1.4 Georgia, serif; opacity:0; transition:opacity .5s; white-space:pre-line; }
.beat { position:absolute; left:3%; right:30%; top:14%; font:italic clamp(10px,1vw,14px)/1.35 system-ui, sans-serif; color:#ffe9a8; background:rgba(0,0,0,.45); padding:4px 8px; border-radius:4px; opacity:0; }
.sub { position:absolute; left:8%; right:8%; bottom:6%; text-align:center; font:500 clamp(12px,1.7vw,24px)/1.3 system-ui, sans-serif; text-shadow:0 0 4px #000, 0 0 4px #000; }
.sub .who { color:var(--accent); font-size:.7em; display:block; }
.label { position:absolute; left:8px; top:6px; font:12px Consolas, monospace; background:rgba(0,0,0,.5); padding:2px 6px; border-radius:3px; color:#ddd; }
.controls { display:flex; gap:10px; align-items:center; flex-wrap:wrap; margin-top:8px; font-size:13px; }
button { background:#262c32; color:var(--ink); border:1px solid #39424a; border-radius:4px; padding:4px 10px; cursor:pointer; }
.clock { font:13px Consolas, monospace; color:var(--dim); }
canvas.tl { width:100%; height:46px; margin-top:8px; cursor:pointer; display:block; }
.legend { font-size:12px; color:var(--dim); margin-top:4px; } .k { display:inline-block; width:10px; height:10px; margin:0 4px 0 10px; border-radius:2px; }
aside { background:var(--panel); border-radius:6px; padding:12px 14px; max-height:calc(100vh - 90px); overflow:auto; }
aside h2 { font-size:16px; margin:0 0 4px; } .meta { color:var(--dim); font-size:12px; margin-bottom:8px; }
ol.beats { padding-left:18px; margin:6px 0; font-size:13px; } ol.beats li.now { color:var(--accent); }
.tabs button.sel { border-color:var(--accent); }
pre { white-space:pre-wrap; font:12px/1.4 Consolas, monospace; background:#0f1215; padding:8px; border-radius:4px; }
</style>
</head>
<body>
<header>
  <h1>/*TITLE*/ <span style="color:var(--dim);font-weight:400">- browser animatic</span></h1>
  <p class="note">A preview of what each shot should do: approved frames with the planned camera move, accepted clips, real footage,
  placeholders for shots without a frame. Voices are a scratch text-to-speech unless a recording exists. Nothing here is generated.</p>
</header>
<main>
<section>
  <div id="stage" class="stage">
    <img id="img" class="layer" alt="">
    <video id="vid" class="layer" playsinline preload="auto"></video>
    <div id="ph" class="layer"><b id="phT"></b><span id="phS"></span></div>
    <div id="stamp" class="stamp"></div><div id="caption" class="caption"></div><div id="card" class="card"></div>
    <div id="beat" class="beat"></div><div id="sub" class="sub"></div><div id="label" class="label"></div>
  </div>
  <div class="controls">
    <button id="prev" title="Previous shot (Left)">&#9198;</button>
    <button id="play" title="Play / pause (Space)">&#9654;</button>
    <button id="next" title="Next shot (Right)">&#9197;</button>
    <span id="clock" class="clock">0:00 / 0:00</span>
    <label><input type="checkbox" id="optBeats" checked> action beats</label>
    <label><input type="checkbox" id="optVoice" checked> scratch voices</label>
    <label><input type="checkbox" id="optMusic" checked> music</label>
  </div>
  <canvas id="tl" class="tl" height="46"></canvas>
  <div class="legend"><span class="k" style="background:var(--clip)"></span>accepted clip <span class="k" style="background:var(--real)"></span>real footage
    <span class="k" style="background:var(--frame)"></span>approved frame + preview move <span class="k" style="background:var(--none)"></span>no frame yet
    <span class="k" style="background:var(--card)"></span>card</div>
</section>
<aside>
  <div id="head"></div>
  <ol id="beats" class="beats"></ol>
  <div id="lineBox" style="font-size:13px"></div>
  <div id="refs" class="meta"></div>
  <div class="tabs"><button id="t25" class="sel">Seedance 2.5</button> <button id="t20">2.0 fast</button></div>
  <pre id="prompt"></pre>
</aside>
</main>
<script src="shots.js"></script>
<script>
(() => {
  const F = window.FILM, S = F.shots, $ = id => document.getElementById(id);
  const img = $("img"), vid = $("vid"), tl = $("tl"), tctx = tl.getContext("2d");
  const opt = { beats: $("optBeats"), voice: $("optVoice"), music: $("optMusic") };
  let t = 0, playing = false, last = 0, cur = -1, tab = "25", spoken = new Set(), music = null, musicCue = null;
  const audioCache = {};
  const fmt = s => `${Math.floor(Math.max(0, s) / 60)}:${String(Math.floor(Math.max(0, s) % 60)).padStart(2, "0")}`;
  const ease = p => p < .5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2;
  const shotAt = x => { for (let i = S.length - 1; i >= 0; i--) if (x >= S[i].start) return i; return 0; };
  const esc = s => String(s).replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));

  function enter(i) {
    cur = i; const s = S[i]; spoken = new Set(); speechSynthesis.cancel();
    img.classList.remove("on"); vid.classList.remove("on"); $("ph").classList.remove("on");
    if (s.src === "clip" || s.src === "real") {
      const want = Math.max(0, t - s.start) + (s.media_in || 0);
      if (vid.dataset.src !== s.media) {
        vid.dataset.src = s.media; vid.src = s.media;
        vid.onloadedmetadata = () => { vid.currentTime = Math.max(0, t - S[cur].start) + (S[cur].media_in || 0); };  // a seek before load is lost
      } else vid.currentTime = want;
      vid.classList.add("on"); if (playing) vid.play().catch(() => { vid.muted = true; vid.play().catch(() => {}); });
    } else {
      vid.pause();
      if (s.frame) { img.src = s.frame; img.classList.add("on"); }
      else if (s.src !== "card") { $("phT").textContent = `${s.id}  ${s.title}`; $("phS").textContent = (s.pending ? "No frame yet. " : "") + (s.action || ""); $("ph").classList.add("on"); }
    }
    $("label").textContent = `${s.id} | ${{clip: "accepted clip", real: "real footage", frame: "approved frame, preview move", still: "still", ref: "stand-in photo", slate: "no frame yet", card: "card"}[s.src]}`;
    panel(s);
  }

  function camera(s, p) {
    const m = s.move || {}, e = ease(p), sc = (m.s0 || 1) + ((m.s1 || 1) - (m.s0 || 1)) * e;
    let x = 0, y = 0;
    if (m.cam === "panL") x = 3 - 6 * e; if (m.cam === "panR") x = -3 + 6 * e;
    if (m.cam === "tiltUp") y = 3 - 6 * e; if (m.cam === "tiltDown") y = -3 + 6 * e;
    return `translate(${x}%, ${y}%) scale(${sc})`;
  }

  function overlays(s, lt) {
    let stamp = "", cap = "", card = "";
    for (const e of s.text || []) {
      const a = e.at >= 0 ? e.at : s.dur + e.at, b = e.dur != null ? a + e.dur : s.dur;
      if (lt < a || lt >= b) continue;
      const txt = (e.lines || []).join("\n");
      if (e.style === "stamp" || e.style === "name") stamp = txt; else if (e.style === "caption") cap = txt; else card = txt;
    }
    $("stamp").textContent = stamp; $("stamp").style.opacity = stamp ? 1 : 0;
    $("caption").textContent = cap; $("caption").style.opacity = cap ? 1 : 0;
    $("card").textContent = card; $("card").style.opacity = card ? 1 : 0;
    let sub = "";
    for (const [who, , text, at] of s.lines || []) {
      const d = Math.max(1.4, text.split(" ").length / 2.4);
      if (lt >= at && lt < at + d) sub = `<span class="who">${esc(F.names[who] || who)}</span>${esc(text)}`;
      if (opt.voice.checked && playing && lt >= at && !spoken.has(at) && s.src !== "clip" && s.src !== "real") { spoken.add(at); speak(who, text, s.lines.find(l => l[3] === at)[4]); }
    }
    $("sub").innerHTML = sub;
    let bt = "";
    if (opt.beats.checked && s.src !== "clip" && s.src !== "real") for (const [a, b, x] of s.beats || []) if (lt >= a && lt < b) bt = `${a}-${b} s: ${x}`;
    $("beat").textContent = bt; $("beat").style.opacity = bt ? 1 : 0;
    document.querySelectorAll("#beats li").forEach((li, k) => { const b = s.beats[k]; li.classList.toggle("now", !!b && lt >= b[0] && lt < b[1]); });
    if (music && !music.paused) {                    // duck under speech and under clips with their own sound
      const g = Math.pow(10, (musicCue.gain || 0) / 20), target = (sub || s.src === "clip" || s.src === "real") ? .08 * g : .35 * g;
      music.volume = Math.max(0, Math.min(1, music.volume + (target - music.volume) * .06));
    }
  }

  function speak(who, text, audio) {
    if (audio) { new Audio(audio).play().catch(() => {}); return; }
    const v = F.voices[who] || {}, u = new SpeechSynthesisUtterance(text);
    const en = speechSynthesis.getVoices().filter(x => x.lang.startsWith("en"));
    const female = /zira|female|jenny|aria|susan|hazel|samantha|karen/i, male = /david|male|guy|mark|george|daniel|alex/i;
    const pick = v.gender === "female" ? en.find(x => female.test(x.name)) : v.gender === "male" ? en.find(x => male.test(x.name)) : null;
    if (pick) u.voice = pick;
    u.rate = 1.0; u.pitch = v.gender === "female" ? 1.1 : v.gender === "male" ? .9 : 1;   // natural speed: scratch voices set timing
    speechSynthesis.speak(u);
  }

  function cueAt(x) { return (F.cues || []).find(c => c.src && x >= c.a && x < c.b) || null; }
  function syncMusic() {
    const c = opt.music.checked ? cueAt(t) : null;
    if (c === musicCue) return;
    if (music) { const m = music; const fade = setInterval(() => { m.volume = Math.max(0, m.volume - .05); if (m.volume <= 0) { m.pause(); clearInterval(fade); } }, 40); }
    music = null; musicCue = c; if (!c) return;
    const a = audioCache[c.cue] || (audioCache[c.cue] = new Audio(c.src));
    a.currentTime = c.off + (t - c.a); a.volume = 0; music = a; if (playing) a.play().catch(() => {});
  }

  function frame(now) {
    if (playing) { t += (now - last) / 1000; if (t >= F.total) { t = F.total; pause(); } }
    last = now;
    const i = shotAt(Math.min(t, F.total - 0.001)); if (i !== cur) enter(i);
    const s = S[i], lt = t - s.start;
    if (s.frame) img.style.transform = camera(s, Math.min(1, lt / s.dur));
    if ((s.src === "clip" || s.src === "real") && lt >= s.dur - 0.05) vid.pause();
    overlays(s, lt); syncMusic();
    $("clock").textContent = `${fmt(t)} / ${fmt(F.total)}  |  ${s.id}`;
    drawTl(); requestAnimationFrame(frame);
  }

  function panel(s) {
    $("head").innerHTML = `<h2>${esc(s.id)} - ${esc(s.title)}</h2><div class="meta">${fmt(s.start)}-${fmt(s.start + s.dur)} | ${s.dur} s | ${s.kind} | ${esc(s.loc)} | act ${esc(s.act)}</div>`;
    $("beats").innerHTML = (s.beats || []).map(([a, b, x]) => `<li><b>${a}-${b} s</b> ${esc(x)}</li>`).join("");
    $("lineBox").innerHTML = (s.lines || []).map(([w, how, x]) => `<div><b>${esc(F.names[w] || w)}</b> (${esc(how)}): "${esc(x)}"</div>`).join("");
    $("refs").innerHTML = (s.refs || []).map(esc).join("<br>");
    const p = tab === "25" ? s.prompt25 : s.prompt20;
    $("prompt").textContent = p || (s.kind === "CARD" ? "Card: no prompt." : s.kind === "REAL" ? "Real footage: no prompt." : "No prompt (run tools/build_script.py).");
  }

  function drawTl() {
    const w = tl.width = tl.clientWidth, h = tl.height; tctx.clearRect(0, 0, w, h);
    const col = { clip: "#3f9c94", real: "#d39a3d", frame: "#5b7fb3", still: "#5b7fb3", ref: "#6b3a3a", slate: "#6b3a3a", card: "#555" };
    for (const s of S) {
      const x = s.start / F.total * w, ww = s.dur / F.total * w;
      tctx.globalAlpha = S[cur] === s ? 1 : .65; tctx.fillStyle = col[s.src]; tctx.fillRect(x + .5, 8, ww - 1, h - 16);
      if (ww > 28) { tctx.globalAlpha = 1; tctx.fillStyle = "#0e1113"; tctx.font = "10px Consolas"; tctx.fillText(s.id, x + 3, h / 2 + 3); }
    }
    tctx.globalAlpha = 1; tctx.fillStyle = "#e8c46a"; tctx.fillRect(t / F.total * w - 1, 0, 2, h);
  }

  function play() { if (t >= F.total) seek(0); playing = true; $("play").innerHTML = "&#10074;&#10074;"; last = performance.now();
    const s = S[cur]; if (s && (s.src === "clip" || s.src === "real")) vid.play().catch(() => {}); if (music) music.play().catch(() => {}); }
  function pause() { playing = false; $("play").innerHTML = "&#9654;"; vid.pause(); speechSynthesis.cancel(); if (music) music.pause(); }
  function seek(x) { t = Math.max(0, Math.min(F.total, x)); cur = -1; speechSynthesis.cancel(); musicCue = undefined; if (music) { music.pause(); music = null; } }

  $("play").onclick = () => playing ? pause() : play();
  $("prev").onclick = () => { const i = shotAt(t); seek(t - S[i].start > 1 || i === 0 ? S[i].start : S[i - 1].start); };
  $("next").onclick = () => { const i = shotAt(t); seek(i + 1 < S.length ? S[i + 1].start : F.total); };
  $("t25").onclick = () => { tab = "25"; $("t25").classList.add("sel"); $("t20").classList.remove("sel"); panel(S[cur]); };
  $("t20").onclick = () => { tab = "20"; $("t20").classList.add("sel"); $("t25").classList.remove("sel"); panel(S[cur]); };
  tl.onclick = e => { const r = tl.getBoundingClientRect(); seek((e.clientX - r.left) / r.width * F.total); };
  document.addEventListener("keydown", e => {
    if (e.code === "Space") { e.preventDefault(); playing ? pause() : play(); }
    if (e.code === "ArrowRight") $("next").onclick(); if (e.code === "ArrowLeft") $("prev").onclick();
  });
  speechSynthesis.getVoices();
  requestAnimationFrame(now => { last = now; frame(now); });
  window.ANIMATIC = { seek, play, pause, get t() { return t; }, get shot() { return S[cur] && S[cur].id; } };   // for checks in devtools
})();
</script>
</body>
</html>
"""


def serve(root, port, url_path):
    """Range-aware static server on 127.0.0.1: answers 206 Partial Content so the browser can seek inside videos."""
    import http.server
    import socketserver

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kw):
            super().__init__(*args, directory=str(root), **kw)

        def log_message(self, fmt, *args):
            pass

        def end_headers(self):
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def send_head(self):
            self._left = None
            rng = self.headers.get("Range")
            path = self.translate_path(self.path)
            if not rng or os.path.isdir(path):
                return super().send_head()
            m = re.match(r"bytes=(\d*)-(\d*)$", rng.strip())
            try:
                f = open(path, "rb")
            except OSError:
                self.send_error(404, "File not found")
                return None
            size = os.fstat(f.fileno()).st_size
            if not m or (m.group(1) == "" and m.group(2) == ""):
                f.close()
                return super().send_head()
            if m.group(1) == "":
                start, end = max(0, size - int(m.group(2))), size - 1
            else:
                start, end = int(m.group(1)), min(int(m.group(2)) if m.group(2) else size - 1, size - 1)
            if start > end or start >= size:
                f.close()
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return None
            self.send_response(206)
            self.send_header("Content-type", self.guess_type(path))
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Content-Length", str(end - start + 1))
            self.end_headers()
            f.seek(start)
            self._left = end - start + 1
            return f

        def copyfile(self, src, dst):
            left = getattr(self, "_left", None)
            if left is None:
                return super().copyfile(src, dst)
            try:
                while left > 0:
                    chunk = src.read(min(1 << 16, left))
                    if not chunk:
                        break
                    dst.write(chunk)
                    left -= len(chunk)
            except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
                pass            # the browser cancels range requests while seeking; that is normal

    class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
        daemon_threads = True
        allow_reuse_address = True

    with Server(("127.0.0.1", port), Handler) as httpd:
        print(f"serving {root} on http://127.0.0.1:{port}/{url_path}  (Ctrl+C to stop)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(
        description="Build a browser animatic (index.html + shots.js) from the script, approved frames and clips.",
        epilog="Example: python tools/build_animatic.py --root <project> --serve 8770   then open the printed URL")
    ap.add_argument("--root", default=".", help="project root (default: .)")
    ap.add_argument("--script", default="story/script.json", help="script JSON, relative to --root")
    ap.add_argument("--frames", default="frames", help="approved frames and clips folder, relative to --root")
    ap.add_argument("--prompts", default="prompts/video_prompts.json",
                    help="prompts JSON from tools/build_script.py, relative to --root (optional)")
    ap.add_argument("--out", default="edit/animatic", help="output folder, relative to --root (default: edit/animatic)")
    ap.add_argument("--serve", type=int, metavar="PORT", help="after building, serve --root on 127.0.0.1:PORT with Range support")
    a = ap.parse_args()

    root = Path(a.root)
    sc = load_script(root / a.script)
    out = root / a.out
    out.mkdir(parents=True, exist_ok=True)
    prompts = {}
    pp = root / a.prompts
    if pp.is_file():
        prompts = {p["shot"]: p for p in json.loads(pp.read_text(encoding="utf-8"))}
    else:
        print(f"note: {pp} not found; the prompt panel stays empty (run tools/build_script.py first)")
    film, missing = build_data(sc, root, root / a.frames, out, prompts)
    js = SHOTS_JS.replace("/*FILM_JSON*/", json.dumps(film, ensure_ascii=False, indent=1))
    page = INDEX_HTML.replace("/*TITLE*/", html.escape(film["title"]))
    for name, text in (("shots.js", js), ("index.html", page)):
        tmp = out / (name + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, out / name)
    counts = {}
    for s in film["shots"]:
        counts[s["src"]] = counts.get(s["src"], 0) + 1
    print(f"{out / 'index.html'}: {len(film['shots'])} shots, {film['total']:g} s; "
          + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) + f"; {sum(1 for s in film['shots'] if s['prompt25'])} prompts; "
          + f"{sum(1 for c in film['cues'] if c['src'])}/{len(film['cues'])} music cues found")
    if missing:
        print("placeholder (no frame yet):", " ".join(missing))
    if a.serve:
        serve(root.resolve(), a.serve, rel(out / "index.html", root))
    else:
        print("open index.html in a browser; for seeking inside videos use --serve PORT")


if __name__ == "__main__":
    main()
