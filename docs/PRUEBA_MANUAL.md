# Plan de prueba manual en dispositivos reales

Las pruebas automáticas (`python -m tests`) corren en modo de prueba, en Chromium y en una computadora: dicen que el código
hace lo que se espera, no que funcione en campo. Este plan cubre lo que `docs/ESTADO.md` tiene como **Sin verificar** y solo
se puede comprobar con teléfonos, papel, ruido, guantes, señal de verdad y el paquete de Windows.

Cada caso tiene un código (por ejemplo `AND-3`). El resultado se anota en la [tabla del final](#registro-de-resultados), con
fecha. Cuando un caso pasa, quien lo probó (o producto-docs) mueve ese punto de "Sin verificar" a "Verificado" en
`docs/ESTADO.md`, con la fecha y el dispositivo, en el mismo cambio.

## Antes de empezar

- **Versión:** anotá la versión de ObseX (la muestra la aplicación) y el commit si se corre desde el código fuente.
- **Modo:** anotá si la aplicación está en **modo real** (con claves) o en **modo de prueba**. Lo que se pruebe en modo de prueba
  se anota así y no cuenta como verificado con los servicios reales (regla 1). Los casos marcados **[real]** solo valen con claves.
- **Datos:** usá una carpeta de datos propia para la prueba (`OBSEX_DATOS`), no la de un uso real. Relatos, nombres y equipos
  inventados (regla 7); fotos sin personas ni carteles de empresas reales.
- **Dispositivos:** anotá marca, modelo, sistema y navegador con su versión (por ejemplo "Android 15, Chrome 140").
- **Peligro inmediato:** en ningún caso se usa la aplicación para avisar un peligro real; el aviso por radio o teléfono va
  siempre primero (regla 5).

Preparación común: abrir la aplicación de PC (`ObseX.exe` o `python obsex_pc.py`) con `cloudflared` instalado, esperar la
dirección del túnel en la sección **Conexión** y tener a mano el QR de esa sección.

## 1. Android (Chrome)

| Código | Pasos | Resultado esperado |
|---|---|---|
| AND-1 | Con datos móviles, escanear el QR de la sección Conexión con la cámara. | Abre ObseX por https en Chrome, sin aviso de certificado. Se ve la pantalla de registro. |
| AND-2 | Si el ingreso está activado: entrar con un correo habilitado y la contraseña. Cerrar Chrome y volver a abrir. | Entra; el correo queda recordado. Una contraseña errada muestra el error, no se traba. |
| AND-3 | Tocar grabar. Aceptar el permiso del micrófono. Contar un relato de 20 a 30 s. Enviar. | Pide permiso una sola vez; graba con el contador; el registro aparece en la bandeja de la PC. **[real]** la transcripción se lee coherente con lo dicho. |
| AND-4 | Sacar una foto desde la pantalla de registro y enviar. | La foto llega a la bandeja, reducida, sin girar. |
| AND-5 | Activar modo avión. Grabar dos relatos. Cerrar Chrome. Volver a abrirlo sin señal. | La aplicación abre sin conexión, los dos registros figuran pendientes en el celular. |
| AND-6 | Desactivar modo avión con Chrome abierto. | Los dos registros se envían solos; en la bandeja aparece **una sola vez** cada uno. |
| AND-7 | Responder la repregunta por voz y por escrito (en dos registros distintos). | La respuesta llega y la ficha se actualiza en la bandeja. |
| AND-8 | Contar un relato con peligro inmediato (por ejemplo, olor a gas con gente cerca). | Aparece **Avisar ya** y el texto de que la aplicación no reemplaza el aviso por radio o teléfono. |
| AND-9 | Apagar la pantalla durante una grabación y durante un envío. | La grabación se corta o se conserva sin perder lo grabado; el envío se completa o queda en la cola. Nada se pierde. |

## 2. iPhone (Safari)

| Código | Pasos | Resultado esperado |
|---|---|---|
| IOS-1 | Escanear el QR de la sección Conexión con la cámara del iPhone. | Abre en Safari por https. |
| IOS-2 | Ingreso como en AND-2. | Igual que en Android. |
| IOS-3 | Grabar un relato en Safari. Aceptar el permiso del micrófono. Enviar. | Graba (el formato que entregue Safari es aceptado por el servidor) y el registro llega. **[real]** ElevenLabs transcribe el audio de Safari. |
| IOS-4 | Mirar los paneles sobre la foto de fondo (efecto de vidrio). | El desenfoque se ve; si no, el texto sigue legible sobre el fondo. |
| IOS-5 | Modo avión, grabar, cerrar Safari, volver a abrir sin señal, volver la señal. Igual que AND-5 y AND-6. | Abre sin conexión, guarda en la cola y envía una sola vez al volver la señal. |
| IOS-6 | Agregar ObseX a la pantalla de inicio. Abrir desde el ícono y escanear un QR de equipo. | Se confirma lo que dice `docs/GUIA.md`, sección 4: el QR abre en Safari, que guarda sus datos aparte del ícono. Anotar qué pasa con la cola de cada uno. |
| IOS-7 | Repregunta y **Avisar ya**, como AND-7 y AND-8. | Igual que en Android. |

## 3. QR impreso

| Código | Pasos | Resultado esperado |
|---|---|---|
| QR-1 | En **Equipos** (y en **Flota**, para las etiquetas de los vehículos), usar **Imprimir hoja de QR** en una impresora común, en A4, en blanco y negro. | Cada etiqueta sale completa, con el QR y el nombre del equipo legibles. |
| QR-2 | Escanear tres etiquetas con la cámara de un Android y de un iPhone, a 20 cm y a 1 m, con luz de día y con poca luz. | Abre ObseX con el equipo ya elegido. Anotar a qué distancia y con qué luz deja de leer. |
| QR-3 | Con el celular que ya abrió ObseX una vez con conexión, en modo avión, escanear una etiqueta. | Abre sin conexión y reconoce el equipo (`docs/GUIA.md`, sección 4). |
| QR-4 | Escanear una etiqueta arrugada, mojada o con polvo y otra pegada sobre una superficie curva. | Anotar si lee. Sirve para decidir material y tamaño de la etiqueta. |
| QR-5 | Cerrar y volver a abrir la aplicación de PC (cambia la dirección del túnel rápido) y escanear una etiqueta vieja. | No abre: es el límite conocido. Confirmar que el mensaje que ve el operador se entiende. |

## 4. Ruido **[real]**

Grabar el mismo relato (escrito de antemano, con un código de equipo, un lugar y una condición) en cada situación. Comparar la
transcripción con el texto leído y la ficha con lo que se dijo.

| Código | Pasos | Resultado esperado |
|---|---|---|
| RUI-1 | En silencio, a 20 cm del celular. | Línea de base: anotar palabras mal transcritas y si el equipo y el lugar quedaron bien. |
| RUI-2 | Al lado de un motor, compresor o bomba en marcha (o una grabación de ese ruido a volumen alto). | La transcripción conserva equipo, lugar y condición; si no, la ficha marca faltantes en vez de inventar (regla 3). |
| RUI-3 | Con viento sobre el micrófono, al aire libre. | Igual que RUI-2. |
| RUI-4 | Con protector auditivo puesto, hablando más fuerte, y con jerga de campo. | Anotar qué términos de jerga se pierden o se cambian. |
| RUI-5 | Medir el tiempo desde que se envía hasta que la ficha aparece en la bandeja, en cada caso. | Anotar el tiempo; si es mucho, repetir con `ANTHROPIC_MODEL=claude-haiku-5-5` (`docs/ESTADO.md`, pendiente 1). |

## 5. Guantes

| Código | Pasos | Resultado esperado |
|---|---|---|
| GUA-1 | Con guantes de trabajo comunes (sin punta táctil): abrir ObseX, grabar, parar, enviar. | Anotar qué botones no se pueden tocar o se tocan por error. |
| GUA-2 | Igual con guantes con punta táctil. | Se completa un registro sin sacarse los guantes. |
| GUA-3 | Con guantes: sacar una foto, elegir un equipo de la lista, responder la repregunta. | Anotar dónde hace falta sacarse los guantes. |
| GUA-4 | Con guantes y pantalla mojada o sucia. | Anotar toques fantasma o pantallas que no responden. |

## 6. Señal real de campo

| Código | Pasos | Resultado esperado |
|---|---|---|
| SEN-1 | En un lugar con señal débil (una o dos rayas, 3G o EDGE): grabar y enviar un relato con foto. | Se envía o queda en la cola; la pantalla dice qué pasó. Anotar cuánto tardó. |
| SEN-2 | Empezar un envío con señal y salir de la cobertura a mitad del envío. | El registro queda en la cola y se envía después **una sola vez**. |
| SEN-3 | Pasar un turno entero (o al menos 2 horas) entrando y saliendo de cobertura, con 5 registros o más. | Todos llegan, ninguno duplicado, la cola nunca queda trabada. Anotar el consumo de batería. |
| SEN-4 | Con la sesión vencida o sin sesión, y sin señal, grabar y después recuperar la señal. | Envía igual (regla 4): la cola no depende de la sesión. |
| SEN-5 | Celular reiniciado sin señal, con registros pendientes. | Al abrir ObseX los pendientes siguen ahí y se envían al volver la señal. |

## 7. Paquete de Windows (2.4.1)

En una computadora con Windows 10 u 11 que no tenga Python instalado (o una máquina virtual limpia).

| Código | Pasos | Resultado esperado |
|---|---|---|
| WIN-1 | Descargar `ObseX-Windows.zip` de la Release, descomprimir la carpeta completa y abrir `ObseX.exe`. | Si aparece "Windows protegió su PC", se abre con **Más información → Ejecutar de todas formas**. Abre la ventana de la aplicación. |
| WIN-2 | Abrir `ObseX.exe` desde adentro del `.zip`, sin descomprimir. | Avisa que faltan archivos; no queda colgado. |
| WIN-3 | Con Chrome instalado, y en otra prueba solo con Edge. | La ventana abre en modo aplicación con el navegador que haya. |
| WIN-4 | Con `cloudflared` instalado y sin instalar. | Con él, la sección Conexión muestra la dirección https y el QR; sin él, explica cómo instalarlo. |
| WIN-5 | Cargar las claves desde la sección Conexión y "Ya las guardé: recargar". | La aplicación informa los dos servicios en modo real sin reiniciar. |
| WIN-6 | **[real]** Grabar un relato desde un celular por el túnel. | La ficha ordenada por Claude aparece en la bandeja, sin pasar a "completar a mano". Si pasa, copiar el campo `error`. |
| WIN-7 | Primera apertura con datos nuevos: definir la contraseña; en otra prueba, "Ahora no". | Ofrece definirla; con "Ahora no" todo anda con el PIN del revisor. |
| WIN-8 | Apagar con el botón **Apagar ObseX** y, en otra prueba, cerrando la ventana. | No quedan procesos de ObseX ni de `cloudflared` en el Administrador de tareas. |
| WIN-9 | Abrir `Abrir ObseX.bat`. | Muestra el registro en una consola y abre la misma aplicación. |
| WIN-10 | Durante el ingreso en la ventana de la aplicación, mirar si el navegador ofrece guardar la contraseña. | Anotar qué ofrece (Chrome y Edge) y si guardarla rompe algo. |

## 8. Otros puntos sin verificar

| Código | Pasos | Resultado esperado |
|---|---|---|
| OTR-1 | **[real]** Con las dos claves, cinco relatos distintos desde un celular. | Cada ficha sale de Claude (no "simulado"); lo que el relato no dice queda como faltante o deducido. Anotar el tiempo de cada una. |
| OTR-2 | El cliente de `integraciones/v0` dentro de un proyecto real de v0 o publicado en Vercel, contra el servidor por el túnel. | Graba, guarda sin conexión y envía una sola vez, como en `tests/prueba_cliente_v0.py`. |

## Registro de resultados

Una fila por caso y por dispositivo. **Resultado:** `bien`, `falla` o `parcial`. **Modo:** `real` o `prueba`. En una falla,
anotá qué se vio (y una captura, sin datos de personas) y abrí un aviso para el dueño del área.

| Fecha | Código | Dispositivo y versión | Versión de ObseX | Modo | Resultado | Quién | Notas |
|---|---|---|---|---|---|---|---|
| | | | | | | | |
