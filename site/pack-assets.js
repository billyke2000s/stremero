(function () {
  'use strict';
  const escape = value => String(value).replace(/[&<>"']/g, char => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  })[char]);
  const json = value => JSON.stringify(value).replace(/</g, '\\u003c');
  const script = source => '<script>' + source.replace(/<\/script/gi, '<\\/script') + '</script>';
  const encoder = new TextEncoder();
  const cache = new Map();

  function url(path) {
    return path.split('/').map(encodeURIComponent).join('/');
  }

  function text(path) {
    if (!cache.has(path)) {
      const result = fetch(url(path)).then(response => {
        if (!response.ok) throw new Error('Could not load ' + path.split('/').pop() + '.');
        return response.text();
      }).catch(error => { cache.delete(path); throw error; });
      cache.set(path, result);
    }
    return cache.get(path);
  }

  function scenePath(overlay, scene) {
    return overlay.path + (scene.id === 'main' ? '' : 'scenes/' + scene.id + '/');
  }

  function thumb(overlay, scene) {
    return url(scenePath(overlay, scene) + (scene.id === 'main' ? overlay.icon : scene.thumb));
  }

  const accentFields = ['c_accent', 'c_cam_border', 'c_game_frame', 'c_goal_fill', 'c_chat_name'];
  const validHex = value => typeof value === 'string' && /^#[0-9a-f]{6}(?:[0-9a-f]{2})?$/i.test(value);
  function validField(definition, value) {
    if (definition.type === 'colorpicker') return validHex(value);
    if (definition.type === 'checkbox') return typeof value === 'boolean';
    if (definition.type === 'number' || definition.type === 'slider') return Number.isFinite(value);
    return typeof value === 'string' && value.length <= 16000;
  }

  async function sceneFiles(overlay, scene, settings) {
    const base = scenePath(overlay, scene);
    const main = scene.id === 'main';
    const [source, css, js, fieldText] = await Promise.all([
      text(base + (main ? overlay.html : 'overlay.html')),
      text(base + (main ? overlay.css : 'styles.css')),
      text(base + (main ? overlay.js : 'overlay.js')),
      scene.fields ? text(base + scene.fields) : '{}',
    ]);
    const fields = JSON.parse(fieldText);
    const name = settings.title.trim() || 'Your channel';
    const inherited = settings.overlaySettings?.[scene.id] || {};
    for (const [key, definition] of Object.entries(fields)) {
      if (definition.type !== 'hidden' && !['bgImage', 'alertSound'].includes(key) &&
          Object.hasOwn(inherited, key) && validField(definition, inherited[key])) {
        definition.value = inherited[key];
      }
    }
    for (const key of accentFields) {
      if (!fields[key]) continue;
      const alpha = validHex(fields[key].value) ? fields[key].value.slice(7) : '';
      fields[key].value = settings.accent + alpha;
    }
    if (fields.streamerName) fields.streamerName.value = name;
    const html = source
      .replace(/\{\{STREAMER_NAME\}\}|Your cool name|obskyra/gi, () => escape(name))
      .replace(/(<span data-field="(youtube|tiktok|twitch|customText)">)[^<]*(<\/span>)/g,
        (match, first, key, last) => fields[key]?.value ? first + escape(fields[key].value) + last : match);
    const vars = accentFields.filter(key => fields[key]).map(key =>
      '--' + key.slice(2).replace(/_/g, '-') + ':' + fields[key].value
    ).join(';');
    return {
      base, html, css: css + (vars ? '\n.ov{' + vars + '}\n' : ''), js,
      fields, fieldData: Object.fromEntries(Object.entries(fields).map(([key, value]) => [key, value.value])),
    };
  }

  async function sceneDocument(files, label, background, preview = false) {
    const demo = preview ? await text('preview-demo.js') : '';
    const fields = { ...files.fieldData };
    if (background) fields.bgImage = background.data;
    const boot = 'window.__FIELDS=' + json(fields) + ';' + (preview ? '' :
      'dispatchEvent(new CustomEvent("onWidgetLoad",{detail:{fieldData:window.__FIELDS,currency:{code:"USD"},session:{data:{}}}}));');
    const base = new URL(url(files.base), location.href).href;
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">' +
      '<title>' + escape(label) + '</title><base href="' + escape(base) + '"><style>html,body{margin:0;width:100%;height:100%;overflow:hidden;background:transparent}' +
      files.css + (preview ? 'html,body{background:radial-gradient(ellipse at 30% 73%,#283342,transparent 65%),#111520!important}' : '') +
      '</style></head><body>' + files.html + script(files.js) + script(boot) +
      // Overlays size themselves on "resize", which a new preview frame can miss while it has no size yet.
      (preview ? script('new ResizeObserver(()=>dispatchEvent(new Event("resize"))).observe(document.documentElement)') : '') +
      (demo ? script(demo) : '') + '</body></html>';
  }

  const crcTable = Uint32Array.from({ length: 256 }, (_, value) => {
    for (let bit = 0; bit < 8; bit++) value = (value >>> 1) ^ (value & 1 ? 0xedb88320 : 0);
    return value >>> 0;
  });
  function crc32(bytes) {
    let crc = 0xffffffff;
    for (const byte of bytes) crc = (crc >>> 8) ^ crcTable[(crc ^ byte) & 255];
    return (crc ^ 0xffffffff) >>> 0;
  }
  function header(size, signature) {
    const bytes = new Uint8Array(size);
    const view = new DataView(bytes.buffer);
    view.setUint32(0, signature, true);
    return { bytes, word: (offset, value) => view.setUint16(offset, value, true),
      long: (offset, value) => view.setUint32(offset, value, true) };
  }

  // Files are stored without compression since the larger assets already use
  // WebM or image compression. Build the central directory from the same bytes.
  async function zip(entries) {
    const chunks = [], directory = [];
    let offset = 0, directorySize = 0;
    for (const [path, content] of entries) {
      const name = encoder.encode(path);
      const data = typeof content === 'string' ? encoder.encode(content) : new Uint8Array(await content.arrayBuffer());
      const crc = crc32(data);
      const local = header(30, 0x04034b50);
      local.word(4, 20); local.word(6, 0x800); local.word(12, 0x21);
      local.long(14, crc); local.long(18, data.length); local.long(22, data.length); local.word(26, name.length);
      chunks.push(local.bytes, name, data);
      const central = header(46, 0x02014b50);
      central.word(4, 20); central.word(6, 20); central.word(8, 0x800); central.word(14, 0x21);
      central.long(16, crc); central.long(20, data.length); central.long(24, data.length);
      central.word(28, name.length); central.long(42, offset);
      directory.push(central.bytes, name);
      offset += 30 + name.length + data.length;
      directorySize += 46 + name.length;
    }
    const end = header(22, 0x06054b50);
    end.word(8, entries.length); end.word(10, entries.length);
    end.long(12, directorySize); end.long(16, offset);
    return new Blob([...chunks, ...directory, end.bytes], { type: 'application/zip' });
  }

  window.StremeroPackAssets = { url, thumb, text, sceneFiles, sceneDocument, zip, validHex };
})();
