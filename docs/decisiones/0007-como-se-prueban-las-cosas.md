# 0007. Cómo se prueban las cosas: orquestador propio, CI también en Windows y falsos en Python

- **Estado:** Aceptada (confirmada por el dueño del proyecto el 10/12/2026, al aprobar la Fase 1 del roadmap enterprise)
- **Fecha:** 10/12/2026
- **Quién decide:** el equipo. Prepara la decisión Lautaro (supervisa calidad-pruebas y plataforma-entrega, según la propuesta
  de ADR 0004)
- **Origen:** decisión 11 de `docs/propuestas/README.md`, sección 3; detalle en `docs/propuestas/arquitectura.md`, sección 3

## Contexto

- Hay siete conjuntos de pruebas con 186 chequeos (`docs/GUIA.md:174`), más `tests/prueba_claves.py`, que llama a los servicios
  reales y no se corre sin pedido. Todos corren en modo de prueba.
- **No hay un punto de entrada.** La orquestación está en bash dentro de `.github/workflows/pruebas.yml:40-85`: arrancar
  instancias en segundo plano con `&`, esperar con bucles de `curl`, una instancia nueva por conjunto para acceso, escritorio y
  cliente v0, y `chmod +x` de los falsos (línea 79). La integración continua corre solo en `ubuntu-latest` (línea 12).
- **La aplicación de escritorio es para Windows, pero su prueba no corre en Windows tal como está.** Los falsos del túnel y
  del navegador son guiones de bash (`tests/falsos/cloudflared`, `tests/falsos/navegador`, `#!/bin/bash`); `obsex_pc.py` toma su
  ruta de `OBSEX_NAVEGADOR` y `OBSEX_CLOUDFLARED` (líneas 63 y 86) y los ejecuta directo con `subprocess.Popen` (líneas 112 y
  213), cosa que Windows no puede hacer con un guion de bash.
- El 10/12/2026 se corrieron los 186 chequeos en una PC con Windows 11 y Python 3.14 y pasaron todos, pero para acceso y
  escritorio se usaron envoltorios `.cmd` hechos a mano fuera del repositorio (`docs/propuestas/README.md`, sección 5).
- La función `chequeo` está copiada en siete archivos, cada una con su contador y su `sys.exit` (`arquitectura.md`, punto 17).
- **Estado en curso:** el plan (sección 4 del README de propuestas) ya puso a calidad-pruebas a escribir el orquestador
  (`tests/__main__.py`) y a plataforma-entrega a escribir los falsos en Python y el enganche en `obsex_pc.py`, cada uno en su
  rama y sin fusionar. Este ADR es lo que el equipo tiene que aprobar para que esas ramas entren; si se rechaza, esas ramas
  se descartan o se rehacen.

## Opciones

Son tres preguntas separadas; se pueden aceptar por partes.

**1. Cómo se orquestan las pruebas**

| Opción | Costo | Riesgo | Dependencias |
|---|---|---|---|
| **A. Orquestador propio `python -m tests`** (`arquitectura.md`, sección 3.1): carpeta de datos temporal y puerto libre por conjunto, `MODO=simulado`, espera con `urllib`, apaga la instancia aunque la prueba falle, tabla final; se niega a correr `prueba_claves.py`. | ~150 líneas (estimación). Los `prueba_*.py` no cambian. | Código de pruebas propio que mantener. Si se olvida neutralizar variables de `.env` (`PIN_REVISOR`, `USUARIOS`, `URL_PUBLICA`), las pruebas dan distinto en cada PC (`arquitectura.md`, 3.1, punto 3). | Ninguna. |
| **B. pytest con fixtures que levantan instancias** | Reescribir siete archivos y 186 chequeos a `assert`. | Mezclar la reescritura con la reorganización del código hace difícil saber qué rompió qué. | `pytest`, solo de desarrollo (no choca con la regla 8, va en `requirements-dev.txt`). |
| **C. Dejar todo como está y documentar Windows** | Nada de código. | La prueba de escritorio sigue sin poder correrse en Windows desde el repositorio; la orquestación sigue en bash. | Ninguna. |

**2. Integración continua en Windows**

| Opción | Costo | Riesgo |
|---|---|---|
| **Sí: segunda fila de la matriz con `windows-latest`** | Más minutos de Actions; en repositorios privados los minutos de Windows se cobran más caros que los de Linux (a confirmar con el plan de GitHub que se elija). Requiere A (o B): el bash del flujo no corre en Windows. | Pruebas de interfaz con Playwright más lentas o inestables en Windows (no medido). |
| **No: Windows a mano antes de cada versión** | Una persona con una PC con Windows en cada versión. | Se rompe algo de Windows y nadie lo ve hasta publicar. |

**3. Enganche en `obsex_pc.py` para los falsos en Python**

| Opción | Costo | Riesgo |
|---|---|---|
| **Sí:** si `OBSEX_CLOUDFLARED` u `OBSEX_NAVEGADOR` terminan en `.py`, se ejecutan como `[sys.executable, ruta, …]` (`arquitectura.md`, 3.3). | Unas cinco líneas en código de producción; desaparece el `chmod` del flujo. | Código de producción que solo usan las pruebas. Se activa únicamente con variables que ya existen y que solo definen las pruebas. |
| **No:** el orquestador genera envoltorios `.cmd` o `sh` en una carpeta temporal. | Cero cambios en `obsex_pc.py`. | Al apagar, `terminate()` cierra `cmd.exe` y no el Python que lanzó: quedan procesos huérfanos (`arquitectura.md`, 3.3, con fuente de CPython). |

## Recomendación

**A + CI en Windows + enganche**, que es lo que ya está en marcha:

1. Orquestador propio ahora. pytest solo si aparecen pruebas unitarias de las capas nuevas (`app/bd/`, `app/servicios/`, ver
   ADR 0008) y el equipo lo acuerda con su ADR.
2. Segunda fila `windows-latest` cuando el orquestador esté fusionado. Si los minutos o la inestabilidad molestan, se corre
   Windows solo en `main` y en los pull requests que toquen `obsex_pc.py`, `iniciar.py`, `app/pc.py` o `tests/falsos/`.
3. Enganche de cinco líneas en `obsex_pc.py`, porque deja de haber procesos huérfanos y la prueba de escritorio corre igual en
   las tres plataformas.

## Consecuencias

- **A favor:** un comando para todo (`python -m tests --todas`) en Linux, Mac y Windows; el flujo de CI pasa a dos pasos; nadie
  toca `datos/` ni usa claves de `.env` por accidente; `prueba_claves.py` queda fuera por diseño.
- **En contra:** el orquestador es código nuestro sin el ecosistema de pytest (filtros, informes estándar). El enganche es código
  de producción que existe solo para probar.
- **Pendiente:** actualizar `CLAUDE.md` (sección "Pruebas"), `docs/GUIA.md` (sección 8) y `docs/CONTRIBUIR.md` cuando se fusione
  el orquestador (paso 3 del plan de `arquitectura.md`); borrar los falsos de bash.

## Qué la haría cambiar

- Que el orquestador pase de unas 300 líneas o empiece a reimplementar lo que pytest ya hace: reconsiderar B.
- Que la fila de Windows falle seguido por motivos ajenos al código: bajarla a `main` y a pull requests que toquen el escritorio.
- Que el equipo prefiera no tener código de prueba en `obsex_pc.py`: envoltorios, aceptando el problema de los procesos huérfanos.

## Dónde se ve en el código

- `.github/workflows/pruebas.yml:12` (solo Ubuntu), `40-85` (orquestación en bash), `79` (`chmod`).
- `tests/falsos/cloudflared` y `tests/falsos/navegador` (bash); `obsex_pc.py:63`, `86`, `112` y `213`.
- `app/config.py:44-54`: `MODO=simulado` fuerza el modo de prueba aunque haya claves.

## Cómo se verifica

- `python -m tests --todas` da los mismos 186 chequeos que hoy, en Linux y en una PC con Windows del equipo.
- La integración continua corre las dos filas en verde.
- `python -m tests prueba_claves` (o como se llame el pedido) se niega a correr.
