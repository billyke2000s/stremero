# Stremero: StreamElements overlays

The website is everything inside `site/`. Viewers pick an overlay, customise it, and copy it into StreamElements.

## Folders = categories

```
site/
  index.html, editor.html, app.js …   the website itself (files only, no folders)
  Originals/                          every folder here is a CATEGORY
    Bodycam/                          every folder inside a category is ONE OVERLAY
  Basic/
  Fancy/
  Ornate/
```

- **New category:** make a new folder inside `site/`.
- **New overlay:** make a folder inside a category with at least one `.html`, one `.css` and one `.js` file.
  - Optional files: `fields.json` (StreamElements Fields), `START-HERE.txt` (setup help) and `overlay.json` (webcam and game window positions and search tags). Run the thumbnail builder to generate the transparent gallery pictures.
- **Move or rename:** move or rename the folders. The folder name is what the site shows.
- **Hide something without deleting it:** start its folder name with `_` (for example `_drafts`).

`site/catalog.js` is the list the website reads. **Don't edit it by hand.** Cloudflare remakes it from the folders every time you push. To remake it yourself, run `node scripts/build-catalog.mjs`.

## Cloudflare Pages settings (Git integration)

| Setting | Value |
| --- | --- |
| Framework preset | None |
| Build command | `node scripts/build-catalog.mjs` |
| Build output directory | `site` |

## Top menu and page look

`site/shell.css` holds what every tab shares: the top menu, page margins, page headings and filter pills. Load it last on each page, and change those things there rather than in a page's own stylesheet. The menu links are written in each page, so if you add or rename a tab, change it in every page and run `python3 scripts/check-menu.py`.

## The editor

`site/editor.html` can mix parts from the overlays made by the overlay generator. Those overlays have `"editor": true` in their `overlay.json`. Overlays you add by hand still appear in the gallery, but not in the editor's parts list.

Use **Save project** and **Open project** in the editor to back up all scenes, settings and uploaded images. The quick overlay customiser also saves its settings and background as its own project file.

## Scenes (Starting soon, Be right back, Ending, Just Chatting)

Every overlay has extra scenes in `<overlay>/scenes/<scene>/`. The site shows them as tabs above the preview.

- Overlays the editor knows: run `python3 scripts/build-scenes.py` (needs Python Playwright + Chromium). It uses the editor's own engine, so the site and the editor always match. Run it after changing an overlay or the editor's scene templates.
- The two Originals (hand-made): `python3 scripts/build-original-scenes.py`.
- Then run `node scripts/build-catalog.mjs` (Cloudflare also runs this on every push).

## Game-style overlays

The `Games` category is built from `scripts/game_themes.py` by `python3 scripts/build-game-overlays.py`. They are unofficial and style-only: no logos, characters or game art.

## Christmas collection

The Christmas link beside Browse opens `index.html?collection=christmas`, a seasonal page showing only the `Christmas` category. Its three original themes (Fireside Cabin, Silent Snow, Candy Cane Lane) are defined in `scripts/christmas_themes.py` and built into `site/Christmas/`. They also appear in the normal gallery like any other category. Their corner decoration is left out of the Just Chatting scene (`hideScreenIn` in the theme), because it would sit inside the big webcam there.

Build them with `python3 scripts/build-game-overlays.py "Fireside Cabin" "Silent Snow" "Candy Cane Lane"`, then run `python3 scripts/add-transitions.py`, `node scripts/build-scenes-headless.mjs "Fireside Cabin" "Silent Snow" "Candy Cane Lane"`, `python3 scripts/build-scene-thumbs.py "Fireside Cabin" "Silent Snow" "Candy Cane Lane"` and `node scripts/build-catalog.mjs`.

## Halloween overlays

The Halloween themes are a normal category in Browse. Old `?collection=halloween` links open the gallery with the Halloween category picked. Their themes are defined in `scripts/seasonal_themes.py` and built into `site/Halloween/`. Build individual themes with `python3 scripts/build-game-overlays.py "Pumpkin Hour" "Midnight Coven" "Widow Silk"`, then run `python3 scripts/add-transitions.py`, `node scripts/build-scenes-headless.mjs "Pumpkin Hour" "Midnight Coven" "Widow Silk"` and `node scripts/build-catalog.mjs`. The headless scene builder runs the editor’s same pure export engine in Node, so it needs no browser installation.

## Build a stream pack

**Build a pack** starts with Starship HUD, all five scenes, Orbital Boot and Galaxy Wipe. Choose your base and scenes, swap the intro or stinger, then enter a channel name and accent for the scenes and intro. The artwork of each stinger stays as designed. Everything runs locally in the browser.

**Save project** keeps the pack selections and uploads in a single JSON file. The builder can also open older overlay, intro and transition projects. Advanced Editor projects can be attached to the pack and reopened in the Editor to work on their layers.

**Download pack** creates a ZIP with a setup checklist, browser-source HTML for the selected OBS scenes, StreamElements widget files, the standalone intro, and an editable stinger. On browsers that support VP9 encoding, the ZIP also includes the transparent stinger WebM with the cut time in the checklist. The existing intro and transition editors remain available for fine controls.

Run `python3 scripts/check-packs.py` to check the builder, legacy imports, save/open, mobile layout and ZIP contents.

## Intro maker

The **Intros** top-menu tab opens `site/intros.html`. **Pick a style** shows every intro as a card (hover to preview, filter by Movie / Cool / Classic):

| Group | Styles |
| --- | --- |
| Movie | Film Leader (3-2-1 countdown), Epic Trailer (lens flares and braams), Orbital Boot (gaming opener with a gameplay cue), Grand Curtain (theatre curtains and fanfare), Stage Lights (spotlight reveal), Hyperspace (warp jump), Noir Mystery (rain and typewriter) |
| Cool | Neon Sign (flickering tubes), Glitch Signal (RGB split and corruption), Retro Drive (synthwave sun and grid), Pixel Start (8-bit blocks), Cabinet Power-On (CRT boot and electrical sound design), Power Surge (energy charge and shockwave) |
| Classic | The Classic community template |

Picking a style keeps the channel name (and the subtitle, if you changed it) and loads that style's colours, font, timing and sound. **Reset style** restores the current style completely. The Classic template starts with Obskyra / hub / community, the original Liberation Sans Bold font, black / white / orange colours, a 2.96-second timeline and the drum sting; its box, REC and icon controls are only shown for Classic.

**Orbital Boot** gives you a three-second countdown and a cut cue. The default 15-second version displays **PRESS START** at 13.2 seconds. Edit **End cue** to change that text. Use the editor’s **Gameplay cut** marker to find the handoff after changing the timing.

Every style is drawn in code in `site/intro-renderer.js` (`TEMPLATES`), so it costs nothing to host and works in the offline HTML download. Their sounds are original, synthesised by `python3 scripts/build-intro-sounds.py` (numpy, scipy and ffmpeg) into `site/_intros/sounds/`. The sound timings match each style's default timing, so if you change a style's timing, change both.

Change the channel name, box lettering, subtitle and recording label; choose a font or upload one; edit every colour, sizes, spacing, positions, box corners, icon stages, timing, rotation and sound. Background images, transparent HTML/PNG, sound volume and custom audio are supported. Files are processed locally. Settings save in browser storage; **Save project** also keeps uploaded fonts, images and audio in a JSON file for **Open project**.

- **Download HTML:** one offline file with the renderer, settings, fonts, font license, audio and any background image embedded. It autoplays on opening. Browsers that block audible autoplay show **Play with sound**; space restarts playback. For OBS, add the downloaded file as a local Browser Source at 1920 × 1080, enable **Refresh browser when scene becomes active** and **Control audio via OBS**.
- **Export video:** real-time capture with audio at 1080p / 720p and 50 / 30 fps. The browser chooses MP4 when supported, otherwise WebM. Keep the tab visible while recording. Transparent video is flattened onto the selected background colour; HTML and PNG retain transparency.
- **Save frame:** the currently displayed frame as PNG, including timeline scrubbing.

`intro-renderer.js` owns the deterministic canvas timeline and validated defaults; `intro-export.js` handles assets, audio and exports; `intros.js` connects the editor controls. Assets in `site/_intros/` are excluded from the overlay catalog. No server, dependency install or external font service is needed. Run `python3 scripts/check-intros.py` for browser checks; GitHub runs these in a separate job alongside the existing overlay checks.

## Scene transitions

The **Transitions** workspace is at `site/transitions.html`. Pick a style and use **Download WebM** to encode a transparent stinger with sound in the current browser. Keep the tab visible during export. In OBS, add the WebM under **Scene Transitions → + → Stinger** and use the cut point shown on Stremero. **Download editable HTML** keeps the self-contained renderer and sound available for editing. Projects save the selected transition and sound setting.

- **Bat spin** is hand-made (original supplied audio) and is not regenerated.
- The others are recreations of well-known movie and game transition styles (galaxy and clock wipes, cartoon iris, film leader, digital rain, star wipe, VHS rewind, film burn, anime speed lines, wild encounter, battle shatter, 8-bit mosaic, boss warning, versus slash, phantom cut-in, respawn scan). They are style-only: no logos, characters, game art or copyrighted sound; every sound is synthesised.
- Add or change one in `scripts/transition_defs.py`, then run `python3 scripts/build-transitions.py --thumbs` (needs numpy, ffmpeg with libmp3lame and Python Playwright for the gallery pictures). It rewrites the HTML renderers and `site/transitions-list.js`.

`site/style-picker.js` sets the height of the **Pick a style** box here and on Intros. It shows 2.2 rows (1.4 on short screens) so the cut-off row tells people there is more to scroll.

Run `python3 scripts/check-transitions.py` to check the gallery, category filters, audio preview, downloads, mobile layout and that every transition covers the whole screen at its cut and is clear at both ends. This is also checked in GitHub Actions.

Every overlay and scene plays a short transition in its own style when it appears (curtains, light iris, pixel blocks, glitch strips, ink splats, shutter doors or diagonal bands). It is plain CSS inside the overlay, so it costs nothing: in OBS tick **Refresh browser when scene becomes active** on the Browser Source and use a ~300 ms Fade. Viewers can switch it off with **Show scene transition** in the Fields panel.

Styles and which overlay uses which are in `scripts/transitions.py`.

## Rebuilding everything (in this order)

```
python3 scripts/build-game-overlays.py      # Games, Halloween and Christmas (if you changed their theme files)
python3 scripts/add-transitions.py          # adds the transition to every overlay + the editor library
python3 scripts/build-original-scenes.py    # scenes for the two Originals
python3 scripts/build-scenes.py             # scenes for everything the editor knows
node scripts/build-catalog.mjs
```

## Twitch kits and gallery pictures

- `python3 scripts/build-kits.py` and `python3 scripts/build-original-kits.py` make each overlay's Twitch panel headers and offline screen (`<overlay>/kit/`).
- `python3 scripts/build-scene-thumbs.py` renders transparent WebP pictures for Gameplay and each extra scene. CI checks the alpha channel for missing or opaque thumbnails. Run it last, after any scene changes.
- `python3 scripts/check-site.py` checks everything. GitHub also runs it on every push: a red ✗ next to a commit means something broke.

