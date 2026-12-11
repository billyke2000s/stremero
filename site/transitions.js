'use strict';
const $ = id => document.getElementById(id);
const styles = window.STREMERO_TRANSITIONS;
const frame = $('transition-frame');
const play = $('play-wipe');
const download = $('download-transition');
const cancel = $('cancel-transition');
const status = message => { $('transition-status').textContent = message; };
let selected, recording;
const styleButtons = new Map();

for (const style of styles) {
  const button = document.createElement('button');
  button.className = 'template-card';
  button.type = 'button';
  const thumb = document.createElement('img');
  thumb.src = '_transitions/thumbs/' + style.slug + '.jpg';
  thumb.alt = '';
  thumb.width = 640;
  thumb.height = 360;
  const label = document.createElement('span');
  label.append(style.name);
  const tag = document.createElement('small');
  tag.textContent = style.category;
  label.append(tag);
  button.append(thumb, label);
  button.addEventListener('click', () => pick(style));
  styleButtons.set(style, button);
  $('transition-grid').append(button);
}
for (const name of ['All', ...new Set(styles.map(style => style.category))]) {
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = name;
  button.setAttribute('aria-pressed', String(name === 'All'));
  button.addEventListener('click', () => filter(name));
  $('transition-filters').append(button);
}
function filter(name) {
  for (const button of $('transition-filters').children) {
    button.setAttribute('aria-pressed', String(button.textContent === name));
  }
  for (const [style, button] of styleButtons) button.hidden = name !== 'All' && style.category !== name;
  $('transition-grid').scrollTop = 0;
}
const fileFor = style => '_transitions/' + style.slug + '.html';
const api = () => frame.contentWindow.stremeroTransition || frame.contentWindow.batTransition;
function pick(style) {
  if (selected === style) return;
  selected = style;
  play.disabled = true;
  download.disabled = true;
  $('transition-name').textContent = style.name;
  $('transition-description').textContent = style.description;
  $('transition-timing').textContent = (style.duration / 1000).toFixed(2) + ' s · Cut at ' + style.cut + ' ms';
  $('obs-cut').textContent = style.cut + ' ms';
  $('download-transition-html').href = fileFor(style);
  $('download-transition-html').download = 'stremero-' + style.slug + '.html';
  for (const [item, button] of styleButtons) button.setAttribute('aria-pressed', String(item === style));
  const url = new URL(location.href);
  url.searchParams.set('transition', style.slug);
  history.replaceState(null, '', url);
  status('Loading preview…');
  frame.src = fileFor(style) + '?autoplay=0';
}
frame.addEventListener('load', () => {
  if (!api()) { status('The transition preview could not load.'); return; }
  api().render(selected.still);
  play.disabled = false;
  download.disabled = !!recording || !StremeroTransitionExport.supported();
  if (!recording) status(download.disabled ? 'WebM export needs a browser such as Chrome or Edge.' : '');
});
play.addEventListener('click', () => {
  frame.contentDocument.querySelector('audio').muted = !$('transition-sound').checked;
  api().play();
});
download.addEventListener('click', async () => {
  if (recording) return;
  const style = selected;
  const controller = new AbortController();
  recording = controller;
  download.disabled = true;
  cancel.hidden = false;
  api().stop();
  status('Preparing WebM. Keep this tab visible.');
  try {
    const blob = await StremeroTransitionExport.render({
      file: fileFor(style), duration: style.duration, cut: style.cut,
      muted: !$('transition-sound').checked, signal: controller.signal,
      progress: progress => status('Encoding ' + Math.floor(progress * 100) + '%'),
    });
    StremeroProjects.download(blob, 'stremero-' + style.slug + '.webm');
    status('WebM ready. Use it as a Stinger in OBS.');
  } catch (error) {
    status(error.name === 'AbortError' ? 'Export cancelled.' : error.message || 'WebM export failed.');
  } finally {
    recording = null;
    cancel.hidden = true;
    download.disabled = play.disabled || !StremeroTransitionExport.supported();
  }
});
cancel.addEventListener('click', () => recording?.abort());
StremeroProjects.wire({
  kind: 'transition', saveButton: $('save-project'), openButton: $('open-project'), input: $('load-project'),
  collect: () => ({ style: selected.slug, sound: $('transition-sound').checked }),
  restore: data => {
    const style = styles.find(item => item.slug === data.style);
    if (!style || typeof data.sound !== 'boolean') throw new Error('This project uses an unavailable transition.');
    filter('All');
    $('transition-sound').checked = data.sound;
    pick(style);
  },
  status: message => { $('project-status').textContent = message; },
});
pick(styles.find(style => style.slug === new URLSearchParams(location.search).get('transition')) || styles[0]);
