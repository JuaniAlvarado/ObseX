# 0005. Dónde corre el sistema: PC mejorada para el piloto, nube por cliente como producto

- **Estado:** Aceptada (confirmada por el dueño del proyecto el 10/12/2026, al aprobar la Fase 1 del roadmap enterprise)
- **Fecha:** 10/12/2026
- **Quién decide:** el equipo. Prepara la decisión Lautaro (supervisa plataforma-entrega, según la propuesta de ADR 0004)
- **Origen:** decisión 4 de `docs/propuestas/README.md`, sección 3; detalle en `docs/propuestas/plataforma-y-seguridad.md`, sección 4

## Contexto

**Hoy (verificado en el código):**

- El servidor corre en un hilo del mismo proceso que abre la ventana de la aplicación de PC (`obsex_pc.py:176-180`), o solo
  con `python iniciar.py`, que levanta un único proceso de `uvicorn` (`iniciar.py:48`).
- Los celulares llegan por un túnel rápido de Cloudflare (`obsex_pc.py:104-151`). Su dirección cambia en cada arranque: se
  publica en `URL_PUBLICA` al conectar (`obsex_pc.py:141`) y se borra al cerrar (`obsex_pc.py:148`). Los QR de conexión
  dependen de esa dirección; los QR de equipo usan `/e/CÓDIGO` (`app/main.py:789`) sobre la misma base. Cloudflare documenta
  el túnel rápido como solo para pruebas (fuente en `plataforma-y-seguridad.md`, no verificada en esta sesión).
- Hay estado que vive en la memoria de un único proceso: sesiones e intentos fallidos (`app/acceso.py:27-28`), estado de la
  aplicación de PC (`app/pc.py:4-10`) y modelos que rechazan la herramienta obligatoria (`app/ia.py:87`). Correr más de un
  proceso o detrás de un balanceador rompe el inicio de sesión sin aviso (`docs/propuestas/arquitectura.md`, punto 9).
- Una base SQLite por instalación, sin concepto de cliente ni de sitio (`app/db.py:9-51`), con WAL (`app/db.py:71`).

**Restricción que no cambia con ninguna opción:** la cola del celular (ADR 0003, regla 4) sigue igual; solo cambia adónde envía.

**Lo que esta decisión arrastra:** dónde quedan los datos (decisión 9, transferencia fuera del país), el ingreso corporativo
(ADR 0006: los proveedores OIDC exigen registrar de antemano la dirección de vuelta, cosa imposible con una dirección que cambia
en cada arranque) y gran parte del trabajo de las Etapas 1 y 2.

## Opciones

Costos de infraestructura: órdenes de magnitud estimados por el área de plataforma para cotizar, **no presupuestos ni precios
verificados** (`plataforma-y-seguridad.md`, sección 4).

| Opción | Qué es | Costo | Esfuerzo | Riesgo | Depende de |
|---|---|---|---|---|---|
| **A. PC mejorada** | Lo de hoy, como servicio de Windows que arranca solo, túnel con nombre en un dominio propio, copias diarias, BitLocker. | Dominio: decenas de USD por año. | Días (S–M, punto 1.6 del plan). | Una sola máquina; si la apagan, se cae para todos. Soporte remoto difícil. | Un dominio y una cuenta de Cloudflare del equipo. |
| **B. Servidor en la planta del cliente** | Una VM o un equipo del cliente, en su red. | Lo pone el cliente. | Semanas: instalador, actualización remota, monitoreo. | Cada instalación distinta; actualizar muchas. El celular en campo igual tiene que llegar a ese servidor. | Área de sistemas del cliente. |
| **C. Nube administrada, una base por cliente** | Un servicio nuestro, un subdominio y una base SQLite por cliente, copias y cifrado del proveedor. | Decenas a pocos cientos de USD por mes al principio, más el consumo de IA. | Semanas (M–L, punto 2.3). | Datos fuera de la planta y posiblemente del país; dependencia del proveedor; sacar el estado de memoria antes de escalar. | Decisión 9 (datos fuera del país), contrato de procesamiento de datos, `/api/salud` y registros. |
| **D. Híbrido** | C por defecto y B para quien no acepte nube, con el mismo paquete. | Suma de C y B. | El de C más empaquetar B. | Dos variantes para mantener y probar. | Lo de B y lo de C. |

## Recomendación

**En etapas, no una sola respuesta:**

1. **A para el piloto** (Etapa 1). Es lo único que deja QR impresos que no se rompen al reiniciar la PC, con días de trabajo.
2. **C como producto** (Etapa 2), con una base por cliente y **un solo proceso por cliente** mientras el estado siga en memoria.
   Pasar a varios procesos exige antes sesiones en la base (punto 1.5 del plan) y es otro ADR.
3. **B a pedido**, solo cuando un cliente no acepte nube y pague la instalación. Empaquetar en contenedor sirve para B y C; sumar
   Docker como herramienta de despliegue (no de ejecución) es una decisión aparte.

Esto deja D como el destino posible, sin comprometerse a mantener dos variantes antes de tener el segundo cliente.

**Ojo con el orden:** la decisión 3 (primer cliente: contratista u operadora) cambia el énfasis. Con un contratista, C llega
antes; con una operadora grande, puede que B sea condición para entrar.

## Consecuencias

- **A favor:** el piloto arranca sin infraestructura nueva; el producto no se ata a una PC que alguien puede apagar; la
  separación por base de cliente aísla datos sin cambiar las consultas.
- **En contra:** A sigue siendo una sola máquina; si falla durante el piloto, se cae el servicio (los registros quedan en la cola
  de los celulares, ADR 0003, pero nadie los ordena hasta que vuelva). C saca datos de la planta y obliga a resolver la decisión 9
  antes del primer dato real.
- **Restricción nueva que hay que escribir:** "un proceso por instalación" pasa de accidente a regla, hasta otro ADR.
- **Pendiente:** precios reales de dominio, nube y firma de código; la región de nube (no se confirmó que haya región de los
  proveedores grandes en Argentina, `plataforma-y-seguridad.md`, sección 4).

## Qué la haría cambiar

- Un cliente que exija datos en el país o en su red desde el primer día: B pasa adelante (o un proveedor local).
- Que el costo de IA por registro medido en el piloto haga inviable C al precio de venta (decisión 10).
- Que un cliente pida alta disponibilidad: PostgreSQL y varios procesos (punto 3.2 del plan), con su propio ADR.

## Dónde se ve en el código

- `obsex_pc.py:104-151` (túnel rápido), `obsex_pc.py:141` y `148` (dirección pública que cambia), `obsex_pc.py:176-180` (servidor
  en un hilo), `iniciar.py:48` (un proceso, toda la red).
- `app/acceso.py:27-28`, `app/pc.py:4-10`, `app/ia.py:87`: estado en memoria de un proceso.
- `app/db.py:9-51` y `app/db.py:71`: una base por instalación, con WAL.

## Cómo se verifica

- Para A (punto 1.6 del plan): un QR impreso sigue funcionando después de reiniciar la PC; una restauración de copia probada y
  anotada en `docs/ESTADO.md`.
- Para C (punto 2.3): `/api/salud` responde; dos clientes de prueba no ven datos del otro.
- En todas: `tests/prueba_navegador.py` sigue pasando la recarga sin conexión (la cola no cambia).
