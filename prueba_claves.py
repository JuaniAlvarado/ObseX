#!/usr/bin/env python3
"""Primera prueba con las claves de verdad. Hacela apenas las tengan.

  python tests/prueba_claves.py                       # prueba la clave de Claude con un relato de ejemplo
  python tests/prueba_claves.py grabacion.webm        # además prueba ElevenLabs con ese audio (webm, m4a, mp3, wav)

Si falla, el mensaje dice por qué (clave, modelo, formato de audio).
"""
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from app import config, ia  # noqa: E402

TIPOS = {".webm": "audio/webm", ".m4a": "audio/mp4", ".mp4": "audio/mp4", ".ogg": "audio/ogg", ".mp3": "audio/mpeg", ".wav": "audio/wav"}


def main():
    print("Claude:", config.modelo_anthropic(), "| modo:", config.modo_estructura())
    if config.modo_estructura() != "real":
        print("  Falta ANTHROPIC_API_KEY en .env (o MODO=simulado está puesto).")
    else:
        t0 = time.time()
        salida, intentos, error, modo = ia.estructurar("Hay una pérdida de aceite en la bomba del pad 3 y el operador está limpiando al lado.")
        if salida is None:
            print("  FALLÓ:", error)
        else:
            o = salida["observaciones"][0] if salida["observaciones"] else None
            print(f"  Bien en {time.time() - t0:.1f} s, {intentos} intento(s).")
            if o:
                print("  Prioridad:", o["prioridad_sugerida"], "| tipo:", o["tipo_condicion"], "| motivo:", o["motivo_prioridad"])
    if len(sys.argv) > 1:
        ruta = Path(sys.argv[1])
        print("ElevenLabs:", config.modelo_stt(), "| modo:", config.modo_transcripcion())
        if config.modo_transcripcion() != "real":
            print("  Falta ELEVENLABS_API_KEY en .env.")
            return
        t0 = time.time()
        try:
            texto = ia.transcribir(ruta.read_bytes(), ruta.name, TIPOS.get(ruta.suffix.lower(), "application/octet-stream"))
        except ia.ErrorIA as e:
            print("  FALLÓ:", e)
            return
        print(f"  Bien en {time.time() - t0:.1f} s. Texto: {texto or '(vacío)'}")


if __name__ == "__main__":
    main()
