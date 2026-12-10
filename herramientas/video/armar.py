#!/usr/bin/env python3
"""Arma el MP4 (1080p, 30 cuadros por segundo) con los cuadros y los tiempos que dejó grabar.py. Necesita ffmpeg.

    python herramientas/video/armar.py /tmp/toma1 salida.mp4 [relato.wav]

Con el audio del relato, lo ubica en el momento en que empieza la grabación en el celular.
"""
import json, subprocess, sys
from pathlib import Path
d = Path(sys.argv[1]); t = json.loads((d / "tiempos.json").read_text())
c = t["cuadros"]; m = t["marcas"]
# una pantalla quieta no manda cuadros nuevos: el último dura hasta el fin de la toma
ULTIMO = max(0.5, m["fin"] - c[-1] - 0.5)
lineas = []
for i, ts in enumerate(c):
    dur = (c[i + 1] - ts) if i + 1 < len(c) else ULTIMO
    lineas.append("file 'cuadros/c%06d.jpg'\nduration %.4f" % (i, max(dur, 0.001)))
lineas.append("file 'cuadros/c%06d.jpg'" % (len(c) - 1))
(d / "lista.txt").write_text("\n".join(lineas), encoding="utf-8")
total = c[-1] - c[0] + ULTIMO
cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(d / "lista.txt")]
audio = sys.argv[3] if len(sys.argv) > 3 else None
vf = "fps=30,scale=1920:1080:flags=lanczos,format=yuv420p,fade=t=in:st=0:d=0.5,fade=t=out:st=%.2f:d=0.6" % (total - 0.6)
if audio:
    # el reloj de las marcas y el de los cuadros son distintos: se alinea por el inicio de la grabación de pantalla
    retraso = max(0, int((m["graba"] - c[0]) * 1000))
    cmd += ["-i", audio, "-filter_complex", "[0:v]%s[v];[1:a]adelay=%d|%d,apad,volume=1.0[a]" % (vf, retraso, retraso), "-map", "[v]", "-map", "[a]", "-c:a", "aac", "-b:a", "160k", "-t", "%.2f" % total]
else:
    cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000", "-vf", vf, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "96k", "-t", "%.2f" % total]
cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-r", "30", "-movflags", "+faststart", sys.argv[2]]
subprocess.run(cmd, check=True)
print("listo:", sys.argv[2], "| duración prevista %.1f s" % total)
