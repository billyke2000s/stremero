(function () {
  'use strict';
  const escape = text => String(text).replace(/[&<>"']/g, ch => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  })[ch]);

  // The widget can receive old placeholder Fields values from StreamElements.
  // Keep the exported name as a fallback, but allow real name edits in Fields.
  function javascript(source, name) {
    const fallback = JSON.stringify(name).replace(/</g, '\\u003c');
    return source.replace(/\bname:\s*f\.streamerName\b/g, () =>
      `name: (typeof f.streamerName === 'string' && f.streamerName.trim() && f.streamerName.trim().toLowerCase() !== 'your cool name' ? f.streamerName : ${fallback})`);
  }

  // Includes the nameplate, title and transition, regardless of the tag used.
  function html(source, name) {
    return source.replace(/(<[\w-]+\b[^>]*\bdata-field=["']name["'][^>]*>)[^<]*(<\/[\w-]+>)/gi,
      (match, open, close) => open + escape(name) + close);
  }

  globalThis.StremeroWidget = { javascript, html };
})();
