#!/usr/bin/env python3
"""Met la miniature de la vidéothèque en couverture TikTok.

TikTok prend toujours la toute première image du fichier comme couverture.
Ce script remplace donc le premier dixième de seconde par la miniature.
Durée, voix et musique ne changent pas.

Usage : python3 outils/miniature.py <id> <original.mp4> <miniature.jpg>
Écrit videos/<id>.mp4 et note les empreintes dans miniatures.json.
Sort en erreur, sans toucher à videos/, si un contrôle échoue.
"""
import hashlib, json, os, re, subprocess, sys, tempfile

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUREE = 0.1


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def infos(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_type,width,height,r_frame_rate:format=duration",
                        "-of", "json", p], check=True, capture_output=True, text=True)
    d = json.loads(r.stdout)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    return v["width"], v["height"], v["r_frame_rate"], float(d["format"]["duration"])


def ssim(video, image, w, h):
    """Ressemblance entre la première image de la vidéo et la miniature."""
    r = subprocess.run(["ffmpeg", "-i", video, "-i", image, "-filter_complex",
                        f"[0:v]trim=end_frame=1,format=yuv420p[a];"
                        f"[1:v]scale={w}:{h}:out_color_matrix=bt709:out_range=tv,format=yuv420p[b];"
                        "[a][b]ssim", "-frames:v", "1", "-f", "null", "-"],
                       check=True, capture_output=True, text=True)
    return float(re.findall(r"All:([\d.]+)", r.stderr)[-1])


def main():
    ident, source, image = sys.argv[1:4]
    if not re.fullmatch(r"[a-z0-9-]+", ident):
        sys.exit("id invalide")
    w, h, fps, duree = infos(source)
    os.makedirs(os.path.join(RACINE, "videos"), exist_ok=True)
    fd, tmp = tempfile.mkstemp(suffix=".mp4", dir=os.path.join(RACINE, "videos"))
    os.close(fd)
    try:
        subprocess.run([
            "ffmpeg", "-v", "error", "-y", "-i", source, "-i", image, "-filter_complex",
            f"[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[f];"
            f"[1:v]scale={w}:{h}:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p[m];"
            f"[f][m]overlay=0:0:enable='lt(t,{DUREE}-0.001)'[v]",
            "-map", "[v]", "-map", "0:a?", "-r", fps,
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-maxrate", "9M", "-bufsize", "18M",
            "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
            "-color_trc", "bt709", "-color_range", "tv",
            "-c:a", "copy", "-movflags", "+faststart", tmp], check=True)
        w2, h2, fps2, duree2 = infos(tmp)
        if (w2, h2, fps2) != (w, h, fps) or abs(duree2 - duree) > 0.1:
            sys.exit(f"contrôle raté : {w2}x{h2} {fps2} {duree2} au lieu de {w}x{h} {fps} {duree}")
        s = ssim(tmp, image, w, h)
        if s < 0.93:
            sys.exit(f"contrôle raté : la première image ne ressemble pas à la miniature ({s:.3f})")
        if os.path.getsize(tmp) > 95_000_000:
            sys.exit("fichier trop lourd pour le dépôt")
        empreintes = {"source": sha(source), "miniature": sha(image), "fichier": sha(tmp)}
        sortie = os.path.join(RACINE, "videos", ident + ".mp4")
        os.chmod(tmp, 0o644)
        os.replace(tmp, sortie)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    note = os.path.join(RACINE, "miniatures.json")
    d = json.load(open(note)) if os.path.exists(note) else {}
    d[ident] = empreintes
    with open(note, "w") as f:
        json.dump(d, f, indent=1, sort_keys=True)
        f.write("\n")
    print(f"{ident} : miniature en couverture ({s:.3f}), {duree2:.2f} s, "
          f"{os.path.getsize(sortie) / 1e6:.1f} Mo")


main()
