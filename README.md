# FreeCAD-Fusion-Addons

Four small add-ons that make FreeCAD look and work more like Fusion. Written for FreeCAD 1.1 and so far only run on macOS.

| Add-on | What it adds |
|---|---|
| **ModelBrowser** | A "Models" panel listing the FreeCAD files in one folder with preview pictures. Double-click opens. Search, refresh, choose folder, import STEP files, rebuild previews, move to Trash (right-click or Delete). |
| **FusionLook** | A Fusion-style **home view**: a house button by the navigation cube goes to the document's home view; right-click it (or use the View menu or the 3D view's right-click menu) for **Set Current View as Home** and **Reset Home**. The Home key goes home too. The home view is saved inside the .FCStd file; without one, Home works as FreeCAD's own. Also a ground grid in every 3D view, optional text under toolbar icons, dark-steel styling for plain grey parts, a **Panels** menu in the menu bar to show or hide everything here (plus Reset Panel Layout), and an **Appearance** menu: one-click glass (green E30 tint, clear, dark), rubber, plastics, metals (steel, aluminium, chrome, zinc, black oxide, brass, copper) and paints (approximate BMW Alpine White, Brilliant Red, Diamond Black), a custom paint colour, and copy / paste look. Select parts first; a selected container colours everything in it. The presets are also written to FreeCAD's user material library (folder "Appearance - Fusion Look"). |
| **JointSlider** | A "Joint Slider" panel: pick a joint in an assembly and move it with a slider, a typed value, Min / Max or Play. Every step is checked so fixed parts never move and limits are respected. **Record** saves a video of the joint moving (Min → Max → Min, or one way) exactly as the 3D view shows it, as an MP4 in `~/FreeCAD Models/Recordings` (ffmpeg from the system, or a one-time download of `imageio-ffmpeg` with your OK; an animated GIF if you decline). |
| **ClaudeBridge** | Lets Claude run scripts inside FreeCAD and get results and pictures back through a folder (`~/FreeCAD Models/_bridge`). **Off every time FreeCAD starts**; switch it on from the Panels menu. |

## Set up a new computer in one step

Install FreeCAD 1.1, open it, show the Python console (View > Panels > Python Console), paste this line, press Enter, wait for "Setup finished", then restart FreeCAD:

```python
import urllib.request as u; exec(u.urlopen('https://raw.githubusercontent.com/DuckieOnQuacks/FreeCAD-Fusion-Addons/main/setup_everything.py').read().decode())
```

`setup_everything.py` installs the four add-ons in this repo, installs FreeCAD Ribbon, Detessellate, SearchBar, SaveAndRestore and Render (photo-realistic rendering; on Windows it also downloads LuxCoreRender 2.6, about 142 MB, into `%LOCALAPPDATA%\Programs\LuxCoreRender` and connects it), applies the Fusion-like view settings (the old values are saved to `~/FreeCAD Models/_settings_backup.json`) and creates `~/FreeCAD Models`. It is safe to run again. Models are not part of this repo; copy your `FreeCAD Models` folder across separately.

## Install

1. Download or clone this repository.
2. In FreeCAD open **View > Panels > Python Console** and run, with your own path:

   ```python
   import runpy; runpy.run_path('/path/to/FreeCAD-Fusion-Addons/install.py')
   ```

3. Restart FreeCAD.

To update, pull the latest version and run `install.py` again. To remove an add-on, delete its folder from FreeCAD's user `Mod` folder (the installer prints where that is).

## Notes

- The Models panel starts on `~/FreeCAD Models`; use **More > Choose folder** to point it elsewhere.
- The view settings that go with the look (background colours, anti-aliasing, lighting, mouse navigation style) are FreeCAD preferences, not part of these add-ons.
- **ClaudeBridge runs any Python file placed in its inbox folder while it is switched on.** Leave it off unless you are using it. Every job is copied to `_bridge/done` and listed in `_bridge/log.txt`.
- The joint slider only lists joints it can really move, and measures how far each one travels when an assembly is first opened.
