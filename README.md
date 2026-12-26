<p align="center"><img src="imagenes/aikest-icono.png" width="140" alt="Logotipo de Aikest"></p>

# Aikest

Juega a **VRChat y otros juegos de SteamVR** de tu PC en un visor **Meta Quest**, por Wi-Fi y sin cable.

Incluye tu escritorio dentro de VR, perfiles para VRChat y un panel de rendimiento.

**Versión 0.2.2.** [Qué cambia](#novedades) · [Cómo actualizar](#actualizar)

Es una versión modificada de [ALVR 20.14.1](https://github.com/alvr-org/ALVR). No tiene relación con los autores de ALVR, con Meta, con Valve ni con VRChat.

> **Es una versión de prueba.** Solo se ha probado en un PC con Windows 11 y AMD RX 9070 XT, y en un Quest 3S. En otros equipos puede fallar.

| En el PC | En el visor |
|---|---|
| ![Aikest en el PC](imagenes/app-pc.png) | ![Pantalla de inicio en el visor](imagenes/sala-quest.png) |

## Descargas

| Para | Archivo |
|---|---|
| PC (Windows) | [Aikest-PC.zip](descargas/Aikest-PC.zip) |
| Visor (Quest) | [Aikest-Quest.apk](descargas/Aikest-Quest.apk) |

Abre cada enlace y pulsa el botón de descarga (**Download raw file**). Hacen falta **los dos**. La app del visor es la misma desde la 0.1.

## Qué necesitas

- Windows 10 u 11 de 64 bits y una tarjeta gráfica dedicada **AMD o NVIDIA**. Con gráficas **Intel** no funciona, porque falta su codificador de vídeo. NVIDIA todavía no se ha probado.
- [Steam](https://store.steampowered.com/about/) con [SteamVR](https://store.steampowered.com/app/250820/SteamVR/) instalado y abierto al menos una vez.
- Un Meta Quest. Debería servir desde el Quest 2, pero solo se ha probado el 3S.
- El PC conectado **por cable** al router y el visor en Wi-Fi de **5 o 6 GHz**, los dos en la misma red.
- Un cable USB, solo para instalar la app en el visor.
- Una cuenta de desarrollador de Meta, gratuita.

---

## Paso 1. Instalar en el PC

1. Descarga **Aikest-PC.zip**.
2. Haz clic derecho sobre el archivo, elige **Propiedades**, marca **Desbloquear** si aparece y acepta.
3. Haz clic derecho otra vez y elige **Extraer todo**. Usa una carpeta fija, por ejemplo `C:\Aikest`. No lo abras desde dentro del ZIP ni muevas la carpeta después.
4. Abre la carpeta y haz doble clic en **Jugar.bat**.
5. Si Windows avisa de que no reconoce la aplicación, es porque no lleva firma de pago. Si confías en este proyecto, pulsa **Más información > Ejecutar de todas formas**.
6. Se abre el asistente. Pulsa **Siguiente** hasta la página **Firewall**. Allí, pulsa **Añadir reglas de firewall** y acepta el permiso.
7. Elige un perfil. Si no sabes cuál, **Equilibrado**.
8. Pulsa **Terminar**.

Si dice que falta `VCRUNTIME140.dll` o `MSVCP140.dll`, instala [Visual C++ de Microsoft (x64)](https://aka.ms/vs/17/release/vc_redist.x64.exe) y vuelve a probar.

## Paso 2. Activar el modo desarrollador del Quest

Solo se hace una vez.

1. Entra en [developers.meta.com](https://developers.meta.com/horizon/) con la cuenta de tu visor y crea una organización. Vale cualquier nombre. Meta puede pedirte verificar la cuenta.
2. En el móvil, abre la app **Meta Horizon** y elige tu visor.
3. Entra en **Ajustes del visor > Modo desarrollador** y actívalo.
4. Reinicia el visor.

## Paso 3. Instalar la app en el Quest

**Si ya tienes la app oficial de ALVR en el visor, desinstálala antes.** Usan el mismo identificador y no pueden estar las dos.

1. Instala [SideQuest](https://sidequestvr.com/setup-howto) en el PC. Elige la versión **Advanced Installer**.
2. Conecta el Quest al PC por USB.
3. Ponte el visor y acepta **Permitir depuración USB**.
4. En SideQuest, comprueba que el punto de arriba a la izquierda está en verde.
5. Pulsa el icono **Install APK file from folder** y elige **Aikest-Quest.apk**.
6. Cuando termine, desconecta el cable.

Si prefieres la línea de comandos y ya tienes `adb`:

```powershell
adb install -r Aikest-Quest.apk
```

## Paso 4. Conectar por primera vez

1. En el PC, abre **Jugar.bat** y pulsa **Iniciar SteamVR**.
2. En el visor, abre **Biblioteca > Orígenes desconocidos > Aikest** y acepta los permisos.
3. En el PC, abre **Dispositivos**. Cuando aparezca tu visor, pulsa **Confiar**.
4. Verás la sala de SteamVR en el visor. SteamVR puede reiniciarse una vez la primera vez; espera a que vuelva.
5. Abre VRChat desde Steam.

## Para jugar otros días

1. Doble clic en **Jugar.bat** y pulsa **Iniciar SteamVR**.
2. Abre **Aikest** en el visor.
3. Abre VRChat.

Cierra antes Virtual Desktop Streamer, si lo usas. No cierres la ventana de Aikest mientras juegas.

---

## Perfiles

Están en **Ajustes > Rápidos**. Lo mejor es elegir el perfil **antes de conectar el visor**. Si lo cambias mientras juegas, se guarda, pero el visor sigue con los ajustes anteriores. Aikest te avisa y puedes pulsar **Reiniciar SteamVR y aplicar**; eso cierra la partida.

| Perfil | Cuándo |
|---|---|
| Salas llenas | Mucha gente: 72 Hz y menos resolución |
| Reescalado | La gráfica trabaja menos y el visor amplía la imagen |
| Equilibrado | Uso normal |
| Calidad | Salas tranquilas |

En salas llenas suele limitar el procesador. Ayuda más ocultar avatares en VRChat y bajar a **72 Hz** que bajar la resolución.

Si eliges una resolución a mano, el reescalado se apaga.

## Tu escritorio dentro de VR

Con SteamVR en marcha, abre su menú y pulsa el icono del diablito.

- Apunta con el láser y usa el gatillo como clic. El joystick mueve la página.
- **−** y **+** cambian el tamaño, y **Teclado** sirve para escribir en Windows.
- **Quitar panel FPS** y **Poner panel FPS** esconden o enseñan el panel de la muñeca.
- **Fijar en la sala** deja la pantalla delante de ti aunque cierres el menú.
- No se pueden pulsar los avisos de permisos de Windows ni los programas abiertos como administrador.

## Panel de rendimiento (opcional)

<img src="imagenes/panel.png" width="320" alt="Panel con FPS, latencia, uso y temperaturas">

Muestra en la muñeca izquierda los FPS, la latencia, el uso y las temperaturas.

La primera vez, **Jugar.bat** pregunta si lo quieres. Pulsa **S** y él se encarga: instala [uv](https://docs.astral.sh/uv/), un programa gratuito que necesita el panel, y lo abre. Si pulsas **N**, Aikest funciona igual y no vuelve a preguntar.

Mientras el panel se ve, guarda en tu PC un registro del rendimiento. Si lo quitas desde VR, deja de guardarlo.

Si cambias de idea, borra el archivo `telemetria\sin-panel` y abre **Jugar.bat** otra vez.

El uso, la memoria y las temperaturas de la gráfica solo salen en tarjetas **AMD**. Con NVIDIA, esos datos quedan vacíos.

---

## Ayudar a mejorar Aikest (opcional)

Aikest **no envía datos de uso por su cuenta**. Si quieres ayudar:

1. Juega con el panel de rendimiento abierto.
2. Abre **Crear informe.bat**. Te enseña todo lo que contiene el informe: modelo de PC y visor, ajustes y rendimiento.
3. Si estás de acuerdo, deja que abra la página de GitHub, pega el informe con **Ctrl+V** y envíalo.

El informe no lleva tu nombre ni tu IP, pero **la página es pública** y se ve junto a tu usuario de GitHub. Más información en [PRIVACIDAD.md](PRIVACIDAD.md).

## Si algo falla

| Problema | Qué hacer |
|---|---|
| El visor no aparece en Dispositivos | Comprueba que está en la misma red que el PC, sin red de invitados ni VPN. Repite las reglas de firewall en **Instalación**. |
| No se conecta tras actualizar | Descarga otra vez los dos archivos de esta página e instálalos. |
| No sale el panel de la muñeca | Abre **Jugar.bat** otra vez y pulsa **S**. Si ya no pregunta, borra `telemetria\sin-panel`. Si lo quitaste desde VR, pulsa **Poner panel FPS**. |
| No se puede borrar o reemplazar la carpeta | Cierra Aikest, SteamVR y las ventanas minimizadas **Escritorio Aikest** y **Telemetria Aikest**. |
| El APK no se instala | Desinstala antes la app oficial de ALVR del visor. |
| La imagen va a tirones | Usa el perfil **Salas llenas** o **Reescalado** y Wi-Fi de 5 o 6 GHz cerca del router. |
| El borde de abajo se ve borroso | En **Ajustes > Rápidos**, pon la reducción de detalle en los bordes en Media. Exige más al visor. |
| Los amigos no te oyen | El micrófono del visor necesita un cable de audio virtual. Lo explica el asistente. |
| Todo va raro tras tocar ajustes | **Instalación > Abrir el asistente > Restablecer ajustes**. |

Para informar de un fallo, abre un **Issue** e indica la versión de Aikest, tu tarjeta gráfica, tu visor y qué estabas haciendo.

## Actualizar

Tus ajustes y tus visores se conservan.

1. Cierra Aikest, SteamVR, la ventana de **Jugar.bat** y las ventanas minimizadas **Escritorio Aikest** y **Telemetria Aikest**.
2. Descarga el **Aikest-PC.zip** nuevo y extráelo en otra carpeta.
3. Copia todo lo que hay dentro de la carpeta nueva encima de la antigua y acepta reemplazar los archivos.
4. Abre **Jugar.bat**, entra en **Ajustes > Rápidos** y, en **Perfil para VRChat**, pulsa el perfil que quieras usar.

El paso 4 hace falta porque Aikest conserva tus ajustes antiguos, y los perfiles han mejorado en la 0.2. Al pulsar uno, se guardan sus valores nuevos. Si habías cambiado a mano la resolución, los hercios o los bordes, vuelve a ponerlos después. **Si es tu primera instalación, no tienes que hacerlo.**

La versión aparece en el título de la ventana de Aikest. Desde la 0.1 no hace falta reinstalar nada en el visor.

## Novedades

**0.2.2**

- El panel de la muñeca ya no parpadea.
- Los FPS del visor son exactos. Antes salían más bajos y el panel podía decir por error que el visor perdía imágenes.
- Los cambios de ajustes ya no se pierden si SteamVR está ocupado.
- Aviso y botón para aplicar los ajustes que necesitan reiniciar SteamVR.
- El panel y la ventana de Aikest gastan bastante menos procesador.
- **Jugar.bat** siempre pregunta antes de activar el panel, y al quitarlo se deja de guardar el registro.
- Informe voluntario para ayudar a mejorar Aikest.
- Si aún tienes instalado el monitor virtual de la 0.1, se enciende solo cuando no hay ningún monitor encendido. Esta parte no se ha probado con todos los monitores.

**0.2.1**

- **Jugar.bat** pregunta si quieres el panel de la muñeca y lo instala.

**0.2**

- El panel avisa cuando el visor pierde imágenes y dice si limita el procesador, la gráfica o el vídeo.
- Los perfiles dejan más margen a la gráfica para comprimir el vídeo.
- Los datos de vídeo bajan antes si el visor va lento, y vuelven a subir cuando se recupera.
- Se evita leer los ajustes mientras se guardan, y nunca se sustituyen si no se han podido leer.
- Botón para quitar y poner el panel de la muñeca.
- Restablecer el códec y los hercios vuelve a los valores correctos.
- Se retira el monitor virtual. Si lo instalaste con la 0.1, ejecuta **Quitar monitor virtual.bat** en tu carpeta antigua.

## Desinstalar

1. En Aikest, abre **Instalación** y pulsa **Quitar reglas de firewall**.
2. En la misma página, junto a la carpeta de Aikest en la lista de controladores registrados, pulsa **Quitar**.
3. Cierra Aikest, SteamVR y las ventanas minimizadas **Escritorio Aikest** y **Telemetria Aikest**.
4. Si instalaste el monitor virtual con la versión 0.1, ejecuta **Quitar monitor virtual.bat**.
5. Borra la carpeta.
6. En el visor, desinstala Aikest desde la biblioteca.

## Código y licencias

En `codigo/` están los cambios de Aikest:

- `mi-version.patch`: los cambios sobre ALVR, a partir de la etiqueta `v20.14.1`.
- `escritorio-vr/`: el escritorio en VR.
- `telemetria/`: el panel de rendimiento.

Para ver los cambios aplicados a ALVR, abre una terminal dentro de `codigo/`:

```powershell
git clone --branch v20.14.1 --recurse-submodules https://github.com/alvr-org/ALVR.git
git -C ALVR apply ../mi-version.patch
```

ALVR tiene [licencia MIT](LICENSE), de polygraphene y alvr-org. OpenVR es de Valve y tiene [licencia BSD](LICENSE-OpenVR). El resto de componentes está en [LICENCIAS-TERCEROS.txt](LICENCIAS-TERCEROS.txt).
