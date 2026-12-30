<p align="center"><img src="imagenes/aikest-icono.png" width="140" alt="Logotipo de Aikest"></p>

# Aikest

Juega a **VRChat y otros juegos de SteamVR** de tu PC en un visor **Meta Quest**, por Wi-Fi y sin cable.

Incluye tu escritorio dentro de VR, perfiles para VRChat y un panel de rendimiento.

**Versión 1.0.0.** [Qué cambia](#novedades) · [Cómo actualizar](#actualizar)

Es una versión modificada de [ALVR 20.14.1](https://github.com/alvr-org/ALVR). No tiene relación con los autores de ALVR, con Meta, con Valve ni con VRChat.

> **Probada en un solo equipo.** Solo se ha usado en un PC con Windows 11 y AMD RX 9070 XT, y en un Quest 3S. En otros equipos puede fallar.

| En el PC | En el visor |
|---|---|
| ![Aikest en el PC](imagenes/app-pc.png) | ![Pantalla de inicio en el visor](imagenes/sala-quest.png) |

## Descargas

| Para | Archivo |
|---|---|
| PC (Windows) | [Aikest-Instalador.exe](descargas/Aikest-Instalador.exe) |
| Visor (Quest) | [Aikest-Quest.apk](descargas/Aikest-Quest.apk) |

Abre cada enlace y pulsa el botón de descarga (**Download raw file**). Hacen falta **los dos**. Si prefieres no instalar nada en el PC, usa [Aikest-PC.zip](descargas/Aikest-PC.zip). Si vienes de una versión anterior, actualiza también la app del visor para ver la batería de los mandos.

## Qué necesitas

- Windows 10 u 11 de 64 bits y una tarjeta gráfica dedicada **AMD o NVIDIA**. Con gráficas **Intel** no funciona, porque falta su codificador de vídeo. NVIDIA todavía no se ha probado.
- [Steam](https://store.steampowered.com/about/) con [SteamVR](https://store.steampowered.com/app/250820/SteamVR/) instalado y abierto al menos una vez.
- Un Meta Quest. Debería servir desde el Quest 2, pero solo se ha probado el 3S.
- El PC conectado **por cable** al router y el visor en Wi-Fi de **5 o 6 GHz**, los dos en la misma red.
- Un cable USB, solo para instalar la app en el visor.
- Una cuenta de desarrollador de Meta, gratuita.

---

## Paso 1. Instalar en el PC

1. Descarga **Aikest-Instalador.exe** y ábrelo.
2. Si Windows avisa de que no reconoce la aplicación, es porque no lleva firma de pago. Si confías en este proyecto, pulsa **Más información > Ejecutar de todas formas**.
3. Marca **Panel de FPS en la muñeca** si lo quieres y pulsa **Instalar**.
4. Al terminar, deja marcado **Abrir Aikest**. Se abre el asistente. Pulsa **Siguiente** hasta la página **Firewall**. Allí, pulsa **Añadir reglas de firewall** y acepta el permiso.
5. Elige un perfil. Si no sabes cuál, **Equilibrado**.
6. Pulsa **Terminar**.

**Con el ZIP:** haz clic derecho sobre él, elige **Propiedades**, marca **Desbloquear** si aparece y acepta. Después extráelo en una carpeta fija, por ejemplo `C:\Aikest`, y abre **Jugar.bat**. No muevas la carpeta después. En esta guía, donde dice «abre Aikest», usa **Jugar.bat**.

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

1. En el PC, abre **Aikest** y pulsa **Iniciar SteamVR**.
2. En el visor, abre **Biblioteca > Orígenes desconocidos > Aikest** y acepta los permisos.
   - Para no buscarla cada vez, arrastra el icono de Aikest desde ahí hasta la barra inferior del visor. Si está llena, quita antes otra app. El visor aparta en **Orígenes desconocidos** todo lo que no viene de la tienda de Meta; Aikest no puede cambiarlo. En algunas versiones del visor la barra puede funcionar de otra forma.
3. En el PC, abre **Dispositivos**. Cuando aparezca tu visor, pulsa **Confiar**.
4. Verás la sala de SteamVR en el visor. SteamVR puede reiniciarse una vez la primera vez; espera a que vuelva.
5. **Prepara el micrófono antes de abrir VRChat.** Sin este paso, nadie te oirá:
   1. Instala un cable de audio virtual en el PC, por ejemplo [VB-CABLE](https://vb-audio.com/Cable/), y reinicia el PC.
   2. En Aikest, abre **Ajustes > Rápidos** y pon **Micrófono** en **Automático**.
   3. En VRChat, elige como micrófono **CABLE Output**.
6. Abre VRChat desde Steam.

## Para jugar otros días

1. En el PC, abre **Aikest** desde el escritorio o el menú Inicio.
2. Abre **Aikest** en el visor. SteamVR se abre solo en el PC.
3. Abre VRChat.

SteamVR solo se abre por su cuenta con visores en los que ya has pulsado **Confiar** y con la ventana de Aikest abierta; puede estar minimizada. **Úsalo solo en redes de confianza**: Aikest reconoce tu visor por su nombre, y otro equipo de la misma red podría copiarlo. Si cierras SteamVR tú, no vuelve a abrirse hasta que salgas de Aikest en el visor y entres otra vez. Se puede apagar en **Ajustes > Avanzado**, con **Abrir SteamVR cuando el visor busque el PC**.

Cierra antes Virtual Desktop Streamer, si lo usas. No cierres la ventana de Aikest mientras juegas: con ella se cierran también el escritorio en VR y el panel. Puedes minimizarla.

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

Solo salen los monitores conectados a la misma gráfica que usa SteamVR.

Con SteamVR en marcha, abre su menú y pulsa el icono del diablito.

- Apunta con el láser y usa el gatillo como clic. El joystick mueve la página.
- **−** y **+** cambian el tamaño, y **Teclado** sirve para escribir en Windows.
- **Quitar panel FPS** y **Poner panel FPS** esconden o enseñan el panel de la muñeca.
- **Fijar en la sala** deja la pantalla delante de ti aunque cierres el menú.
- No se pueden pulsar los avisos de permisos de Windows ni los programas abiertos como administrador.

## Panel de rendimiento (opcional)

<img src="imagenes/panel.png" width="320" alt="Panel con FPS, latencia, uso y temperaturas">

Muestra en la muñeca izquierda los FPS, la latencia, el uso, las temperaturas y las baterías.

Se elige al instalar, con la casilla **Panel de FPS en la muñeca**; con el ZIP, lo pregunta **Jugar.bat** la primera vez. Se descarga [uv](https://docs.astral.sh/uv/), un programa gratuito que necesita el panel. Sin él, Aikest funciona igual.

Mientras el panel se ve, guarda en tu PC un registro del rendimiento. Si lo quitas desde VR, deja de guardarlo.

Si cambias de idea, ejecuta otra vez el instalador y cambia la casilla. Con el ZIP, borra el archivo `telemetria\sin-panel` y abre **Jugar.bat**.

El uso, la memoria y las temperaturas de la gráfica solo salen en tarjetas **AMD**. Con NVIDIA, esos datos quedan vacíos.

### Batería de los mandos

Meta no deja que las apps la lean sin un permiso especial. Se da una sola vez, con el visor conectado por USB y [adb](https://developer.android.com/tools/releases/platform-tools):

```powershell
adb shell pm grant alvr.client.stable android.permission.DUMP
```

Después, cierra y abre Aikest en el visor. Ese permiso deja leer informes internos del visor; Aikest solo mira la batería de los mandos. Si no lo das, el panel enseña «–» y todo lo demás funciona. Si desinstalas la app, hay que repetirlo.

---

## Ayudar a mejorar Aikest (opcional)

Aikest **no envía datos de uso por su cuenta**. Si quieres ayudar:

1. Juega con el panel de rendimiento abierto.
2. Abre **Crear informe** desde el menú Inicio, o **Crear informe.bat** si usas el ZIP. Te enseña todo lo que contiene el informe: modelo de PC y visor, ajustes y rendimiento.
3. Si estás de acuerdo, deja que abra la página de GitHub, pega el informe con **Ctrl+V** y envíalo.

El informe no lleva tu nombre ni tu IP, pero **la página es pública** y se ve junto a tu usuario de GitHub. Más información en [PRIVACIDAD.md](PRIVACIDAD.md).

## Si algo falla

| Problema | Qué hacer |
|---|---|
| El visor no aparece en Dispositivos | Comprueba que está en la misma red que el PC, sin red de invitados ni VPN. Repite las reglas de firewall en **Instalación**. |
| SteamVR no se abre solo | En **Instalación**, pulsa otra vez **Añadir reglas de firewall**: desde la 1.0 las reglas son distintas. Comprueba que Aikest está abierto en el PC. |
| El visor está en otra subred o usas VPN | Las reglas de Aikest solo admiten tu red local. Crea en el Firewall de Windows una regla propia para `vrserver.exe`. |
| No se conecta tras actualizar | Descarga otra vez los dos archivos de esta página e instálalos. |
| No sale el panel de la muñeca | Ejecuta otra vez el instalador con la casilla del panel marcada. Si lo quitaste desde VR, pulsa **Poner panel FPS**. Si sigue sin salir, el motivo está en `telemetria\telemetria.log`, dentro de la carpeta de Aikest. |
| No sale el escritorio dentro de VR | Cierra Aikest y ábrelo otra vez. Si sigue igual, el motivo está en `escritorio-vr\escritorio.log`. |
| No se puede borrar o reemplazar la carpeta | Cierra Aikest y SteamVR y espera unos segundos. |
| El APK no se instala | Desinstala antes la app oficial de ALVR del visor. |
| La imagen va a tirones | Usa el perfil **Salas llenas** o **Reescalado** y Wi-Fi de 5 o 6 GHz cerca del router. |
| El borde de abajo se ve borroso | En **Ajustes > Rápidos**, pon la reducción de detalle en los bordes en Media. Exige más al visor. |
| Los amigos no te oyen | Falta el micrófono. Sigue el punto 5 del **Paso 4**. |
| Todo va raro tras tocar ajustes | **Instalación > Abrir el asistente > Restablecer ajustes**. |

Para informar de un fallo, abre un **Issue** e indica la versión de Aikest, tu tarjeta gráfica, tu visor y qué estabas haciendo.

## Actualizar

Tus ajustes y tus visores se conservan.

1. Cierra Aikest y SteamVR. Si vienes de la 0.3 o anterior, cierra también las ventanas minimizadas **Escritorio Aikest** y **Telemetria Aikest**.
2. Descarga el **Aikest-Instalador.exe** nuevo y ejecútalo encima.
3. **Si usabas el ZIP**, elige en el instalador la carpeta donde ya tenías Aikest: así conserva tus ajustes. También puedes seguir con el ZIP y copiar el contenido del nuevo encima del antiguo.
4. Instala el **Aikest-Quest.apk** nuevo en el visor, igual que la primera vez. No desinstales el anterior.
5. Abre **Aikest**. En **Instalación**, pulsa **Añadir reglas de firewall** y acepta el permiso.
6. Si vienes de la 0.1, entra en **Ajustes > Rápidos** y, en **Perfil para VRChat**, pulsa el perfil que quieras usar.

El paso 6 hace falta porque Aikest conserva tus ajustes antiguos, y los perfiles han mejorado en la 0.2. Al pulsar uno, se guardan sus valores nuevos. Si habías cambiado a mano la resolución, los hercios o los bordes, vuelve a ponerlos después. **Si es tu primera instalación, no tienes que hacerlo.**

La versión aparece en el título de la ventana de Aikest y en la pantalla de espera del visor. Deben coincidir.

**Para volver atrás**, la 0.2.2 sigue [en esta página](https://github.com/AikoKeiko1/Opsti-VR/tree/fec67e1/descargas). Instala sus dos archivos siguiendo los mismos pasos.

## Novedades

**1.0.0**

- **Instalador:** un solo archivo que instala, actualiza y desinstala Aikest.
- **Sin ventanas negras:** Aikest abre por sí mismo el escritorio en VR y el panel, y los cierra al salir.
- **Más seguro:** otros equipos de tu red ya no pueden controlar Aikest ni cerrar SteamVR. Las reglas del firewall solo admiten tu red local; pulsa otra vez **Añadir reglas de firewall** para usarlas.
- Si cierras SteamVR justo después de que se abra solo, ya no vuelve a abrirse.
- El firewall funciona aunque la carpeta de Aikest tenga tildes o eñes.
- El panel de la muñeca se redibuja una vez por segundo y gasta menos procesador.
- En PC con dos gráficas, el panel ya no enseña datos de la que no usa el juego.
- Corregido el arranque del codificador de vídeo de AMD, que mezclaba opciones de otro códec.
- El visor enseña la versión de Aikest.

La 1.0.0 incluye también lo de la 0.3.0, que no llegó a publicarse:

- SteamVR se abre solo cuando abres Aikest en el visor.
- Reiniciar SteamVR ya no da el aviso de que «ya se está ejecutando».
- Batería del visor y de los mandos en una fila propia del panel.
- **Restablecer ajustes** funciona también con SteamVR abierto, y lo último que cambias se guarda aunque cierres Aikest enseguida.
- El panel vuelve solo si recibe un dato raro y ya no se queda colgado al cerrar SteamVR.
- Las reglas del firewall ya no se acumulan y Aikest dice si se han podido cambiar.
- Aviso opcional de versiones nuevas de Aikest.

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

1. En el PC, abre **Configuración > Aplicaciones**, busca **Aikest** y pulsa **Desinstalar**. Acepta el permiso para quitar también las reglas del firewall. Al final pregunta si quieres borrar tus ajustes.
2. **Con el ZIP:** en Aikest, abre **Instalación** y pulsa **Quitar reglas de firewall**. En la misma página, pulsa **Quitar** junto a la carpeta de Aikest. Después cierra Aikest y SteamVR y borra la carpeta.
3. Si instalaste el monitor virtual con la versión 0.1, ejecuta **Quitar monitor virtual.bat** antes de borrar la carpeta.
4. Si instalaste **uv** solo para el panel, puedes quitarlo con `winget uninstall astral-sh.uv`.
5. En el visor, desinstala Aikest desde la biblioteca.

## Código y licencias

En `codigo/` están los cambios de Aikest:

- `mi-version.patch`: los cambios sobre ALVR, a partir de la etiqueta `v20.14.1`.
- `escritorio-vr/`: el escritorio en VR.
- `telemetria/`: el panel de rendimiento.
- `instalador/`: el instalador, hecho con [Inno Setup](https://jrsoftware.org/isinfo.php).

Para ver los cambios aplicados a ALVR, abre una terminal dentro de `codigo/`:

```powershell
git clone --branch v20.14.1 --recurse-submodules https://github.com/alvr-org/ALVR.git
git -C ALVR apply ../mi-version.patch
```

ALVR tiene [licencia MIT](LICENSE), de polygraphene y alvr-org. OpenVR es de Valve y tiene [licencia BSD](LICENSE-OpenVR). El resto de componentes está en [LICENCIAS-TERCEROS.txt](LICENCIAS-TERCEROS.txt).
