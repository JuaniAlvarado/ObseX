# Hoja de ruta

Mejoras ordenadas por cuánto responden al desafío H02 y por esfuerzo. Cada una dice cuándo se considera hecha.
Antes de empezar cualquiera, cerrá el punto 1 de Pendientes en `docs/ESTADO.md`.

## 1. Salen directo del texto de H02 (horas)

### Resumen de cambio de turno
- **Por qué:** H02 dice que el turno siguiente puede desconocer una condición que sigue presente.
- **Qué:** una pantalla con todo lo aprobado y sin resolver, agrupado por lugar o equipo, con prioridad y antigüedad, lista para imprimir.
- **Base existente:** el informe de período (`static/informe.html`, filtro "Aprobadas y abiertas") ya lista lo aprobado y sin resolver, para imprimir. Falta agruparlo por lugar o equipo, la antigüedad y su prueba de API e interfaz.
- **Hecho cuando:** existe la pantalla en la aplicación de PC; una condición resuelta deja de aparecer; hay prueba de API y de interfaz.

### Asignar el seguimiento
- **Por qué:** H02 pide que supervisión pueda asignar el seguimiento. Hoy solo existe "resuelta".
- **Qué:** responsable, fecha y estado (abierta, en curso, resuelta) por observación aprobada.
- **Hecho cuando:** el revisor asigna y cambia el estado; el informe del equipo y el resumen de turno lo muestran; el CSV lo exporta; la migración de la base no rompe datos existentes.

### Indicadores del piloto
- **Por qué:** el piloto propuesto mide tiempo por registro y registros completos.
- **Qué:** panel con la mediana de tiempo entre grabado, recibido, ordenado y aprobado; porcentaje de fichas sin faltantes al primer intento; cantidad de repreguntas y de fichas corregidas por el revisor.
- **Hecho cuando:** los números salen de la base, sin estimaciones, y dicen sobre cuántos registros se calcularon.

### Reintentar (botón hecho; falta el modelo alternativo)
- **Qué:** el botón en la bandeja para volver a ordenar un registro que quedó "a mano" ya existe (ver `docs/ESTADO.md`). Falta el modelo alternativo automático si el principal falla (ítem 1.1 de `docs/propuestas/README.md`).
- **Hecho cuando:** hay prueba contra el servidor simulado para la falla y la recuperación.

## 2. Para un piloto (semanas)

- **Campos de la operadora:** la ficha como plantilla configurable (H02: "los campos que usa la operación"). Hoy el esquema es un archivo; falta poder cambiarlo sin tocar código y que la bandeja se arme sola.
- **Diccionario de la planta:** lista de equipos y lugares para reconocer bien los códigos y la jerga en la transcripción y en la ficha.
- **Manos libres:** leer en voz alta la pregunta que falta y aceptar la respuesta hablada (guantes, manos ocupadas).
- **Aviso al supervisor** sobre la ficha revisada, nunca antes: lo crítico (urgente revisado o CAPA crítica) se escala y la prioridad alta va al resumen del turno. No reemplaza el aviso por radio: la pantalla lo tiene que seguir diciendo.
- **Condiciones repetidas:** avisar cuando el mismo equipo o lugar acumula observaciones.
- **QR con contenido propio del equipo:** secciones editables "Cómo hacerlo funcionar" y "Cuidados" además del instructivo 3D.

## 3. Lo que hay que endurecer antes de usarlo con datos reales

- Contraseña individual o credencial corporativa, y sesiones que sobrevivan al reinicio.
- Dirección fija por https en lugar del túnel rápido.
- Cifrado de la carpeta de datos y registro de quién cambió qué.
- Acuerdo de datos con los proveedores: qué se guarda, por cuánto tiempo y dónde se procesa.
- Matriz de riesgo de la operadora en lugar de los criterios de ejemplo.
- Pruebas en campo: ruido, guantes, formas de hablar, señal real, teléfonos de gama baja.

## 4. Capacidades de campo (decididas por el dueño el 10/12/2026)

Estado crítico del equipo en el QR, observaciones positivas, ronda de inspección sin señal con parte consolidado,
reporte confidencial por sitio y plano con mapa de calor, en ese orden (el plano, después del piloto). Las decisiones
y el diseño están en `docs/decisiones/0025-capacidades-de-campo.md`; los hitos, con su "hecho cuando", son H32 a H36
del Bloque C3 de `docs/propuestas/enterprise/roadmap.md`.

## Lo que no hay que hacer

- Aprobar registros automáticamente.
- Completar campos que el relato no trae para que la ficha "quede linda".
- Exigir conexión o sesión para capturar.
