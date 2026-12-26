<p align="center"><img src="imagenes/aikest-icono.png" width="140" alt="Logotipo de Aikest"></p>

# Aikest

Juega a **VRChat y otros juegos de SteamVR** de tu PC en un visor **Meta Quest**, por Wi-Fi y sin cable.

Incluye tu escritorio dentro de VR, un monitor virtual opcional, perfiles para VRChat y un panel de rendimiento.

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

Abre cada enlace y pulsa el botón de descarga (**Download raw file**). Hacen falta **los dos**, y de la misma versión.

## Qué necesitas

- Windows 10 u 11 de 64 bits y una tarjeta gráfica dedicada.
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
6. Se abre el asistente. Pulsa **Siguiente** y, en la página **Firewall**, pulsa **Añadir reglas de firewall** y acepta el permiso.
7. Elige un perfil. Si no sabes cuál, **Reescalado**.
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

Están en **Ajustes > Rápidos**. Cambiarlos reinicia SteamVR.

| Perfil | Cuándo |
|---|---|
| Salas llenas | Mucha gente: 72 Hz y menos resolución |
| Reescalado | La gráfica trabaja menos y el visor amplía la imagen |
| Equilibrado | Uso normal |
| Calidad | Salas tranquilas |

En salas llenas ayuda más ocultar avatares en VRChat que bajar la resolución.

## Tu escritorio dentro de VR

Con SteamVR en marcha, abre su menú y pulsa el icono del diablito.

- Apunta con el láser y usa el gatillo como clic. El joystick mueve la página.
- **−** y **+** cambian el tamaño, y **Teclado** sirve para escribir en Windows.
- **Fijar en la sala** deja la pantalla delante de ti aunque cierres el menú.
- No se pueden pulsar los avisos de permisos de Windows ni los programas abiertos como administrador.

### Monitor virtual (opcional)

Añade una pantalla que solo existe en VR, para poder apagar los monitores de la mesa.

1. Cierra SteamVR.
2. Haz doble clic en **Instalar monitor virtual.bat**.
3. Descarga [Virtual Display Driver](https://github.com/VirtualDrivers/Virtual-Display-Driver), comprueba que es auténtico y pide permiso de administrador. Las pantallas pueden parpadear.
4. En la barra del escritorio en VR aparecen **Monitor extra** y **Solo en VR**.

> **Para recuperar tus monitores:** pulsa **Ctrl+Alt+Inicio** en el teclado, o cierra SteamVR. Hazlo **antes** de volver a encenderlos. Como último recurso, `Win+P` cambia las pantallas desde Windows.

Apagar los monitores con su botón y los equipos con varios monitores todavía no se han probado a fondo. Prueba primero **Monitor extra**.

Para quitarlo: **Quitar monitor virtual.bat**.

## Panel de rendimiento (opcional)

<img src="imagenes/panel.png" width="320" alt="Panel con FPS, latencia, uso y temperaturas">

Muestra en la muñeca izquierda los FPS, la latencia, el uso y las temperaturas. Necesita [uv](https://docs.astral.sh/uv/):

```powershell
winget install --id astral-sh.uv -e
```

Después, cierra y vuelve a abrir **Jugar.bat**. Las temperaturas de la gráfica pueden no salir en todas las marcas.

---

## Si algo falla

| Problema | Qué hacer |
|---|---|
| El visor no aparece en Dispositivos | Comprueba que está en la misma red que el PC, sin red de invitados ni VPN. Repite las reglas de firewall en **Instalación**. |
| No se conecta tras actualizar | Instala el PC y el APK de la misma descarga. |
| El APK no se instala | Desinstala antes la app oficial de ALVR del visor. |
| La imagen va a tirones | Usa el perfil **Salas llenas** o **Reescalado** y Wi-Fi de 5 o 6 GHz cerca del router. |
| El borde de abajo se ve borroso | En **Ajustes > Rápidos**, pon la reducción de detalle en los bordes en Media. Exige más al visor. |
| Los amigos no te oyen | El micrófono del visor necesita un cable de audio virtual. Lo explica el asistente. |
| Todo va raro tras tocar ajustes | **Instalación > Abrir el asistente > Restablecer ajustes**. |

Para informar de un fallo, abre un **Issue** e indica tu tarjeta gráfica, tu visor y qué estabas haciendo.

## Desinstalar

1. Si instalaste el monitor virtual, ejecuta **Quitar monitor virtual.bat**.
2. En Aikest, abre **Instalación** y pulsa **Quitar reglas de firewall**.
3. En la misma página, junto a la carpeta de Aikest en la lista de controladores registrados, pulsa **Quitar**.
4. Cierra Aikest y SteamVR y borra la carpeta.
5. En el visor, desinstala Aikest desde la biblioteca.

## Código y licencias

En `codigo/` están los cambios de Aikest:

- `mi-version.patch`: los cambios sobre ALVR, a partir de la etiqueta `v20.14.1`.
- `escritorio-vr/`: el escritorio en VR y el monitor virtual.
- `telemetria/`: el panel de rendimiento.

Para ver los cambios aplicados a ALVR:

```powershell
git clone --branch v20.14.1 --recurse-submodules https://github.com/alvr-org/ALVR.git
git -C ALVR apply ../mi-version.patch
```

ALVR tiene [licencia MIT](LICENSE), de polygraphene y alvr-org. OpenVR es de Valve y tiene [licencia BSD](LICENSE-OpenVR). El monitor virtual es un proyecto aparte y se descarga de su página oficial.
