## Qué cambia

<!-- Una o dos frases. Si cierra un issue: "Cierra #N". -->

## Por qué

<!-- El problema o el punto de docs/HOJA_DE_RUTA.md que responde. -->

## Rol y archivos

- Rol que hizo el cambio: <!-- arquitectura | backend-ia | frontend-campo | diseno-ux | seguridad-datos | calidad-pruebas | producto-docs | plataforma-entrega | persona sin agente -->
- Áreas tocadas y su dueño (ver `docs/propuestas/equipo-y-proceso.md`, sección 3):

## Cómo se probó

<!-- Pegá el resumen de cada conjunto que corriste (cantidad de "ok" y de fallos). Todo en modo de prueba. -->

- [ ] `python tests/prueba_llamadas_externas.py`
- [ ] `python tests/prueba_modelo_sin_forzar.py`
- [ ] `python tests/prueba_api.py` (servidor con `MODO=simulado` y una `OBSEX_DATOS` vacía)
- [ ] `python tests/prueba_navegador.py`
- [ ] Otras, si corresponde: `prueba_acceso.py`, `prueba_escritorio.py`, `prueba_cliente_v0.py` (cada una con su instancia nueva)
- [ ] Chequeo nuevo o modificado que cubre el cambio (o por qué no hace falta)

## Verificado y sin verificar

<!-- Separá lo que se probó de verdad (con servicios reales, en un celular o en Windows) de lo que solo pasó en modo de prueba.
     Nada probado solo en modo de prueba se presenta como verificado en real. -->

- Verificado:
- Sin verificar:

## Reglas de CLAUDE.md

- [ ] Nada simulado se presenta como real; el rótulo "simulado" sigue visible.
- [ ] La IA propone y decide una persona: ningún registro se aprueba solo.
- [ ] No se inventan datos ni se relajaron las reglas de `prompts/sistema_estructurar.md`.
- [ ] Capturar y enviar siguen sin depender de la red ni de una sesión; los envíos siguen siendo idempotentes.
- [ ] El aviso de peligro inmediato sigue en pantalla.
- [ ] Sin claves, contraseñas, `.env` ni archivos de `datos/` en el cambio.
- [ ] Datos de ejemplo ficticios.
- [ ] Sin dependencias nuevas (o hay un registro aceptado en `docs/decisiones/`).
- [ ] Colores y medidas desde `:root` en `static/estilos.css`.
- [ ] Si se agregaron o renombraron archivos de `static/`: lista de `static/sw.js` actualizada y `obsex-vN` subido.

## Documentación

- [ ] `docs/GUIA.md` y `docs/ESTADO.md` actualizados si cambió el comportamiento.
- [ ] Entrada en "Sin publicar" de `CHANGELOG.md`.
- [ ] Registro en `docs/decisiones/` si la decisión cuesta revertir.

## Capturas

<!-- Si cambió lo que se ve: antes y después, en modo de prueba, con el rótulo visible. -->

## Para el siguiente rol

<!-- Qué queda pendiente, para qué rol y en qué archivos. "Nada" si no hay. -->
