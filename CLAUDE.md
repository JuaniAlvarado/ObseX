# ObseX

Registro de condiciones observadas en campo: el operador lo cuenta con la voz desde el celular, aunque no haya señal;
el servidor lo transcribe (ElevenLabs) y lo ordena en una ficha (Claude); un referente de HSE revisa y aprueba.
Nació en el hackathon Vaca Muerta Build (9/12/2026), vertical HSE, desafío H02.
Es un proyecto de un equipo de tres: Lautaro Kidyba, Juan Ignacio Alvarado (Juani) y Santiago Cheuqueta.

Antes de un cambio grande leé `docs/ESTADO.md` (qué está verificado y qué no) y `docs/HOJA_DE_RUTA.md` (qué sigue).
La guía técnica completa es `docs/GUIA.md`. El material del hackathon está en `docs/hackathon/`.

## Cómo se corre

- Python 3.10 o más. `pip install -r requirements.txt`. Para las pruebas: `pip install -r requirements-dev.txt` y `playwright install chromium`.
- Servidor solo: `python iniciar.py` (http://localhost:8000). Opciones: `--puerto N`, `--limpiar`.
- Aplicación de escritorio (servidor, túnel y ventana): `python obsex_pc.py`. Opciones: `--puerto N`, `--sin-tunel`, `--red`, `--limpiar`.
- Sin claves corre en **modo de prueba** (también con `MODO=simulado`): la ficha sale de reglas simples y queda rotulada "simulado".
- Configuración en `.env` (modelo: `.env.example`). `OBSEX_DATOS` cambia la carpeta de datos; usala para no pisar datos reales.
- Los ejemplos de este archivo son de bash. En PowerShell las variables se definen antes del comando: `$env:MODO = "simulado"`.

## Pruebas

Correlas antes de cada commit que toque `app/` o `static/`. Todas corren en modo de prueba, sin servicios reales.

```bash
python tests/prueba_llamadas_externas.py                       # pedidos a ElevenLabs y Claude contra servidores simulados
python tests/prueba_modelo_sin_forzar.py                       # modelo que rechaza la herramienta obligatoria
MODO=simulado OBSEX_DATOS=/tmp/obsex-a python iniciar.py &     # carpeta de datos vacía
python tests/prueba_api.py http://127.0.0.1:8000
python tests/prueba_navegador.py http://127.0.0.1:8000
python -m tests                                                # los 14 conjuntos (--lista los muestra)
```

`tests/prueba_acceso.py`, `tests/prueba_escritorio.py` y `tests/prueba_cliente_v0.py` necesitan cada una su propia instancia
recién creada: el comando exacto está en la cabecera de cada archivo, y `python -m tests` las arma solas
(es lo que corre `.github/workflows/pruebas.yml`, en Linux y Windows).
`tests/prueba_claves.py` es la única que llama a los servicios reales: no la corras sin que te lo pidan.

## Mapa del código

- `app/main.py`: solo arma la aplicación (FastAPI): base, arranque, middlewares, los routers de `app/rutas/` y los archivos estáticos, en ese orden. Menos de 80 líneas y sin rutas propias.
- `app/rutas/`: las rutas por área (`celular`, `acceso`, `equipos`, `revision`, `pc`, `paginas`). `dependencias.py`: `Host`, sesión, `exigir_revisor` y `solo_local` (la PC, solo desde la propia computadora). No importan `app/bd/`.
- `app/servicios/`: la lógica, sin FastAPI (procesamiento, registros, revisión, equipos, CSV, archivos); los rechazos son `Rechazo`. Capas en un solo sentido: `main.py` → `rutas/` → `servicios/` → `bd/` (ADR 0009).
- `app/ia.py`: voz a texto y estructura del relato con `urllib`; modo de prueba; validación contra el esquema y pase a "a mano".
- `app/acceso.py`: correos habilitados, contraseña (PBKDF2), sesiones en memoria y bloqueo por intentos.
- `app/bd/`: SQLite (`registros`, `observaciones`, `equipos`): conexión (`conexion.py`), migraciones numeradas con copia previa (`esquema.py`, `migraciones/`: `0001` esquema 2.4.1, `0002` flota, que suma a `equipos` clase, km, responsable y vencimientos) y las consultas de cada tabla, con los equipos y vehículos de ejemplo (patentes ficticias). `app/config.py`: `.env` y modos. `app/validar.py`: validador del esquema. `app/pc.py`: estado que comparte el servidor con la aplicación de PC.
- `prompts/`: instrucciones del modelo y `esquema_respuesta.json`, que es la fuente de verdad de los campos de la ficha.
- `static/`: interfaz sin frameworks ni paso de compilación. `index.html` + `app.js` (celular), `revisor.*` (bandeja),
  `equipos.*` (equipos y QR), `flota.html` (vehículos; usa `equipos.js`), `informe.*` (informes para imprimir, PDF o correo),
  `pc.*` (aplicación de PC), `acceso.js` (ingreso), `tema.js` (tema sol o noche), `holograma.js` (instructivo 3D), `sw.js`,
  `estilos.css`, `fondo-acceso.svg` y `portada.svg`.
- `obsex_pc.py`: arranca el servidor, el túnel de `cloudflared` y la ventana (Chrome o Edge en modo aplicación).
- `fuentes_lanzador/`: fuente de `ObseX.exe`. El paquete de Windows (`runtime/` y el `.exe`) va como Release, no se versiona.
- `integraciones/v0/`: cliente para conectar una interfaz hecha en v0. `herramientas/video/`: guiones del video de demostración.
- `docs/decisiones/`: registro de decisiones (ADR), con formato e índice en su `README.md`. `docs/propuestas/`: propuestas del equipo de agentes, sin aprobar; índice y plan en `docs/propuestas/README.md`.

## Equipo de agentes

- Hay un agente por área en `.claude/agents/` (arquitectura, backend-ia, frontend-campo, diseno-ux, seguridad-datos, calidad-pruebas, producto-docs, plataforma-entrega). Cada uno dice de qué archivos es dueño y cuáles no toca. Se abre con `claude --agent <rol>`, en su propio worktree.
- Los agentes proponen y ejecutan; las personas deciden, aprueban y fusionan. Cómo se trabaja: `docs/propuestas/equipo-y-proceso.md` y `docs/CONTRIBUIR.md`.
- El plan unificado, las decisiones pendientes y el primer paso de cada agente están en `docs/propuestas/README.md`.

## Reglas del proyecto

1. **Nada simulado se presenta como real.** Lo que sale del modo de prueba lleva el rótulo en pantalla, en capturas y en videos. No lo quites ni lo recortes.
2. **La IA propone, decide una persona.** Ningún registro se aprueba solo. Se guarda lo que propuso el modelo (`datos_ia`) y lo que quedó (`datos_final`).
3. **No inventar datos.** Lo que el relato no dice queda como faltante o como deducido, según `prompts/sistema_estructurar.md`. No relajes esas reglas para que la ficha "quede completa".
4. **Sin señal primero.** Capturar y enviar no puede depender de la red ni de una sesión: la cola del celular no se puede trabar. Los envíos son idempotentes (un identificador por registro).
5. **Peligro inmediato:** la aplicación no reemplaza el aviso por radio o teléfono, y la pantalla lo dice. No lo saques.
6. **Secretos:** `.env` y `datos/` no se versionan. No escribas claves ni contraseñas en el código, en la documentación, en los commits ni en los mensajes. Para probar usá el modo de prueba o los servidores simulados.
7. **Datos de ejemplo ficticios.** Personas, equipos y relatos de ejemplo son inventados: sin empresas, yacimientos ni personas reales.
8. **Pocas dependencias.** En ejecución solo `fastapi`, `uvicorn` y `python-multipart`; las llamadas externas van con `urllib`. No sumes paquetes ni frameworks de interfaz sin acordarlo.
9. **API de Claude:** hay modelos que rechazan la herramienta obligatoria (`tool_choice`). `app/ia.py` ya prueba y cambia de camino: no vuelvas a un pedido único y forzado, y no agregues parámetros opcionales sin un camino de respaldo y su prueba.
10. **Idioma:** interfaz, documentación, nombres de variables y commits en español rioplatense. La interfaz trata de vos.
11. **Estilos:** los colores y medidas salen de las variables de `:root` en `static/estilos.css`; no escribas colores sueltos en los componentes.
12. **Service worker:** si agregás o renombrás archivos de `static/`, sumalos a la lista de `static/sw.js` y subí el número de `obsex-vN`.

## Git

- Esta carpeta puede llegar sin historial de git: si no hay repositorio, inicializalo antes del primer cambio. El repositorio está publicado en https://github.com/JuaniAlvarado/ObseX (remoto de referencia); no lo subas a otra cuenta ni empujes sin que te lo pidan.
- Una rama por cambio y pull request a `main`. El flujo de pruebas para GitHub Actions está en `.github/workflows/pruebas.yml`.
- Mensajes de commit en español, en infinitivo ("Agregar…", "Corregir…").
- Si cambia el comportamiento, actualizá `docs/GUIA.md` y `docs/ESTADO.md` en el mismo cambio.
