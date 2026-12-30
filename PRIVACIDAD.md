# Privacidad

**Aikest no envía datos de uso por su cuenta.** Solo puedes hacerlo tú, a mano, con el informe voluntario.

## Qué se guarda en tu PC
- **Registros del panel de FPS** (`telemetria\registros`): fecha y hora, rendimiento, batería del visor y de los mandos, mando que lleva el panel, ajustes de vídeo y versión de Aikest. Solo mientras el panel está puesto. No se borran solos.
- **Ajustes y visores conocidos** (`alvr\session.json`): incluye la dirección de tu visor en tu red. No lo compartas.
  Junto a él puede haber copias, `session_old.json` y `session_invalid.json`, con lo mismo.
- **Errores** (`alvr\crash_log.txt`): hora y mensaje. Puede incluir el identificador de tu visor. No se borra solo.
- **Grabaciones** (`recording`), solo si activas la grabación en los ajustes: son vídeo de tu partida y no se borran solas.
- **Medidas de imagen** (`alvr\medir-imagenes.csv`), solo si usas la herramienta para desarrolladores: tiempos y movimiento de la cabeza, sin imágenes.
- **Mensajes del panel y del escritorio en VR** (`telemetria\telemetria.log` y `escritorio-vr\escritorio.log`): avisos y errores, que pueden incluir rutas de tu PC. Se empiezan de nuevo cada vez que abres Aikest.
- **Tu informe** (`informe-aikest.json`), solo si eliges guardarlo.

Puedes borrar los registros cuando quieras. Al borrar la carpeta de Aikest, desaparece todo lo anterior.

Fuera de esa carpeta quedan `uv` y sus descargas, si instalaste el panel. También `alvr_firewall_rules.bat`, en la carpeta temporal de Windows, con la ruta de Aikest. En algunos casos, además, dos imágenes del panel en esa misma carpeta, llamadas `mivrchatlink-panel0.png` y `mivrchatlink-panel1.png`.

## El informe voluntario
Lo crea **Crear informe.bat**. Te lo enseña entero, pregunta antes de guardarlo y pregunta otra vez antes de abrir la página de envío.

| Incluye | No incluye |
|---|---|
| Modelo de procesador, gráfica y visor | Tu nombre, usuario o correo |
| Memoria RAM aproximada y Windows 10 u 11 | IP, nombre de la red o números de serie |
| Versión de Aikest y ajustes de vídeo | Fecha y hora de juego |
| FPS, retraso, velocidad y pérdidas de la conexión, temperaturas y uso, resumidos por sesión | Salas, amigos, avatares, voz o imagen |
| Duración de las últimas 5 sesiones | Archivos, rutas o programas abiertos |

**Para qué se usa:** para saber en qué equipos va mal Aikest y mejorar los perfiles. No se vende ni se usa para publicidad.

**Dónde queda:** en las incidencias de este repositorio de GitHub. **Es público** y aparece junto a tu usuario, así que ahí deja de ser anónimo. GitHub trata los datos de tu cuenta según su [declaración de privacidad](https://docs.github.com/es/site-policy/privacy-policies/github-general-privacy-statement).

**Cuánto tiempo:** mientras sirva para mejorar Aikest.

**Cambiar de idea:** puedes editar tu informe, pero GitHub puede conservar la versión anterior en el historial. Para que se borre, pídelo con un comentario en él. Quien mantiene el proyecto ([AikoKeiko1](https://github.com/AikoKeiko1)) lo eliminará. Otras personas podrían haberlo copiado antes.

**Es opcional:** Aikest funciona igual si no envías nada.

## Otras conexiones
- El PC y el visor se comunican por tu red local.
- Si conectas el visor por cable, Aikest puede descargar de Google la herramienta ADB.
- Aikest trae desactivado el aviso de versiones nuevas. Si lo activas, lo consulta en GitHub al abrirse.
- Con Aikest abierto y SteamVR cerrado, el PC escucha en tu red local si tu visor lo busca. Solo hace caso a los visores en los que has pulsado **Confiar**, pero los reconoce por su nombre y otro equipo de tu red podría copiarlo. Se puede apagar en los ajustes.
- Los ajustes de Aikest solo se pueden cambiar desde tu propio PC.
- Si aceptas el panel de FPS, `winget` y `uv` descargan lo que necesita.
- SteamVR, VRChat y Meta tienen sus propias normas.
