#!/usr/bin/env python3
"""Arma el video con un registro real: voz del equipo, transcripción de ElevenLabs y ficha de Claude.

    python herramientas/video/final.py <carpeta datos> <id del registro> [salida.mp4] [--sin-audio]

<carpeta datos> es una COPIA de la carpeta de datos de una instalación donde el registro ya fue procesado con las
claves reales (obsex.db con sus -wal y -shm si existen, audios/, fotos/ y portada.img si se eligió foto de fondo).
El guion no llama a ElevenLabs ni a Claude: muestra lo que quedó guardado. Se niega a seguir si el registro no fue
transcripto y ordenado por los servicios reales, para no presentar como real algo que no lo es.

Qué hace: copia los datos a una carpeta temporal, deja solo ese registro y lo vuelve a "pendiente", abre dos instancias
(celular en el puerto 8201, PC en el 8202), graba la escena y arma el MP4. Necesita ffmpeg, las dependencias de
requirements-dev.txt, `playwright install chromium` y la escena servida desde la raíz del repositorio:

    python -m http.server 8300 --bind 127.0.0.1 &
    python herramientas/video/cuelga.py 8310 &
"""
import os, shutil, signal, sqlite3, subprocess, sys, tempfile, time
from pathlib import Path

V = Path(__file__).resolve().parent
APP = V.parent.parent
args = [x for x in sys.argv[1:] if not x.startswith("--")]
origen, rid = Path(args[0]), args[1]
salida = Path(args[2]) if len(args) > 2 else Path.cwd() / "ObseX - Demo H02.mp4"
T = Path(tempfile.mkdtemp(prefix="obsex-video-"))
pc_datos, cel_datos, toma = T / "pc", T / "cel", T / "toma"
pc_datos.mkdir(); cel_datos.mkdir()
for n in ("obsex.db", "obsex.db-wal", "obsex.db-shm"):
    if (origen / n).exists(): shutil.copy2(origen / n, pc_datos / n)
for sub in ("audios", "fotos"):
    (pc_datos / sub).mkdir()
    for f in (origen / sub).glob(rid + ".*"): shutil.copy2(f, pc_datos / sub / f.name)
if (origen / "portada.img").exists():
    shutil.copy2(origen / "portada.img", pc_datos / "portada.img"); shutil.copy2(origen / "portada.img", cel_datos / "portada.img")
c = sqlite3.connect(pc_datos / "obsex.db"); c.row_factory = sqlite3.Row
c.execute("delete from observaciones where registro_id != ?", (rid,)); c.execute("delete from registros where id != ?", (rid,))
c.execute("update observaciones set estado='pendiente', revisado_en=null, revisor=null, resuelta_en=null, datos_final=datos_ia where registro_id=?", (rid,))
c.commit(); c.execute("pragma wal_checkpoint(truncate)")
r = dict(c.execute("select * from registros where id=?", (rid,)).fetchone()); obs = [dict(x) for x in c.execute("select * from observaciones where registro_id=?", (rid,))]
c.close()
assert r["modo"] == "real" and r["modo_stt"] == "real" and r["estado"] != "a_mano" and not r["error"], ("el registro no fue transcripto y ordenado por los servicios reales", r["estado"], r["modo"], r["modo_stt"], r["error"])
assert obs and all(o["origen"] != "manual" for o in obs), "la ficha es manual, no de la IA"
relato = (r.get("transcripcion_limpia") or r.get("transcripcion") or "").strip()
print("registro:", r["reportante"], "|", r["estado"], "|", r["modo"], r["modo_stt"], "|", relato)
audio = next(iter((pc_datos / "audios").glob(rid + ".*")), None); foto = next(iter((pc_datos / "fotos").glob(rid + ".*")), None)
wav = seg = None
if audio and "--sin-audio" not in sys.argv:
    wav = T / "relato.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(audio), "-ac", "1", "-ar", "48000", str(wav)], check=True)
    seg = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wav)], capture_output=True, text=True).stdout.strip())
    print("audio real: %.1f s" % seg)
# claves de relleno: ponen las instancias en modo real sin poder llamar a nadie (las direcciones apuntan a cuelga.py)
env = dict(os.environ, MODO="", ANTHROPIC_API_KEY="clave-de-toma", ELEVENLABS_API_KEY="clave-de-toma", ELEVENLABS_STT_URL="http://127.0.0.1:8310/", ANTHROPIC_URL="http://127.0.0.1:8310/")
procs = []
def lanzar(cmd, datos, extra=None, log=""):
    e = dict(env, OBSEX_DATOS=str(datos), **(extra or {}))
    procs.append(subprocess.Popen(cmd, cwd=APP, env=e, stdout=open(T / log, "w"), stderr=subprocess.STDOUT, start_new_session=True))
lanzar([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8201"], cel_datos, log="cel.log")
lanzar([sys.executable, "obsex_pc.py", "--puerto", "8202"], pc_datos, {"OBSEX_NAVEGADOR": str(APP / "tests/falsos/navegador"), "OBSEX_CLOUDFLARED": str(APP / "tests/falsos/cloudflared")}, log="pc.log")
time.sleep(4.5)
cmd = [sys.executable, str(V / "grabar.py"), "--cel", "http://localhost:8201", "--pc", "http://127.0.0.1:8202", "--salida", str(toma), "--zoom-cel", "1.15", "--cita", "«" + relato + "»"]
if foto: cmd += ["--foto", str(foto)]
if wav: cmd += ["--wav", str(wav), "--seg", "%.1f" % (seg + 0.7)]
try:
    subprocess.run(cmd, check=True, cwd=APP, timeout=240)
finally:
    for p in procs:
        try: os.killpg(p.pid, signal.SIGTERM)
        except Exception: pass
subprocess.run([sys.executable, str(V / "armar.py"), str(toma), str(salida)] + ([str(wav)] if wav else []), check=True)
print(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size", "-of", "default=nw=1", str(salida)], capture_output=True, text=True).stdout)
print("video:", salida, "| archivos de la toma:", T)
