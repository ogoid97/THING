# THING • Material Studio

(im still craking and unpacking)

i have made a import from the first generation, now it actually responds to sound

some textures are online google search models...

## Run from the desktop

Extract the entire archive into a permanent writable folder. Use Python 3.12 or 3.13 with pip and venv. First run installs PyQt5, Pillow, NumPy, SoundFile, SoundCard, pygame-ce, pyserial and esptool in the local .venv. Internet is required for dependency installation.

* Windows 11 — double-click THING.cmd. It creates a THING Studio desktop shortcut via PowerShell.
* Linux — open a terminal in the folder and run `bash THING.sh`. This creates a desktop shortcut and an Applications menu entry. Some file managers ask you to allow launching the shortcut. Use a graphical session with X11 and compositing or with XWayland and DISPLAY available. Native Wayland without XWayland cannot provide the requested positioning reliably. Linux needs the Qt xcb runtime libraries and Python venv.
* For a direct start without shortcut creation run `python setup_thing.py --studio` (use python3 on Linux). Use `--diagnose` for the offscreen tests on a fresh extraction. Look in error.log for Python failures. After installation, run .venv/bin/python desktop.py or .venv\Scripts\python.exe desktop.py to see console output.

The desktop object uses transparent frameless Qt windows. The system wallpaper stays untouched. Open Studio from the screen, or right-click a visible piece. Close Studio to resume cursor following. Right-click → Exit to quit. Drag the body to stop following. To disable dragging alone, open Form and uncheck Allow grabbing the whole THING. Each object also has a drag checkbox under Parts. It applies when Click is none. Follow mode is a separate control.

## The new devices

* Impasto starts first. Its animated marbled paint surrounds an LCD and a radial meter. The top of the LCD changes pages. Use Show / hide display in the context menu. The ring is pre-rendered with a shaded height field. Runtime depth comes from layering, perspective and contour extrusion.
* Gelato separates the cherry, both flavours and cone. Click the cherry for its sprinkle splash.
* Honeycomb has moving honey and an independent bee. Click the bee to edit or the honey to splash.
* Phase 01 is an original XP-era media-player design. Its five physical buttons play/pause, stop, show the LCD, open Studio and splash. Each cone uses the bass envelope. The waveform, spectrum and three-band meters are independent components. The LCD starts hidden so you can see them.

## Make your own THING

1. Select the device above the left preview. Use Skin → Duplicate before experimenting. Or choose Form → New device from GIF or PNG. Save changes by editing. There is no undo stack.
2. Click the visible part in the preview. Transparent pixels fall through to the next visible component. Use the list below the preview for a hidden or completely covered piece. The preview is front-facing for easy selection. Desktop perspective is independent.
3. Choose the component type at bottom left and click Add. There is a single LCD per skin. Speakers, visualizers and LCDs have defaults. Choose your own GIF or PNG for the other types. Remove affects only the selected object. At least one part must remain.
4. Scroll the right inspector for click actions, XYZ, size, scale, rounded edges and extrusion. Higher Z draws nearer. Choose material maps a texture inside the existing alpha mask. Texture % blends it with the original. For a different silhouette use Replace on the idle frame. Use a state such as busy, locked or paused for alternate animations. Large sources get resized to design dimensions when loaded. Change Width or Height and reselect the skin to decode again at that size.
5. Under Outline points start with a rectangle, octagon or 16-point shape. Drag a handle on the preview to reshape the clipping polygon. The selected point turns gold. Set its gain at the bottom of the outline section. The image is clipped by the polygon, not stretched into a free-form 3D mesh. Clear outline restores the original silhouette.
6. In Key, sample a pixel or pick a colour. Threshold removes pixels within that maximum per-channel RGB distance. When a part has a material, the Keying button switches between the artwork and the texture, each with its own colour and threshold. Keyed-out texture pixels show the original artwork, or the bar colour on a visualizer. Skin accent, part tint and key all use the custom colour picker. Use Menu to adjust rows and the order and visibility of entries.
7. In Skin, use the GIF / crack / PCB selector, import your own impact, locked and lift effects or reset individual assignments. Effects display on a 940 × 700 surface. Keep full-size clips under 31 frames. Very large animated textures increase memory use. Each clip allows up to 300 frames, eight million source pixels per frame and twenty million decoded output pixels.
8. To preserve the older controls, the 10 previous designs are still in the device selector. To import artwork from one of them, select a GIF from its assets/skins subfolder.

## React to music

Open Audio → Load MP3 or WAV. The player analyses this local file at the playback position. While your speakers are playing, the parts also follow the system output through SoundCard loopback (PulseAudio or PipeWire on Linux). That loopback takes priority when it is available. No microphone is used and no audio is recorded or stored. No music is included. Volume applies to the track and event sounds. Pause and Stop clear the meters. The loaded song is session-only. The short event sounds remain separate.

In Parts enable Respond to local playback. Start with Bass, threshold 10%, scale gain 15%, Z travel 15. Set X and Y travel to zero first. Drive is zero below threshold and rises linearly above it. For a pumping vertex, try an octagon and set a single point to +25%. Negative point gains move inward. The object stays inside its allocated rectangle. Z changes layer order and affects parallax as the pointer moves. Spectrum and scope components draw the analysed signal even when the optional motion checkbox is off.

For slower computers, choose Skin → Frame cap and start at 20. Use smaller components and shorter GIFs. The inspector refreshes at about 12 fps independently. The renderer uses shared decoded clips, NumPy frequency analysis and Pillow compositing. A frame cap is an upper limit, not a performance guarantee.

## Apps and real boards

Apps stores local .bin files in Apps/. They are ESP firmware images, never executed by the PC. Import does not write a device. No firmware is bundled. Serial enumeration only indicates port presence. Windows may reuse port numbers. Check the physical board and close serial monitors.

1. Back up the board. Select a trusted binary and verify its publisher, board model and partition layout. Pick the exact chip and detected serial port (COM on Windows, ttyUSB or ttyACM on Linux). Supported header targets are ESP32, S3, C3 and C5.
2. Enter the hexadecimal offset from that build's flash arguments or manifest. There is no universal safe offset. This tool handles one headered ESP image at a time. Padded bundles, partition data and multi-file installations are outside its scope. It cannot verify partition boundaries, board wiring or available capacity.
3. Review and flash shows the port, target, binary size, SHA-256 and offset. Compare them with your build before confirming. Writing erases affected sectors, can remove data and may leave the device unbootable. Cancel if uncertain. No force flag or full erase is requested.
4. Keep USB connected until esptool exits. See flash.log for output. A successful tool exit does not prove that the firmware booted. See https://docs.espressif.com/projects/esptool/en/latest/esp32/esptool/basic-commands.html

To preview the USB animation without flashing, select a detected port in Apps, then from the extracted folder run .venv\Scripts\python.exe hardware.py COM7 busy using your chosen port. On Linux the equivalent is .venv/bin/python hardware.py /dev/ttyUSB0 busy. Linux needs serial-device permissions. Use the normal user session, not a root desktop. This writes only a local six-second status signal. An existing Python flasher can call hardware.report(port, state) with busy, ok or error. Do not run two flashers at once.



## Verification and files

The Windows simulation GIF uses synthetic meter levels to illustrate motion without sound. Automated checks run with an offscreen Qt platform and simulated device calls. Test native desktop placement, click-through and audio on your installation. No board has been written here.

See assets/library/CATALOG.md for GIF dimensions, frame counts and loop lengths. See DEVELOPING.md for the code tour. To uninstall, save your custom skins and binaries first, then remove the extracted directory and desktop/menu shortcuts.
