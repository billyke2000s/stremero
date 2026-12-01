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
  - Optional files: `fields.json` (StreamElements Fields), `icon.png` (800 × 450 preview picture), `START-HERE.txt` (setup help) and `overlay.json` (webcam / game window positions and search tags).
- **Move or rename:** move or rename the folders. The folder name is what the site shows.
- **Hide something without deleting it:** start its folder name with `_` (for example `_drafts`).

`site/catalog.js` is the list the website reads. **Don't edit it by hand.** Cloudflare remakes it from the folders every time you push. To remake it yourself, run `node scripts/build-catalog.mjs`.

## Cloudflare Pages settings (Git integration)

| Setting | Value |
| --- | --- |
| Framework preset | None |
| Build command | `node scripts/build-catalog.mjs` |
| Build output directory | `site` |

## The editor

`site/editor.html` can mix parts from the overlays made by the overlay generator. Those overlays have `"editor": true` in their `overlay.json`. Overlays you add by hand still appear in the gallery, but not in the editor's parts list.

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

## Intro maker

The **Intros** top-menu tab opens `site/intros.html`, a gallery laid out like Transitions: one card per intro style with Movie / Cool / Classic chips. A card opens the editor at `site/intro-studio.html?style=<id>`. After adding or renaming a style in `site/intro-renderer.js`, run `python3 scripts/build-intro-gallery.py` (Python Playwright) to rebuild the cards and their pictures in `site/_intros/thumbs/`.

| Group | Styles |
| --- | --- |
| Movie | Film Leader (3-2-1 countdown), Epic Trailer (lens flares and braams), Grand Curtain (theatre curtains and fanfare), Hyperspace (warp jump), Noir Mystery (rain and typewriter) |
| Cool | Neon Sign (flickering tubes), Glitch Signal (RGB split and corruption), Retro Drive (synthwave sun and grid), Pixel Start (8-bit blocks), Power Surge (energy charge and shockwave) |
| Classic | The Classic community template |

Picking a style keeps the channel name (and the subtitle, if you changed it) and loads that style's colours, font, timing and sound. **Reset style** restores the current style completely. The Classic template starts with Obskyra / hub / community, the original Liberation Sans Bold font, black / white / orange colours, a 2.96-second timeline and the drum sting; its box, REC and icon controls are only shown for Classic.

Every style is drawn in code in `site/intro-renderer.js` (`TEMPLATES`), so it costs nothing to host and works in the offline HTML download. Their sounds are original, synthesised by `python3 scripts/build-intro-sounds.py` (numpy, scipy and ffmpeg) into `site/_intros/sounds/`. The sound timings match each style's default timing, so if you change a style's timing, change both.

Change the channel name, box lettering, subtitle and recording label; choose a font or upload one; edit every colour, sizes, spacing, positions, box corners, icon stages, timing, rotation and sound. Background images, transparent HTML/PNG, sound volume and custom audio are supported. Files are processed locally. Settings save in browser storage; **Save project** also keeps uploaded fonts, images and audio in a JSON file for **Open project**.

- **Download HTML:** one offline file with the renderer, settings, fonts, font license, audio and any background image embedded. It autoplays on opening. Browsers that block audible autoplay show **Play with sound**; space restarts playback. For OBS, add the downloaded file as a local Browser Source at 1920 × 1080, enable **Refresh browser when scene becomes active** and **Control audio via OBS**.
- **Export video:** real-time capture with audio at 1080p / 720p and 50 / 30 fps. The browser chooses MP4 when supported, otherwise WebM. Keep the tab visible while recording. Transparent video is flattened onto the selected background colour; HTML and PNG retain transparency.
- **Save frame:** the currently displayed frame as PNG, including timeline scrubbing.

`intro-renderer.js` owns the deterministic canvas timeline and validated defaults; `intro-export.js` handles assets, audio and exports; `intros.js` connects the editor controls. Assets in `site/_intros/` are excluded from the overlay catalog. No server, dependency install or external font service is needed. Run `python3 scripts/check-intros.py` for browser checks; GitHub runs these in a separate job alongside the existing overlay checks.

## Scene transitions

The top-menu **Transitions** gallery is at `site/transitions.html`. Its categories are **Movies**, **Games** and **And the rest**. Click a card to open `site/preview.html?transition=<slug>`; **Play wipe** previews it with sound and **Download transition** saves the file (`stremero-<slug>.html`).

Each transition is ONE self-contained HTML file in `site/_transitions/` (renderer and sound embedded, no internet needed). That folder is excluded from the overlay catalog. In OBS: add a Browser Source, tick **Local file**, pick the downloaded file, set it to the canvas size, enable **Refresh browser when scene becomes active** and **Control audio via OBS**. It plays on loading, is fully covered at its cut point and ends transparent.

- **Bat spin** is hand-made (original supplied audio) and is not regenerated.
- The others are recreations of well-known movie and game transition styles (galaxy and clock wipes, cartoon iris, film leader, digital rain, star wipe, VHS rewind, film burn, anime speed lines, wild encounter, battle shatter, 8-bit mosaic, boss warning, versus slash, phantom cut-in, respawn scan). They are style-only: no logos, characters, game art or copyrighted sound; every sound is synthesised.
- Add or change one in `scripts/transition_defs.py`, then run `python3 scripts/build-transitions.py --thumbs` (needs numpy, ffmpeg with libmp3lame and Python Playwright for the gallery pictures). It rewrites the files, the gallery cards in `transitions.html` and `site/transitions-list.js`.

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
- `python3 scripts/build-scene-thumbs.py` makes the small scene pictures the gallery flicks through. Run it last, after any scene changes.
- `python3 scripts/check-site.py` checks everything. GitHub also runs it on every push: a red ✗ next to a commit means something broke.

