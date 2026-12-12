(function () {
  'use strict';
  const A = window.StremeroPackAssets;
  const I = window.StremeroIntro;
  const E = window.IntroExports;
  const X = window.StremeroTransitionExport;
  const projects = window.StremeroProjects;
  const $ = id => document.getElementById(id);
  const catalog = window.OVERLAYS;
  const styles = window.STREMERO_TRANSITIONS;
  const form = $('pack-form');
  const preview = $('pack-preview');
  const status = (message, error = false) => {
    $('pack-status').textContent = message;
    $('pack-status').dataset.error = String(error);
  };
  const frameSize = '1920 × 1080';
  const storageKey = 'stremero.pack.v1';
  const fileLimit = 80 * 1024 * 1024;
  const imageLimit = 8 * 1024 * 1024;
  const baseStyles = [
    { path: 'Fancy/Starship HUD/', accent: '#4fd1ff', intro: 'orbital', transition: 'galaxy-wipe' },
    { path: 'Fancy/Arcade Cabinet/', accent: '#ff5447', intro: 'cabinet', transition: '8-bit-mosaic' },
    { path: 'Basic/Clean Slate/', accent: '#d9d6ea', intro: 'stage', transition: 'clock-wipe' },
  ];
  const mainScene = overlay => ({ id: 'main', label: 'Gameplay', fields: overlay.fields });
  const scenesFor = overlay => [mainScene(overlay), ...overlay.scenes];
  const byPath = path => catalog.find(overlay => overlay.path === path);
  const byTransition = slug => styles.find(style => style.slug === slug);
  const projectFile = (kind, data) => ({ format: 'stremero-project', version: 1, kind, data });
  const compactJson = value => JSON.stringify(value);

  const assetPromises = new Map();
  function dataUrl(path) {
    if (!assetPromises.has(path)) assetPromises.set(path,
      E.dataURL(path).catch(error => { assetPromises.delete(path); throw error; }));
    return assetPromises.get(path);
  }
  function basicSettings() {
    return {
      overlay: baseStyles[0].path, scenes: ['main', 'starting', 'brb', 'ending', 'chatting'],
      intro: baseStyles[0].intro, transition: baseStyles[0].transition, transitionSound: true,
      title: '', accent: baseStyles[0].accent, background: null, overlaySettings: {},
      introProject: null, editorProject: null,
    };
  }
  const imageData = /^data:image\/(png|jpeg|webp);base64,[a-z0-9+/]+={0,2}$/i;
  const optionalData = {
    customFont: /^data:(?:font\/[^;,]+|application\/(?:octet-stream|x-font[^;,]*|font[^;,]*|vnd\.ms-opentype));base64,[a-z0-9+/]+={0,2}$/i,
    audio: /^data:(?:audio\/[^;,]+|application\/octet-stream);base64,[a-z0-9+/]+={0,2}$/i,
    background: imageData,
  };

  function cleanImage(value, name) {
    if (!value) return null;
    if (typeof value !== 'string' || value.length > Math.ceil(imageLimit*4/3)+64 || !imageData.test(value)) {
      throw new Error('Use a PNG, JPG or WebP background up to 8 MB.');
    }
    return { data: value, name: typeof name === 'string' ? name.slice(0, 120) : 'Imported background' };
  }
  function cleanIntro(value) {
    if (!value) return null;
    if (value.version !== 1 || !I.templates[value.settings?.template]) throw new Error('This intro style is unavailable.');
    const settings = I.normalize(value.settings), assets = {};
    for (const [key, pattern] of Object.entries(optionalData)) {
      const data = value.assets?.[key];
      if (!data) continue;
      if (typeof data !== 'string' || data.length > 28*1024*1024 || !pattern.test(data)) {
        throw new Error('The intro includes an unsupported ' + key + ' upload.');
      }
      assets[key] = data;
    }
    for (const key of ['customFontName', 'audioName']) {
      if (typeof value.assets?.[key] === 'string') assets[key] = value.assets[key].slice(0, 200);
    }
    if (settings.font === 'custom' && !assets.customFont) settings.font = 'original';
    return { version: 1, settings, assets };
  }
  function cleanEditor(value) {
    if (!value) return null;
    if (!value.design?.scenes || !Array.isArray(value.images) || typeof value.name !== 'string') {
      throw new Error('This Editor project is incomplete.');
    }
    return value;
  }
  function cleanOverlayValues(source, overlay) {
    const clean = Object.create(null);
    for (const scene of scenesFor(overlay)) {
      if (!source?.[scene.id] || typeof source[scene.id] !== 'object') continue;
      clean[scene.id] = Object.fromEntries(Object.entries(source[scene.id]).filter(([key, value]) =>
        /^[a-z][a-z0-9_]{0,80}$/i.test(key) && (typeof value === 'boolean' || Number.isFinite(value) ||
          typeof value === 'string' && value.length <= 16000)));
    }
    return clean;
  }
  function normalise(data) {
    const defaults = basicSettings();
    const overlay = byPath(data.overlay);
    if (!overlay) throw new Error('This overlay base is unavailable.');
    if (data.intro && !I.templates[data.intro]) throw new Error('This intro style is unavailable.');
    if (data.transition && !byTransition(data.transition)) throw new Error('This stinger is unavailable.');
    return {
      overlay: overlay.path,
      scenes: scenesFor(overlay).filter(scene => !Array.isArray(data.scenes) || data.scenes.includes(scene.id)).map(scene => scene.id),
      intro: data.intro || '', transition: data.transition || '',
      transitionSound: data.transitionSound !== false,
      title: typeof data.title === 'string' ? data.title.slice(0, 32) : defaults.title,
      accent: A.validHex(data.accent) ? data.accent.slice(0, 7) : defaults.accent,
      background: cleanImage(data.background?.data, data.background?.name),
      overlaySettings: cleanOverlayValues(data.overlaySettings, overlay),
      introProject: cleanIntro(data.introProject),
      editorProject: cleanEditor(data.editorProject),
    };
  }

  let state = basicSettings();
  try {
    const saved = localStorage.getItem(storageKey);
    if (saved) state = normalise(JSON.parse(saved));
  } catch { /* invalid browser storage does not prevent the default pack opening */ }
  let activePreview = 'main', previewRun = 0, queuedPreview = 0, recording, raf = 0, introAudio;
  const baseButtons = new Map();

  function saveChoices() {
    const { background, introProject, editorProject, ...choices } = state;
    try { localStorage.setItem(storageKey, compactJson(choices)); } catch { /* save file remains available */ }
  }

  function addOption(select, value, name) {
    const option = document.createElement('option');
    option.value = value;
    option.textContent = name;
    select.append(option);
  }
  for (const overlay of catalog) addOption($('pack-overlay'), overlay.path, overlay.name + ' · ' + overlay.category);
  addOption($('pack-intro'), '', 'No intro');
  for (const [key, item] of Object.entries(I.templates)) addOption($('pack-intro'), key, item.name);
  addOption($('pack-transition'), '', 'No stinger');
  for (const item of styles) addOption($('pack-transition'), item.slug, item.name);

  function changeBase(path, takeSuggestions) {
    if (state.overlay !== path) state.overlaySettings = {};
    const overlay = byPath(path);
    if (!overlay) return;
    state.overlay = path;
    if (takeSuggestions) {
      const suggestions = baseStyles.find(base => base.path === path);
      if (suggestions) Object.assign(state, {
        accent: suggestions.accent, intro: suggestions.intro, transition: suggestions.transition, introProject: null,
      });
      state.scenes = scenesFor(overlay).map(scene => scene.id);
    } else {
      state.scenes = state.scenes.filter(id => scenesFor(overlay).some(scene => scene.id === id));
    }
    activePreview = state.scenes[0] || 'intro';
    sync();
  }
  for (const base of baseStyles) {
    const overlay = byPath(base.path);
    if (!overlay) continue;
    const button = document.createElement('button');
    button.type = 'button'; button.className = 'pack-base';
    const image = document.createElement('img');
    image.alt = ''; image.src = A.thumb(overlay, mainScene(overlay));
    const label = document.createElement('span'); label.textContent = overlay.name;
    button.append(image, label);
    button.addEventListener('click', () => changeBase(overlay.path, true));
    $('pack-bases').append(button); baseButtons.set(overlay.path, button);
  }

  function selectedItems(snapshot = state) {
    const overlay = byPath(snapshot.overlay);
    const items = scenesFor(overlay).filter(scene => snapshot.scenes.includes(scene.id));
    if (snapshot.intro) items.push({ id: 'intro', label: I.templates[snapshot.intro].name });
    if (snapshot.transition) items.push({ id: 'transition', label: byTransition(snapshot.transition).name });
    return items;
  }

  function sync() {
    saveChoices();
    const overlay = byPath(state.overlay);
    for (const [path, button] of baseButtons) button.setAttribute('aria-pressed', String(path === overlay.path));
    for (const key of ['overlay', 'intro', 'transition', 'title', 'accent']) form.elements.namedItem(key).value = state[key];
    $('pack-transition-sound').disabled = !state.transition;
    $('pack-transition-sound').checked = state.transitionSound;
    $('pack-background').hidden = !state.background;
    $('pack-background-name').textContent = state.background?.name || '';
    $('pack-editor-attachment').hidden = !state.editorProject;
    $('pack-scenes').replaceChildren(...scenesFor(overlay).map(scene => {
      const label = document.createElement('label'); label.className = 'pack-check';
      const input = document.createElement('input');
      input.type = 'checkbox'; input.name = 'scene'; input.value = scene.id;
      input.checked = state.scenes.includes(scene.id);
      label.append(input, scene.label);
      return label;
    }));
    const items = selectedItems();
    if (!items.some(item => item.id === activePreview)) activePreview = items[0]?.id;
    setPreviewTabs(items);
    $('pack-order').replaceChildren(...items.map(item => {
      const li = document.createElement('li'); li.textContent = item.label; return li;
    }));
    $('pack-download').disabled = !items.length;
    $('pack-codec').hidden = !state.transition || X.supported();
    drawPreview();
  }

  function setPreviewTabs(items) {
    $('pack-preview-tabs').replaceChildren(...items.map(item => {
      const button = document.createElement('button');
      button.type = 'button'; button.textContent = item.label;
      button.dataset.preview = item.id;
      button.setAttribute('aria-pressed', String(item.id === activePreview));
      return button;
    }));
  }

  function introSettings(snapshot) {
    const imported = snapshot.introProject?.settings;
    const choices = imported?.template === snapshot.intro ? imported : I.templateDefaults(snapshot.intro);
    return I.normalize({
      ...choices, title: snapshot.title.trim() || 'Your channel', accent: snapshot.accent,
      iconColor: snapshot.accent, loop: false,
    });
  }
  async function introAssets(snapshot) {
    const imported = snapshot.introProject?.settings.template === snapshot.intro ? snapshot.introProject.assets : {};
    const [font, fontRegular, fontLicense, audio] = await Promise.all([
      dataUrl('_intros/LiberationSans-Bold.ttf'), dataUrl('_intros/LiberationSans-Regular.ttf'),
      A.text('_intros/FONT-LICENSE.txt'), imported.audio || dataUrl('_intros/' + I.templates[snapshot.intro].sound),
    ]);
    return {
      ...imported, font, fontRegular, fontLicense, audio,
      background: snapshot.background?.data || imported.background || null,
    };
  }
  const loadedFonts = new Map();
  function loadIntroFont(data, name, weight) {
    const key = name + weight + data;
    if (!loadedFonts.has(key)) {
      loadedFonts.set(key, E.loadFont(data, name, weight).catch(error => { loadedFonts.delete(key); throw error; }));
    }
    return loadedFonts.get(key);
  }
  function stopPreview() {
    cancelAnimationFrame(raf);
    if (introAudio) { introAudio.pause(); introAudio = null; }
    const frame = preview.querySelector('iframe[data-transition]');
    const page = frame?.contentWindow;
    (page?.stremeroTransition || page?.batTransition)?.stop();
  }
  function queuePreview() {
    cancelAnimationFrame(queuedPreview);
    queuedPreview = requestAnimationFrame(drawPreview);
  }

  async function drawPreview() {
    const run = ++previewRun;
    const snapshot = state, id = activePreview, overlay = byPath(snapshot.overlay);
    const item = selectedItems(snapshot).find(candidate => candidate.id === id);
    stopPreview();
    $('pack-preview-label').textContent = item?.label || 'Preview';
    const play = $('pack-play');
    play.hidden = true;
    play.onclick = null;
    if (!item) {
      preview.replaceChildren(document.createTextNode('Choose a scene, an intro or a stinger to preview.'));
      preview.setAttribute('aria-busy', 'false');
      return;
    }
    preview.setAttribute('aria-busy', 'true');
    try {
      if (id === 'transition') {
        const style = byTransition(snapshot.transition);
        const frame = document.createElement('iframe');
        frame.dataset.transition = '';
        frame.title = style.name + ' preview';
        frame.addEventListener('load', () => {
          if (run !== previewRun) return;
          const page = frame.contentWindow;
          const player = page.stremeroTransition || page.batTransition;
          if (!player) { status('The stinger preview could not load.', true); return; }
          player.render(style.still);
          play.hidden = false;
          play.onclick = () => {
            frame.contentDocument.querySelector('audio').muted = !state.transitionSound;
            player.play();
          };
        });
        frame.src = '_transitions/' + style.slug + '.html?autoplay=0';
        preview.replaceChildren(frame);
      } else if (id === 'intro') {
        const [assets, settings] = [await introAssets(snapshot), introSettings(snapshot)];
        const faces = [
          loadIntroFont(assets.font, 'Stremero Original', '700 900'),
          loadIntroFont(assets.fontRegular, 'Stremero Original', '100 600'),
        ];
        if (assets.customFont) faces.push(loadIntroFont(assets.customFont, 'Stremero Custom', '100 900'));
        const [background] = await Promise.all([E.loadImage(assets.background), ...faces]);
        if (run !== previewRun) return;
        const canvas = document.createElement('canvas');
        canvas.width = 960; canvas.height = 540;
        canvas.setAttribute('aria-label', item.label + ' preview');
        const renderer = new I.Renderer(canvas, settings);
        renderer.backgroundImage = background;
        const duration = I.duration(settings);
        renderer.draw(settings.template === 'orbital' ? I.orbitalTimeline(settings).cue+.2 : duration);
        preview.replaceChildren(canvas);
        play.hidden = false;
        play.onclick = () => {
          stopPreview();
          if (settings.sound) {
            introAudio = new Audio(assets.audio);
            introAudio.volume = settings.volume/100;
            introAudio.currentTime = settings.audioOffset;
            introAudio.play().catch(() => status('The browser could not play the intro audio.', true));
          }
          const start = performance.now();
          const tick = now => {
            if (run !== previewRun) return;
            const time = Math.min(duration, (now-start)/1000);
            renderer.draw(time);
            if (time < duration) raf = requestAnimationFrame(tick);
            else if (introAudio) introAudio.pause();
          };
          renderer.draw(0);
          raf = requestAnimationFrame(tick);
        };
      } else {
        const files = await A.sceneFiles(overlay, item, snapshot);
        const html = await A.sceneDocument(files, item.label, snapshot.background, true);
        if (run !== previewRun) return;
        const frame = document.createElement('iframe');
        frame.title = item.label + ' overlay preview';
        frame.setAttribute('sandbox', 'allow-scripts');
        frame.srcdoc = html;
        preview.replaceChildren(frame);
      }
    } catch (error) {
      if (run === previewRun) {
        preview.replaceChildren(document.createTextNode('This preview could not load.'));
        status(error.message, true);
      }
    } finally {
      if (run === previewRun) preview.setAttribute('aria-busy', 'false');
    }
  }

  $('pack-preview-tabs').addEventListener('click', event => {
    const button = event.target.closest('[data-preview]');
    if (!button) return;
    activePreview = button.dataset.preview;
    for (const tab of $('pack-preview-tabs').children) tab.setAttribute('aria-pressed', String(tab === button));
    drawPreview();
  });
  form.addEventListener('submit', event => event.preventDefault());
  form.addEventListener('change', event => {
    const input = event.target;
    if (input.name === 'overlay') { changeBase(input.value, false); return; }
    if (input.name === 'scene') {
      state.scenes = [...form.querySelectorAll('[name="scene"]:checked')].map(item => item.value);
    } else if (input.name === 'intro' || input.name === 'transition') {
      state[input.name] = input.value;
      if (input.name === 'intro' && state.introProject?.settings.template !== input.value) state.introProject = null;
      if (input.value) activePreview = input.name;
    } else if (input.name === 'transitionSound') {
      state.transitionSound = input.checked;
    } else return;
    sync();
  });
  for (const key of ['title', 'accent']) $('pack-' + key).addEventListener('input', event => {
    state[key] = event.target.value;
    saveChoices(); queuePreview();
  });
  $('pack-upload').addEventListener('change', async event => {
    const input = event.target, file = input.files[0];
    if (!file) return;
    try {
      if (file.size > imageLimit) throw new Error('Use a PNG, JPG or WebP background up to 8 MB.');
      const background = cleanImage(await E.blobData(file), file.name);
      await E.loadImage(background.data);
      state.background = background; sync(); status('Background added to your pack.');
    } catch (error) { status(error.message, true); }
    finally { input.value = ''; }
  });
  $('pack-remove').addEventListener('click', () => { state.background = null; sync(); status('Background removed.'); });
  $('pack-editor-remove').addEventListener('click', () => { state.editorProject = null; sync(); status('Editor project removed from the pack.'); });
  $('pack-editor-download').addEventListener('click', () => {
    if (state.editorProject) downloadJson(projectFile('editor', state.editorProject), 'stremero-editor.json');
  });

  function downloadJson(payload, filename) {
    const blob = new Blob([compactJson(payload)], { type: 'application/json' });
    if (blob.size > fileLimit) throw new Error('This project exceeds 80 MB. Remove some uploads before saving.');
    projects.download(blob, filename);
  }
  function currentName(snapshot = state) {
    return (snapshot.title.trim() || byPath(snapshot.overlay).name).toLowerCase()
      .replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 48) || 'stremero';
  }
  $('pack-save').addEventListener('click', () => {
    try { downloadJson(projectFile('pack', state), currentName() + '-pack.json'); status('Project saved.'); }
    catch (error) { status(error.message, true); }
  });
  $('pack-open').addEventListener('click', () => $('pack-open-file').click());
  function importProject(project) {
    const original = state;
    if (project.format === 'stremero-project' && project.version === 1 && project.data) {
      const data = project.data;
      if (project.kind === 'pack') return normalise(data);
      if (project.kind === 'transition') return normalise({ ...original, transition: data.style, transitionSound: data.sound });
      if (project.kind === 'overlay') {
        const overlay = byPath(data.overlay);
        if (!overlay) throw new Error('This overlay base is unavailable.');
        const scene = scenesFor(overlay).find(item => item.id === data.scene) || mainScene(overlay);
        const overlaySettings = overlay.path === original.overlay ? original.overlaySettings : {};
        return normalise({ ...original, overlay: overlay.path, title: data.name ?? original.title,
          scenes: [...new Set([...original.scenes, scene.id])],
          accent: data.settings?.c_accent || original.accent,
          background: data.background ? cleanImage(data.background, 'Overlay background') : original.background,
          overlaySettings: { ...overlaySettings, [scene.id]: data.settings },
        });
      }
      if (project.kind === 'editor') return normalise({ ...original, editorProject: cleanEditor(data) });
    }
    if (!project.format && project.settings) {
      const introProject = cleanIntro(project);
      return normalise({ ...original, intro: introProject.settings.template,
        title: introProject.settings.title, accent: introProject.settings.accent, introProject });
    }
    throw new Error('Choose a Stremero pack, overlay, intro, stinger or Editor project.');
  }
  $('pack-open-file').addEventListener('change', async event => {
    const input = event.target, file = input.files[0];
    if (!file) return;
    try {
      if (file.size > fileLimit) throw new Error('This project exceeds 80 MB.');
      const project = JSON.parse(await file.text());
      const next = importProject(project || {});
      if (next.background) await E.loadImage(next.background.data);
      state = next;
      activePreview = project.settings ? 'intro' : project.kind === 'transition' ? 'transition' :
        project.kind === 'overlay' ? project.data.scene : state.scenes[0];
      sync();
      status(project.kind === 'editor' ? 'Editor project attached. Download it to reopen your layers in the Editor.' : 'Project opened.');
    } catch (error) { status(error instanceof SyntaxError ? 'This file is not a valid project.' : error.message, true); }
    finally { input.value = ''; }
  });

  function setup(snapshot, overlay, webm, intro, style) {
    const scenes = scenesFor(overlay).filter(scene => snapshot.scenes.includes(scene.id));
    const lines = [
      (snapshot.title || overlay.name) + ' — Stremero stream pack',
      '', 'Extract the ZIP before using it. Open stream-pack.json in Build a pack to resume your edits.',
    ];
    if (scenes.length) {
      lines.push('', 'OBS SCENES', 'For each selected scene create an OBS scene, then add a Browser Source.',
        'Enable Local file, choose the matching file in OBS Scenes and set the size to ' + frameSize + '.',
        'Put that Browser Source above your capture or webcam. Enable Refresh browser when scene becomes active to replay its opening animation.',
        'Use StreamElements instead when you want live alerts, chat and follower events.',
        '', 'STREAMELEMENTS', 'Create one overlay per desired scene and add a Custom Widget.',
        'Paste the corresponding files from StreamElements into the HTML, CSS, JS and Fields tabs.',
        'Save the overlay and add its URL to the corresponding OBS scene as a Browser Source.');
      if (snapshot.background) lines.push('The background is embedded in the OBS HTML. In StreamElements, upload the image from Assets in the widget Fields.');
      lines.push('', ...scenes.map(scene => '• ' + scene.label + ' — OBS Scenes/' + scene.id + '.html'));
    }
    if (intro) lines.push('', 'INTRO', 'Add Intro/intro.html as a local Browser Source at ' + frameSize + '.',
      'Enable Refresh browser when scene becomes active and Control audio via OBS.');
    if (style) {
      lines.push('', 'STINGER');
      if (webm) lines.push('In OBS, add a Stinger in Scene Transitions and choose Stinger/stinger.webm.',
        'Set Transition Point Type to Time and enter ' + style.cut + ' ms.');
      else lines.push('This export contains the editable stinger HTML. To create its WebM, open Stinger/stremero-transition.json on the Transitions page in Chrome or Edge.',
        new URL('transitions.html?transition=' + style.slug, location.href).href,
        'Add the exported WebM to OBS as a Stinger and set its cut to ' + style.cut + ' ms.');
    }
    if (snapshot.editorProject) lines.push('', 'EDITOR PROJECT',
      'Open Editor/stremero-editor.json on the Stremero Editor page to resume its custom layers.');
    return lines.join('\n') + '\n';
  }

  async function exportPack(snapshot, signal) {
    const entries = [['stream-pack.json', compactJson(projectFile('pack', snapshot))]];
    const overlay = byPath(snapshot.overlay);
    const selected = scenesFor(overlay).filter(scene => snapshot.scenes.includes(scene.id));
    const style = byTransition(snapshot.transition);
    function check() {
      if (signal.aborted) throw new DOMException('Export cancelled', 'AbortError');
    }
    for (const scene of selected) {
      status('Packing ' + scene.label + '…');
      const files = await A.sceneFiles(overlay, scene, snapshot);
      const local = await A.sceneDocument(files, scene.label, snapshot.background);
      check();
      entries.push(['OBS Scenes/' + scene.id + '.html', local],
        ['StreamElements/' + scene.id + '/HTML.html', files.html],
        ['StreamElements/' + scene.id + '/CSS.css', files.css],
        ['StreamElements/' + scene.id + '/JS.js', files.js],
        ['StreamElements/' + scene.id + '/Fields.json', JSON.stringify(files.fields, null, 2)]);
    }
    if (snapshot.background) {
      const response = await fetch(snapshot.background.data);
      const image = await response.blob();
      entries.push(['Assets/background.' + (image.type.split('/')[1] === 'jpeg' ? 'jpg' : image.type.split('/')[1]), image]);
    }
    if (snapshot.intro) {
      status('Packing the intro…');
      const settings = introSettings(snapshot);
      const assets = await introAssets(snapshot);
      check();
      entries.push(['Intro/intro.html', E.html(settings, assets, I.runtimeSource)],
        ['Intro/stremero-intro.json', compactJson({ version: 1, settings, assets: {
          customFont: assets.customFont || null, customFontName: assets.customFontName || '',
          audio: assets.audio, audioName: assets.audioName || '', background: assets.background,
        } })]);
    }
    let webm = false;
    if (style) {
      const file = '_transitions/' + style.slug + '.html';
      entries.push(['Stinger/editable.html', await A.text(file)],
        ['Stinger/stremero-transition.json', compactJson(projectFile('transition', { style: style.slug, sound: snapshot.transitionSound }))]);
      check();
      if (X.supported()) {
        try {
          const stinger = await X.render({
            file, duration: style.duration, cut: style.cut, muted: !snapshot.transitionSound, signal,
            progress: value => status('Encoding stinger · ' + Math.round(value*100) + '%'),
          });
          entries.push(['Stinger/stinger.webm', stinger]);
          webm = true;
        } catch (error) {
          if (signal.aborted || error.name === 'AbortError') throw error;
        }
      }
    }
    if (snapshot.editorProject) entries.push(['Editor/stremero-editor.json', compactJson(projectFile('editor', snapshot.editorProject))]);
    entries.unshift(['START-HERE.txt', setup(snapshot, overlay, webm, snapshot.intro, style)]);
    check();
    status('Preparing the ZIP…');
    const zip = await A.zip(entries);
    check();
    projects.download(zip, currentName(snapshot) + '-stream-pack.zip');
    status(style && !webm ? 'Pack ready. The stinger is included as editable HTML because WebM encoding was unavailable.' : 'Pack downloaded. Open START-HERE.txt for setup.');
  }

  $('pack-download').addEventListener('click', async () => {
    if (recording) return;
    const controller = new AbortController();
    recording = controller;
    const controls = [...form.elements, $('pack-save'), $('pack-open'), $('pack-download')];
    const previous = controls.map(control => control.disabled);
    controls.forEach(control => { control.disabled = true; });
    $('pack-cancel').hidden = false;
    stopPreview();
    try { await exportPack(structuredClone(state), controller.signal); }
    catch (error) { status(error.name === 'AbortError' ? 'Export cancelled.' : error.message, error.name !== 'AbortError'); }
    finally {
      recording = null;
      controls.forEach((control, i) => { control.disabled = previous[i]; });
      $('pack-cancel').hidden = true;
    }
  });
  $('pack-cancel').addEventListener('click', () => recording?.abort());
  window.addEventListener('pagehide', () => { stopPreview(); recording?.abort(); });

  sync();
})();
