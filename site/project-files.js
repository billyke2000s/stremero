(function () {
  'use strict';
  const limit = 80 * 1024 * 1024;
  function download(blob, filename) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }
  function save(kind, data) {
    const project = new Blob([JSON.stringify({ format: 'stremero-project', version: 1, kind, data })], { type: 'application/json' });
    if (project.size > limit) throw new Error('This project exceeds 80 MB. Remove some uploads before saving.');
    download(project, 'stremero-' + kind + '.json');
  }
  async function read(file, kind) {
    if (file.size > limit) throw new Error('This project exceeds 80 MB.');
    let project;
    try { project = JSON.parse(await file.text()); }
    catch { throw new Error('This file is not a valid project.'); }
    if (project?.format !== 'stremero-project' || project.version !== 1 || project.kind !== kind || !project.data) {
      throw new Error('Choose a Stremero ' + kind + ' project.');
    }
    return project.data;
  }
  function wire({ kind, saveButton, openButton, input, collect, restore, status }) {
    saveButton.addEventListener('click', async () => {
      try { save(kind, await collect()); status('Project saved.'); }
      catch (error) { status(error.message); }
    });
    openButton.addEventListener('click', () => input.click());
    input.addEventListener('change', async () => {
      const file = input.files[0];
      input.value = '';
      if (!file) return;
      try { await restore(await read(file, kind)); status('Project opened.'); }
      catch (error) { status(error.message); }
    });
  }
  async function image(data) {
    if (typeof data !== 'string' || !/^data:image\/(?:png|jpeg|webp|gif|avif|bmp);base64,/i.test(data)) {
      throw new Error('This project contains an unsupported image.');
    }
    const blob = await (await fetch(data)).blob();
    const bitmap = await createImageBitmap(blob);
    bitmap.close();
    return blob;
  }
  window.StremeroProjects = { download, wire, image };
})();
