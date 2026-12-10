"""Corre las pruebas automáticas de ObseX con un solo comando, en Windows, Linux o Mac.

    python -m tests                          # todas, como en .github/workflows/pruebas.yml
    python -m tests api navegador            # solo esas
    python -m tests --registros salida/      # deja ahí la salida de cada prueba y de cada servidor
    python -m tests --conservar              # no borra las carpetas de datos temporales (para mirar qué pasó)
    python -m tests --lista                  # muestra los nombres y sale

Se corre desde la raíz del proyecto. Solo usa la biblioteca estándar (regla 8); las pruebas de interfaz necesitan Playwright
(`requirements-dev.txt` y `playwright install chromium`).

Por cada prueba: busca puertos libres (desde 8600), crea una carpeta de datos temporal, arranca la instancia que pide la
cabecera del archivo con `MODO=simulado`, sin claves y sin las variables de `.env` que cambian el resultado, espera a que
responda, verifica que el que contesta sea esa instancia y no otro servidor que ya estaba en el puerto (si no, falla
diciéndolo), corre la prueba, cuenta los chequeos bien y con falla, y apaga todo aunque algo falle o se corte con Ctrl+C.
Como en el flujo de Actions, api, navegador y cliente_v0 comparten un mismo servidor recién creado, en ese orden;
acceso y escritorio tienen cada una el suyo. Lo que se repite entre pruebas está en `tests/comun.py`.
`tests/prueba_claves.py` llama a los servicios reales: este orquestador nunca la corre.
"""
import argparse
import os
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TESTS = RAIZ / "tests"
WINDOWS = sys.platform == "win32"
PROHIBIDAS = {"claves", "prueba_claves", "prueba_claves.py"}

# Variables que se definen VACÍAS en el entorno de cada proceso: app/config.py carga .env con setdefault, así que una
# variable ya definida (aunque esté vacía) no se pisa con lo que haya en .env. Quitarlas no alcanza: .env las volvería a poner.
NEUTRALIZAR = ("ANTHROPIC_API_KEY", "ELEVENLABS_API_KEY", "ANTHROPIC_URL", "ELEVENLABS_STT_URL", "ANTHROPIC_MODEL",
               "ELEVENLABS_STT_MODEL", "ELEVENLABS_STT_LANG", "PIN_REVISOR", "USUARIOS", "URL_PUBLICA", "ORIGENES_PERMITIDOS",
               "OBSEX_CLOUDFLARED", "OBSEX_NAVEGADOR")

sys.path.insert(0, str(TESTS))
from comun import RESUMEN  # noqa: E402  (el formato de la última línea de cada prueba)

PUERTO_OCUPADO = ("Address already in use", "address already in use", "10048", "Errno 98", "Errno 48")


# --- Túnel y navegador de mentira --------------------------------------------------------------------------------------
# ÚNICO lugar donde se decide qué falsos usan prueba_acceso y prueba_escritorio. Si cambia cómo obsex_pc.py corre los
# falsos (hoy: un OBSEX_CLOUDFLARED u OBSEX_NAVEGADOR que termina en .py se corre con sys.executable), se ajusta solo acá.

def variables_falsos(carpeta_forzada=None):
    """Devuelve (variables, None) con OBSEX_CLOUDFLARED y OBSEX_NAVEGADOR, o (None, motivo) si no hay falsos utilizables.

    Orden: 1) --falsos CARPETA (ejecutables `cloudflared`/`navegador`, o `.cmd`/`.bat` en Windows);
    2) los falsos en Python de tests/falsos/*.py, si existen (obsex_pc.py los corre con el mismo Python);
    3) fuera de Windows, los scripts de bash de hoy (tests/falsos/cloudflared y navegador);
    4) en Windows, sin ninguno de los anteriores: la prueba queda omitida (nunca se cuenta como bien)."""
    if carpeta_forzada:
        d = Path(carpeta_forzada).resolve()
        for ext in ((".cmd", ".bat", ".exe", ".py", "") if WINDOWS else ("", ".py")):
            c, n = d / f"cloudflared{ext}", d / f"navegador{ext}"
            if c.is_file() and n.is_file():
                return {"OBSEX_CLOUDFLARED": str(c), "OBSEX_NAVEGADOR": str(n)}, None
        return None, f"no hay cloudflared y navegador en {d}"
    py_c, py_n = TESTS / "falsos" / "cloudflared.py", TESTS / "falsos" / "navegador.py"
    if py_c.is_file() and py_n.is_file():
        return {"OBSEX_CLOUDFLARED": str(py_c), "OBSEX_NAVEGADOR": str(py_n)}, None
    if WINDOWS:
        return None, "faltan los falsos en Python (tests/falsos/cloudflared.py y navegador.py)"
    sh_c, sh_n = TESTS / "falsos" / "cloudflared", TESTS / "falsos" / "navegador"
    if not (sh_c.is_file() and sh_n.is_file()):
        return None, "faltan tests/falsos/cloudflared y navegador"
    for f in (sh_c, sh_n):
        f.chmod(f.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return {"OBSEX_CLOUDFLARED": str(sh_c), "OBSEX_NAVEGADOR": str(sh_n)}, None


# --- Entorno, puertos y procesos -----------------------------------------------------------------------------------------

def entorno_base(datos=None, extra=None):
    env = dict(os.environ)
    for k in NEUTRALIZAR:
        env[k] = ""
    env.update(MODO="simulado", PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONUNBUFFERED="1")
    if datos:
        env["OBSEX_DATOS"] = str(datos)
    env.update(extra or {})
    return env


def puerto_libre(puerto):
    """Libre = nadie atiende en 127.0.0.1:puerto y se puede tomar. Las dos cosas: en Windows, un servidor escuchando en
    0.0.0.0 no impide tomar 127.0.0.1 con bind, pero igual atiende las conexiones."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        if s.connect_ex(("127.0.0.1", puerto)) == 0:
            return False
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("127.0.0.1", puerto))
            return True
        except OSError:
            return False


class Puertos:
    """Reparte puertos libres desde un número inicial, sin repetir los ya dados en esta corrida. Los ocupados se saltean
    y se avisa: otras corridas u otros programas pueden estar usándolos."""

    def __init__(self, inicial):
        self.siguiente = inicial

    def uno(self):
        while self.siguiente < 65000:
            p = self.siguiente
            self.siguiente += 1
            if puerto_libre(p):
                return p
            print(f"   (el puerto {p} está ocupado por otro proceso: uso el siguiente libre)", flush=True)
        raise Falla("no encontré un puerto libre")


def borrar_huella(archivo, segundos=10):
    """En Windows el servidor puede tener el archivo abierto un instante después de servirlo: se reintenta. Tiene que
    desaparecer sí o sí (prueba_escritorio cuenta con que no haya foto de fondo)."""
    t0 = time.time()
    while True:
        try:
            archivo.unlink(missing_ok=True)
            return
        except PermissionError:
            if time.time() - t0 > segundos:
                raise Falla(f"no pude borrar la huella {archivo}: la instancia la sigue teniendo abierta")
            time.sleep(0.2)


def verificar_que_es_el_nuestro(base, datos, proceso, puerto, log):
    """Que el servidor que contesta en `base` sea la instancia que arrancamos y no otro que ya estaba en el puerto.

    Se deja una huella única como foto de fondo en la carpeta de datos de la instancia (`portada.img`, que el servidor sirve
    en /portada.jpg leyendo esa carpeta) y se la pide por HTTP: solo nuestra instancia la puede devolver. Después se borra,
    así la prueba arranca con la carpeta como estaba. No hace falta ningún cambio en la aplicación."""
    if proceso.poll() is not None:
        texto = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
        if any(t in texto for t in PUERTO_OCUPADO):
            raise Falla(f"el puerto {puerto} está ocupado por otro proceso: la instancia no lo pudo tomar (ver {log.name})")
        raise Falla(f"la instancia terminó al arrancar (código {proceso.returncode}, ver {log.name})")
    huella = b"\x89PNG\r\n\x1a\n" + b"obsex-huella-" + os.urandom(16).hex().encode()
    archivo = Path(datos) / "portada.img"
    archivo.write_bytes(huella)
    try:
        try:
            with urllib.request.urlopen(base + "/portada.jpg", timeout=5) as r:
                devuelto = r.read()
        except Exception:
            devuelto = None
    finally:
        borrar_huella(archivo)
    if devuelto != huella:
        raise Falla(f"en el puerto {puerto} contesta otro servidor, no la instancia que arrancó esta prueba: "
                    "liberá el puerto o usá otro --puerto-inicial")


def esperar_puertos_libres(puertos, segundos=180):
    """Para las pruebas con puerto fijo interno: espera a que otro proceso (otra corrida, otro agente) los suelte."""
    t0 = time.time()
    while time.time() - t0 < segundos:
        if all(puerto_libre(p) for p in puertos):
            return True
        time.sleep(2)
    return False


def responde(url, segundos=45, proceso=None):
    t0 = time.time()
    while time.time() - t0 < segundos:
        if proceso is not None and proceso.poll() is not None:
            return False
        try:
            with urllib.request.urlopen(url, timeout=3):
                return True
        except urllib.error.HTTPError:
            return True       # respondió, aunque sea con un código de error: el servidor está arriba
        except Exception:
            time.sleep(0.5)
    return False


class Procesos:
    """Lleva la cuenta de lo que se arrancó y lo apaga entero (con sus hijos: túnel y navegador falsos)."""

    def __init__(self):
        self.vivos = []

    def arrancar(self, cmd, env, log):
        arch = open(log, "a", encoding="utf-8", errors="replace")
        extra = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if WINDOWS else {"start_new_session": True}
        p = subprocess.Popen(cmd, cwd=str(RAIZ), env=env, stdout=arch, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, **extra)
        self.vivos.append((p, arch))
        return p

    @staticmethod
    def _apagar(p):
        if p.poll() is not None:
            return
        try:
            if WINDOWS:
                subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=20)
            else:
                os.killpg(p.pid, signal.SIGTERM)
            p.wait(timeout=10)
        except Exception:
            try:
                if not WINDOWS:
                    os.killpg(p.pid, signal.SIGKILL)
                else:
                    p.kill()
                p.wait(timeout=5)
            except Exception:
                pass

    def apagar_todo(self):
        while self.vivos:
            p, arch = self.vivos.pop()
            self._apagar(p)
            arch.close()


# --- Las pruebas -----------------------------------------------------------------------------------------------------------

class Contexto:
    def __init__(self, args):
        self.args = args
        self.puertos = Puertos(args.puerto_inicial)
        self.procesos = Procesos()          # lo de cada prueba: se apaga al terminar esa prueba
        self.procesos_comun = Procesos()    # el servidor común de api, navegador y cliente_v0
        self.comun = None                   # (dirección, carpeta de datos) del servidor común, cuando ya arrancó
        self.datos_prueba = None            # carpeta de datos del servidor de la prueba en curso (va en OBSEX_DATOS)
        self.registros = Path(args.registros).resolve()
        self.registros.mkdir(parents=True, exist_ok=True)
        self.carpetas = []

    def datos(self, nombre):
        d = Path(tempfile.mkdtemp(prefix=f"obsex-{nombre}-"))
        self.carpetas.append(d)
        return d

    def log(self, nombre):
        return self.registros / f"{nombre}.log"

    def instancia(self, nombre, script, extra_args=(), extra_env=None, procesos=None):
        """Arranca iniciar.py u obsex_pc.py con datos nuevos en un puerto libre y verifica que el que contesta sea ella.
        Si el puerto resulta ocupado por otro proceso (lo tomó entre la búsqueda y el arranque), falla diciendo eso: nunca
        corre una prueba contra un servidor ajeno. La prueba recibe la misma carpeta de datos en OBSEX_DATOS (prueba_api la
        usa para revisar el disco y la base)."""
        puerto = self.puertos.uno()
        datos = self.datos(nombre)
        log = self.log(f"{nombre}.servidor")
        cmd = [sys.executable, script, "--puerto", str(puerto), *extra_args]
        p = (procesos or self.procesos).arrancar(cmd, entorno_base(datos, extra_env), log)
        base = f"http://127.0.0.1:{puerto}"
        try:
            if not responde(base + "/", proceso=p):
                if p.poll() is not None:
                    verificar_que_es_el_nuestro(base, datos, p, puerto, log)   # terminó: dice por qué (puerto ocupado o no)
                raise Falla(f"la instancia no contestó en el puerto {puerto} (ver {log.name})")
            verificar_que_es_el_nuestro(base, datos, p, puerto, log)
        except Exception:
            Procesos._apagar(p)
            raise
        self.datos_prueba = datos
        return base

    def servidor_comun(self):
        """Un solo iniciar.py, con datos nuevos, para api, navegador y cliente_v0, en ese orden: así lo hacen
        .github/workflows/pruebas.yml y CLAUDE.md, y prueba_navegador cuenta con lo que dejó prueba_api (un registro
        con foto que sigue en "Pendientes"). Una prueba elegida sola también lo usa, recién creado."""
        if self.comun is None:
            base = self.instancia("comun", "iniciar.py", procesos=self.procesos_comun)
            self.comun = (base, self.datos_prueba)
        self.datos_prueba = self.comun[1]
        return self.comun[0]

    def apagar_comun(self):
        self.procesos_comun.apagar_todo()
        self.comun = None


class Falla(Exception):
    pass


class Omitida(Exception):
    pass


def hay_playwright():
    try:
        import playwright.sync_api  # noqa: F401
        return True
    except Exception:
        return False


def con_navegador():
    if not hay_playwright():
        raise Omitida("falta Playwright (pip install -r requirements-dev.txt y playwright install chromium)")


def preparar_llamadas_externas(ctx):
    return [], (8111, 8112)          # la prueba arranca su app y su servidor falso en puertos fijos


def preparar_modelo_sin_forzar(ctx):
    return [], ()                    # su servidor falso toma un puerto que elige el sistema


def preparar_ia_simulada(ctx):
    return [], ()                    # sin servidor: prueba app/ia.py en modo de prueba


def preparar_conjunto_ia(ctx):
    return [], ()                    # sin servidor: valida tests/datos/ia_proactiva/ (el conjunto de evaluación)


def preparar_api(ctx):
    return [ctx.servidor_comun()], ()


def preparar_navegador(ctx):
    con_navegador()
    return [ctx.servidor_comun(), str(ctx.registros / "capturas-navegador")], ()


def preparar_cliente_v0(ctx):
    con_navegador()
    api = ctx.servidor_comun()
    puerto = ctx.puertos.uno()
    p = ctx.procesos.arrancar([sys.executable, "-m", "http.server", str(puerto), "--bind", "127.0.0.1",
                               "--directory", str(RAIZ / "integraciones" / "v0")], entorno_base(),
                              ctx.log("cliente_v0.pagina"))
    front = f"http://127.0.0.1:{puerto}"
    log = ctx.log("cliente_v0.pagina")
    if not responde(front + "/ejemplo.html", proceso=p):
        raise Falla(f"no arrancó el servidor de la página de ejemplo en el puerto {puerto} (ver {log.name})")
    # que la página la sirva nuestro http.server: sigue vivo y devuelve el mismo archivo que está en el repositorio
    try:
        with urllib.request.urlopen(front + "/ejemplo.html", timeout=5) as r:
            igual = r.read() == (RAIZ / "integraciones" / "v0" / "ejemplo.html").read_bytes()
    except Exception:
        igual = False
    if p.poll() is not None or not igual:
        raise Falla(f"en el puerto {puerto} contesta otro servidor, no el de la página de ejemplo (ver {log.name})")
    return [front, api], ()


def preparar_acceso(ctx):
    con_navegador()
    falsos, motivo = variables_falsos(ctx.args.falsos)
    if falsos is None:
        raise Omitida(motivo)
    # sin túnel, como en la integración continua; el navegador falso evita que se abra una ventana de verdad
    base = ctx.instancia("acceso", "obsex_pc.py", ["--sin-tunel"], {"OBSEX_NAVEGADOR": falsos["OBSEX_NAVEGADOR"]})
    return [base, str(ctx.registros / "capturas-acceso")], ()


def preparar_escritorio(ctx):
    con_navegador()
    falsos, motivo = variables_falsos(ctx.args.falsos)
    if falsos is None:
        raise Omitida(motivo)
    base = ctx.instancia("escritorio", "obsex_pc.py", [], falsos)
    return [base, str(ctx.registros / "capturas-escritorio")], ()


COMUN = ("api", "navegador", "cliente_v0")   # comparten el servidor de Contexto.servidor_comun

# nombre → (archivo, preparación). El orden es el de .github/workflows/pruebas.yml.
PRUEBAS = {
    "llamadas_externas": ("prueba_llamadas_externas.py", preparar_llamadas_externas),
    "modelo_sin_forzar": ("prueba_modelo_sin_forzar.py", preparar_modelo_sin_forzar),
    "ia_simulada": ("prueba_ia_simulada.py", preparar_ia_simulada),
    "config": ("prueba_config.py", preparar_ia_simulada),   # también sin servidor: H20a, dónde quedan .env, datos y registro
    "conjunto_ia": ("datos/ia_proactiva/validar_conjunto.py", preparar_conjunto_ia),
    "api": ("prueba_api.py", preparar_api),
    "navegador": ("prueba_navegador.py", preparar_navegador),
    "cliente_v0": ("prueba_cliente_v0.py", preparar_cliente_v0),
    "acceso": ("prueba_acceso.py", preparar_acceso),
    "escritorio": ("prueba_escritorio.py", preparar_escritorio),
}


def correr_una(ctx, nombre):
    archivo, preparar = PRUEBAS[nombre]
    t0 = time.time()
    res = {"nombre": nombre, "bien": None, "falla": None, "estado": "", "detalle": "", "segundos": 0.0}
    try:
        for intento in range(3):
            ctx.datos_prueba = None
            argumentos, fijos = preparar(ctx)
            if fijos and not esperar_puertos_libres(fijos):
                raise Falla(f"los puertos fijos {fijos} siguen ocupados por otro proceso")
            log = ctx.log(nombre)
            with open(log, "w", encoding="utf-8", errors="replace") as arch:
                r = subprocess.run([sys.executable, str(TESTS / archivo), *argumentos], cwd=str(RAIZ),
                                   env=entorno_base(ctx.datos_prueba or ctx.datos(nombre)), stdout=arch, stderr=subprocess.STDOUT,
                                   stdin=subprocess.DEVNULL, timeout=ctx.args.limite)
            salida = log.read_text(encoding="utf-8", errors="replace")
            if fijos and r.returncode != 0 and any(t in salida for t in PUERTO_OCUPADO) and intento < 2:
                print(f"   {nombre}: otro proceso tomó un puerto fijo, espero y reintento", flush=True)
                ctx.procesos.apagar_todo()
                time.sleep(10)
                continue
            break
        cuentas = RESUMEN.findall(salida)
        if cuentas:
            res["bien"], res["falla"] = int(cuentas[-1][0]), int(cuentas[-1][1])
        if cuentas and r.returncode == 0 and res["falla"] == 0:
            res["estado"] = "bien"
        else:
            res["estado"] = "FALLA" if cuentas else "ERROR"
            fallas = [ln.strip() for ln in salida.splitlines() if ln.strip().startswith("FALLA")]
            res["detalle"] = "; ".join(fallas[:3]) or f"salió con código {r.returncode} (ver {log.name})"
    except Omitida as e:
        res["estado"], res["detalle"] = "omitida", str(e)
    except Falla as e:
        res["estado"], res["detalle"] = "ERROR", str(e)
    except subprocess.TimeoutExpired:
        res["estado"], res["detalle"] = "ERROR", f"tardó más de {ctx.args.limite} s"
    except Exception as e:      # un error del propio orquestador tampoco corta la tanda: queda como ERROR de esta prueba
        res["estado"], res["detalle"] = "ERROR", f"{type(e).__name__}: {e}"
    finally:
        ctx.procesos.apagar_todo()
        res["segundos"] = time.time() - t0
    return res


def imprimir_resumen(resultados, registros):
    print("\nResumen (modo de prueba, sin servicios reales)\n")
    print(f"  {'prueba':<20}{'estado':<10}{'bien':>6}{'falla':>7}{'seg':>7}  detalle")
    for r in resultados:
        b = "-" if r["bien"] is None else r["bien"]
        f = "-" if r["falla"] is None else r["falla"]
        print(f"  {r['nombre']:<20}{r['estado']:<10}{b:>6}{f:>7}{r['segundos']:>7.0f}  {r['detalle']}")
    tb = sum(r["bien"] or 0 for r in resultados)
    tf = sum(r["falla"] or 0 for r in resultados)
    om = [r["nombre"] for r in resultados if r["estado"] == "omitida"]
    malas = [r["nombre"] for r in resultados if r["estado"] in ("FALLA", "ERROR")]
    print(f"\n  Total: {tb} chequeos bien, {tf} con falla.", end="")
    if om:
        print(f" Omitidas (no cuentan como bien): {', '.join(om)}.", end="")
    print(f"\n  Registros: {registros}")
    if malas:
        print(f"  Con problemas: {', '.join(malas)}.")
    return 1 if malas else 0


def leer_argumentos(argv):
    ap = argparse.ArgumentParser(prog="python -m tests", description="Corre las pruebas automáticas de ObseX en modo de prueba.")
    ap.add_argument("pruebas", nargs="*", help="cuáles correr (por defecto, todas): " + ", ".join(PRUEBAS))
    ap.add_argument("--registros", default=None,
                    help="carpeta para la salida de cada prueba y cada servidor (por defecto, una nueva en la carpeta temporal)")
    ap.add_argument("--conservar", action="store_true", help="no borrar las carpetas de datos temporales")
    ap.add_argument("--puerto-inicial", type=int, default=8600, help="desde qué puerto buscar libres (por defecto 8600)")
    ap.add_argument("--falsos", default=None,
                    help="carpeta con un túnel y un navegador de mentira (cloudflared y navegador) para acceso y escritorio")
    ap.add_argument("--limite", type=int, default=600, help="segundos máximos por prueba (por defecto 600)")
    ap.add_argument("--lista", action="store_true", help="mostrar los nombres de las pruebas y salir")
    args = ap.parse_args(argv)
    elegidas = []
    for n in args.pruebas:
        corto = n.removesuffix(".py").removeprefix("tests/").removeprefix("tests\\").removeprefix("prueba_")
        if n in PROHIBIDAS or corto in PROHIBIDAS:
            ap.error("prueba_claves.py llama a los servicios reales con las claves de verdad: este orquestador no la corre")
        if corto not in PRUEBAS:
            ap.error(f"no conozco la prueba '{n}'. Las que hay: {', '.join(PRUEBAS)}")
        if corto not in elegidas:
            elegidas.append(corto)
    args.elegidas = [n for n in PRUEBAS if n in elegidas] if elegidas else list(PRUEBAS)
    if args.registros is None:
        args.registros = Path(tempfile.gettempdir()) / f"obsex-pruebas-{datetime.now():%Y%m%d-%H%M%S}"
    return args


def main(argv=None):
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(errors="replace")   # una consola de Windows sin UTF-8 no corta el resumen
        except Exception:
            pass
    args = leer_argumentos(sys.argv[1:] if argv is None else argv)
    if args.lista:
        print("\n".join(PRUEBAS))
        return 0
    ctx = Contexto(args)
    resultados = []
    print(f"Pruebas de ObseX en modo de prueba ({len(args.elegidas)}): {', '.join(args.elegidas)}")
    try:
        ultima_comun = ([n for n in args.elegidas if n in COMUN] or [None])[-1]
        for nombre in args.elegidas:
            print(f" > {nombre}", flush=True)
            r = correr_una(ctx, nombre)
            resultados.append(r)
            if nombre == ultima_comun:
                ctx.apagar_comun()
            cuenta = "" if r["bien"] is None else f" ({r['bien']} bien, {r['falla']} con falla)"
            print(f"   {nombre}: {r['estado']}{cuenta}{' - ' + r['detalle'] if r['detalle'] else ''}", flush=True)
    except KeyboardInterrupt:
        print("\nCortado con Ctrl+C: apago lo que quedó corriendo.")
    finally:
        ctx.procesos.apagar_todo()
        ctx.apagar_comun()
        if args.conservar:
            print("Carpetas de datos conservadas:", *ctx.carpetas, sep="\n  ")
        else:
            for d in ctx.carpetas:
                shutil.rmtree(d, ignore_errors=True)
    codigo = imprimir_resumen(resultados, ctx.registros)
    return codigo if len(resultados) == len(args.elegidas) else 130


if __name__ == "__main__":
    sys.exit(main())
