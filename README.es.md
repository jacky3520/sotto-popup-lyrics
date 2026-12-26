<div align="center">
  <img src="app_icon.png" width="84" height="84" alt="Sotto" />
  <h1>Sotto</h1>
  <p>Tu letra flotando suavemente sobre la pantalla.</p>
  <p><strong><a href="https://github.com/jacky3520/sotto-popup-lyrics/releases/latest/download/Sotto.exe">Descargar para Windows</a></strong></p>
  <p><sub>Windows 10 y 11 · Compatible con Spotify, Apple Music y TIDAL</sub></p>
  <p><a href="README.md">English</a> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.zh-CN.md">简体中文</a> · <strong>Español</strong> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a></p>
</div>

<br />

<p align="center">
  <img src="assets/desktop-transparency.png" alt="Sotto flotando suavemente sobre el escritorio de Windows" width="88%" />
</p>

<br />

## Tu música, siempre a la vista.

Sin iniciar sesión. Sin configuraciones complicadas. Sin procesos pesados en segundo plano.  
**Sotto** flota discretamente sobre tu escritorio y acompaña la canción que estás escuchando con un tono sutil inspirado en la portada del álbum.

- **Ligero y silencioso.** Funciona junto a tu trabajo, vídeos o juegos sin apenas consumir recursos.
- **Cristal redondeado y nítido.** Bordes suaves, sombra natural y opacidad ajustable en Windows 10 y 11.
- **Compatible con tus reproductores.** Detecta automáticamente **Spotify**, **Apple Music** y **TIDAL**.
- **Siempre sincronizado.** La letra avanza al ritmo de la música y se guarda localmente en tu equipo.
- **En tu idioma.** Interfaz integrada en **English**, **繁體中文**, **简体中文**, **Español**, **日本語** y **한국어**.

---

## Dos modos de vista.

### Vista expandida
Muestra las líneas anteriores, la actual y las siguientes mientras suena la canción. Desplázate con la rueda del ratón o haz clic en cualquier línea para saltar a ese momento. Al pasar el cursor aparecen los controles de reproducción, sincronización, opacidad, fijación y ajustes.

<p align="center">
  <img src="assets/expanded-demo.gif" alt="Letra desplazándose suavemente en vista expandida" width="76%" />
</p>

### Barra compacta
Haz doble clic en cualquier parte de la ventana para plegarla en una barra flotante minimalista con el título, el artista, la línea actual, la siguiente y los controles de reproducción.

<p align="center">
  <img src="assets/compact-demo.gif" alt="Transición suave de líneas en barra compacta" width="84%" />
</p>

---

## Cómo instalarlo.

> **Windows 10 y 11** *(versión estable)* · **macOS y Linux** *([beta disponible en Releases](https://github.com/jacky3520/sotto-popup-lyrics/releases) — en pruebas; Linux requiere `playerctl`)*

1. Haz clic en [**Descargar para Windows**](https://github.com/jacky3520/sotto-popup-lyrics/releases/latest/download/Sotto.exe) para guardar **`Sotto.exe`**.
2. Muévelo donde prefieras, por ejemplo al **Escritorio** o a **Documentos**.
3. **Haz doble clic en `Sotto.exe`** para abrirlo.
   - *Solo la primera vez:* Windows puede mostrar el aviso azul *«Windows protegió su PC»* porque Sotto es una aplicación independiente nueva. Haz clic en **Más información** y luego en **Ejecutar de todas formas**.
4. Reproduce una canción en **Spotify**, **Apple Music** o **TIDAL**: la letra aparecerá automáticamente.

No requiere instalador ni descargas adicionales. Si algún día quieres desinstalarlo, solo elimina `Sotto.exe`.

---

## Cómo usarlo.

| Acción | Cómo hacerlo |
| :--- | :--- |
| **Mover la ventana** | Arrastra desde cualquier zona libre de la ventana |
| **Cambiar el tamaño** | Arrastra cualquier borde o esquina *(bordes laterales en barra compacta)* |
| **Expandir / compactar** | Haz doble clic en cualquier parte de la ventana |
| **Saltar a un momento** | Haz clic o arrastra la barra de progreso inferior, o pulsa una línea en vista expandida |
| **Explorar la letra** | Usa la rueda del ratón en vista expandida |
| **Pausar o cambiar de canción** | Pasa el cursor por encima *(siempre visible en barra compacta)* |
| **Ajustar sincronización** | En vista expandida, pulsa `-0.5` o `+0.5` *(pulsa el valor central para restablecer)* |
| **Ajustes, idioma y Acerca de** | Pulsa el icono de engranaje o abre el menú desde la barra de tareas |
| **Ajustar la opacidad** | Usa el control deslizante en **Ajustes**, pulsa el icono de semicírculo o presiona `O` |
| **Mantener siempre visible** | Pulsa el icono de chincheta |
| **Ocultar o salir** | Haz clic en el icono de Sotto en la esquina inferior derecha de la barra de tareas *(junto al reloj)* |

### Modo de clic transparente
¿Ves una película o estás jugando? Haz clic derecho en el **icono de Sotto junto al reloj** y activa **Modo de clic transparente**. Los clics atravesarán la letra sin interrumpirte; desactívalo del mismo modo cuando quieras volver a mover la ventana.

### Abrir automáticamente con tu música
Sotto permanece en silencio junto al reloj y aparece al abrir Spotify, Apple Music o TIDAL, volviendo a ocultarse al cerrarlos.

Para que se inicie con el equipo, haz clic derecho en el **icono de Sotto junto al reloj** y marca **Abrir al iniciar Windows**.

### Atajos de teclado *(tras hacer clic en la ventana)*

| Tecla | Acción |
| :--- | :--- |
| `Space` | Reproducir o pausar |
| `←` / `→` | Adelantar o retrasar la letra `0,5 s` |
| `R` | Restablecer sincronización |
| `M` | Alternar entre vista expandida y compacta |
| `O` | Cambiar opacidad |

---

## Privacidad y licencia

Todo ocurre en tu equipo. Sotto no requiere cuenta, no incluye rastreadores ni almacena una biblioteca de letras integrada. Las letras se obtienen al reproducir desde [LRCLIB](https://lrclib.net/) y solo se guardan en la caché local de tu ordenador.

Distribuido bajo licencia [GNU GPL v3](LICENSE).

<details>
<summary><strong>Información para desarrolladores y código fuente</strong></summary>

<br />

- Clona o descarga el ZIP y haz doble clic en **`setup.bat`** (crea `.venv`, instala dependencias y abre Sotto). Después basta con usar **`run.bat`**.
- Desarrollado con **PyQt6** (`WA_TranslucentBackground`), Windows SMTC (`winsdk`) y [LRCLIB](https://lrclib.net/).
- Temporizadores adaptativos: se detienen por completo en reposo o pausa y animan a 60 fps solo durante las transiciones.
- En la compilación con PyInstaller (`.github/workflows/build-windows.yml`), `settings.json` y `cache/` se guardan junto a `Sotto.exe`.
- Archivos principales: `main.py`, `settings_dialog.py`, `i18n.py`, `spotify_smtc.py`, `player_macos.py`, `player_linux.py`, `lyrics_client.py`, `settings_store.py`.
- Los adaptadores de macOS (`osascript`) y Linux (`playerctl` / MPRIS) están en fase beta.

</details>

<sub>Sotto es un proyecto independiente y no está afiliado, respaldado ni patrocinado por Spotify AB, Apple Inc. ni TIDAL Music AS. Todas las marcas comerciales pertenecen a sus respectivos propietarios.</sub>
