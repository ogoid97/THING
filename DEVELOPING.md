# A first change in Python

Start with components/base.py. A skin is a JSON list of parts. Each record describes one editable object with a box, depth, action, artwork and optional music settings. Paths beginning with library/ resolve against assets/. Other artwork paths resolve inside the skin folder.

## Follow one frame

1. Desktop.tick in desktop.py reads cursor, music and USB state.
2. Player.tick in music.py reads 2,048 samples at the current file playback position. Spectrum.update runs one vectorised FFT for all components. Ordinary 16-bit WAV uses Python's wave reader. SoundFile handles MP3 and other WAV encodings.
3. Master.render in engine.py advances docking state. Parts.draw uses the class registry in components/__init__.py. Component.box applies scale, orbit and music travel. Component.surface maps a texture and clips it to outline points. Each resulting alpha mask is also the hit area.
4. Preview in inspector.py draws a separate front-facing view with its own selection map. StudioWindow builds the scrollable inspector. Studio in studio.py handles changes and saves the skin. Each component folder owns a Python class and screen.py for its specialised controls.
5. hardware.py detects ports. firmware.py builds the reviewed esptool call and runs it separately from the UI.

## Try changing a woofer

Open components/speaker/screen.py. Add this inside build after the existing controls.

```python
ui.slider('Extra lift', 'lift_pixels', 0, 60, 0)
```

Open components/speaker/__init__.py. Inside the Speaker class add this method, keeping the existing screen attribute.

```python
    def box(self):
        x, y, width, height = super().box()
        extra = self.data.get('lift_pixels', 0)
        return x, y - round(self.drive * extra), width, height
```

Restart and select a Phase 01 woofer. Enable music response. Move Extra lift while playing a local track. For large changes expand the padding in Parts.bounds so movement is not cropped.

## Where to add things

* components/body, button, decoration, display, speaker, usb and visualizer are independent packages. Each screen inherits Panel. To add a kind, copy a folder and register its class in TYPES.
* assets/library contains the shared GIF collection. assets/skins contains device-specific JSON and local artwork. Duplicating a device copies local files and keeps references to shared library art.
* The four numbers in box are left, top, width and height in design pixels. Points contain normalised X, Y and pulse percent. A point like [0.25, 0.6, 15] starts a quarter of the way across and 60% down. Its distance from the centre grows by up to 15%.
* Keep changes small and run the tests on an unmodified extraction. Several regression tests assume the original example skins. Changes to a user's installed skins are independent of the test fixtures in a fresh copy.
