(function () {
  'use strict';
  const width = 1920, height = 1080, fps = 60;
  const videoConfig = {
    codec: 'vp09.00.41.08', width, height, framerate: fps,
    bitrate: 12000000, latencyMode: 'realtime', hardwareAcceleration: 'prefer-software',
  };
  const text = new TextEncoder();
  const uint = number => {
    const bytes = [number & 255];
    while ((number >>>= 8)) bytes.unshift(number & 255);
    return Uint8Array.from(bytes);
  };
  function size(length) {
    for (let count = 1; count <= 5; count++) {
      if (length >= 2 ** (7 * count) - 1) continue;
      const bytes = new Uint8Array(count);
      for (let i = count - 1; i >= 0; i--) {
        bytes[i] = length & 255;
        length = Math.floor(length / 256);
      }
      bytes[0] |= 1 << (8 - count);
      return bytes;
    }
    throw new Error('This video is too large to export.');
  }
  function element(id, ...parts) {
    const length = parts.reduce((sum, part) => sum + part.length, 0);
    const header = uint(id), prefix = size(length);
    const result = new Uint8Array(header.length + prefix.length + length);
    result.set(header);
    result.set(prefix, header.length);
    let offset = header.length + prefix.length;
    for (const part of parts) {
      result.set(part, offset);
      offset += part.length;
    }
    return result;
  }
  const number = (id, value) => element(id, uint(value));
  const string = (id, value) => element(id, text.encode(value));
  function decimal(id, value) {
    const bytes = new Uint8Array(8);
    new DataView(bytes.buffer).setFloat64(0, value);
    return element(id, bytes);
  }
  function blockHeader(track, time, flags = 0) {
    const bytes = new Uint8Array(4);
    bytes[0] = 0x80 | track;
    new DataView(bytes.buffer).setInt16(1, time);
    bytes[3] = flags;
    return bytes;
  }
  function packet(chunk) {
    const data = new Uint8Array(chunk.byteLength);
    chunk.copyTo(data);
    return { time: Math.round(chunk.timestamp / 1000), key: chunk.type === 'key', data };
  }
  function webm(video, alpha, audio, duration) {
    const header = element(0x1a45dfa3,
      number(0x4286, 1), number(0x42f7, 1), number(0x42f2, 4), number(0x42f3, 8),
      string(0x4282, 'webm'), number(0x4287, 4), number(0x4285, 2));
    const info = element(0x1549a966, number(0x2ad7b1, 1000000), decimal(0x4489, duration),
      string(0x4d80, 'Stremero'), string(0x5741, 'Stremero'));
    const tracks = [element(0xae, number(0xd7, 1), number(0x73c5, 1), number(0x83, 1),
      string(0x86, 'V_VP9'), number(0x23e383, Math.round(1e9 / fps)),
      element(0xe0, number(0xb0, width), number(0xba, height), number(0x53c0, 1)))];
    if (audio) {
      const delay = new DataView(audio.description.buffer, audio.description.byteOffset).getUint16(10, true);
      tracks.push(element(0xae, number(0xd7, 2), number(0x73c5, 2), number(0x83, 2), string(0x86, 'A_OPUS'),
        element(0x63a2, audio.description), number(0x56aa, Math.round(delay * 1e9 / 48000)),
        number(0x56bb, 80000000), element(0xe1, decimal(0xb5, 48000), number(0x9f, audio.channels))));
    }
    const blocks = video.map((frame, i) => {
      const alphaFrame = alpha.get(frame.time);
      if (!alphaFrame) throw new Error('The encoder missed a transparency frame.');
      const addition = element(0x75a1, element(0xa6, number(0xee, 1), element(0xa5, alphaFrame.data)));
      const parts = [element(0xa1, blockHeader(1, frame.time), frame.data), addition];
      if (!frame.key) {
        const delta = video[i - 1].time - frame.time;
        parts.push(element(0xfb, Uint8Array.of(delta & 255)));
      }
      return { time: frame.time, data: element(0xa0, ...parts) };
    });
    if (audio) for (const frame of audio.frames) {
      blocks.push({ time: frame.time, data: element(0xa3, blockHeader(2, frame.time, 0x80), frame.data) });
    }
    blocks.sort((a, b) => a.time - b.time);
    const cluster = element(0x1f43b675, number(0xe7, 0), ...blocks.map(block => block.data));
    return new Blob([header, element(0x18538067, info, element(0x1654ae6b, ...tracks), cluster)], { type: 'video/webm' });
  }
  async function encodeAudio(track, duration) {
    const context = new OfflineAudioContext(2, 48000, 48000);
    const response = await fetch(track.src);
    const source = await context.decodeAudioData(await response.arrayBuffer());
    const channels = Math.min(source.numberOfChannels, 2);
    const frames = [];
    let description, failure;
    const encoder = new AudioEncoder({
      output(chunk, metadata) {
        if (metadata?.decoderConfig?.description) description = new Uint8Array(metadata.decoderConfig.description);
        frames.push(packet(chunk));
      },
      error(error) { failure = error; },
    });
    try {
      encoder.configure({ codec: 'opus', sampleRate: 48000, numberOfChannels: channels, bitrate: 128000 });
      for (let start = 0; start < duration * 48; start += 960) {
        const data = new Float32Array(960 * channels);
        for (let ch = 0; ch < channels; ch++) {
          const samples = source.getChannelData(ch);
          for (let i = 0; i < 960 && start + i < samples.length; i++) data[ch * 960 + i] = samples[start + i] * track.volume;
        }
        const frame = new AudioData({ format: 'f32-planar', sampleRate: 48000,
          numberOfFrames: 960, numberOfChannels: channels, timestamp: Math.round(start / .048), data });
        encoder.encode(frame);
        frame.close();
      }
      await encoder.flush();
      if (failure) throw failure;
      if (!description || description.length < 19 || !frames.length) throw new Error('The browser could not encode transition audio.');
      const offset = Math.min(0, frames[0].time);
      for (const frame of frames) frame.time -= offset;
      return { channels, description, frames };
    } finally {
      if (encoder.state !== 'closed') encoder.close();
    }
  }
  async function render({ file, duration, cut, muted, signal, progress }) {
    if (!supported() || !(await VideoEncoder.isConfigSupported(videoConfig)).supported) {
      throw new Error('VP9 WebM export is unavailable in this browser. Try Chrome or Edge.');
    }
    const iframe = document.createElement('iframe');
    iframe.className = 'transition-export-frame';
    iframe.setAttribute('aria-hidden', 'true');
    iframe.tabIndex = -1;
    let colourEncoder, maskEncoder, failure;
    const video = [], alpha = new Map();
    const lastFrame = Math.ceil(duration * fps / 1000);
    const cutFrame = Math.floor(cut * fps / 1000);
    const abortIfNeeded = () => {
      if (signal.aborted) throw new DOMException('Export cancelled.', 'AbortError');
      if (failure) throw failure;
    };
    try {
      await new Promise((resolve, reject) => {
        iframe.addEventListener('load', resolve, { once: true });
        iframe.addEventListener('error', reject, { once: true });
        iframe.src = file + '?autoplay=0&mute=1';
        document.body.append(iframe);
      });
      const doc = iframe.contentDocument;
      const wipe = doc.getElementById('wipe');
      const api = iframe.contentWindow.stremeroTransition || iframe.contentWindow.batTransition;
      if (!wipe || !api) throw new Error('The transition could not load.');
      const canvas = document.createElement('canvas');
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext('2d', { willReadFrequently: true });
      const pixels = width * height;
      const mask = new Uint8Array(pixels * 1.5);
      mask.fill(128, pixels);
      colourEncoder = new VideoEncoder({ output: chunk => video.push(packet(chunk)), error(error) { failure = error; } });
      maskEncoder = new VideoEncoder({ output: chunk => {
        const frame = packet(chunk);
        alpha.set(frame.time, frame);
      }, error(error) { failure = error; } });
      colourEncoder.configure(videoConfig);
      maskEncoder.configure({ ...videoConfig, bitrate: 6000000 });
      const videoDuration = (lastFrame + 1) * 1000 / fps;
      for (let i = 0; i <= lastFrame; i++) {
        abortIfNeeded();
        const ms = i === cutFrame ? cut : i * 1000 / fps;
        api.render(ms);
        ctx.clearRect(0, 0, width, height);
        ctx.drawImage(wipe, 0, 0, width, height);
        const rgba = ctx.getImageData(0, 0, width, height).data;
        for (let j = 0; j < pixels; j++) mask[j] = rgba[j * 4 + 3];
        const timestamp = Math.round(i * 1000000 / fps);
        const opts = { keyFrame: i % 30 === 0 || i === cutFrame || i === lastFrame };
        const colour = new VideoFrame(canvas, { timestamp, alpha: 'discard' });
        const alphaFrame = new VideoFrame(mask, { format: 'I420', codedWidth: width, codedHeight: height,
          timestamp, colorSpace: { fullRange: true, matrix: 'bt709', primaries: 'bt709', transfer: 'bt709' } });
        try {
          colourEncoder.encode(colour, opts);
          maskEncoder.encode(alphaFrame, opts);
        } finally {
          colour.close();
          alphaFrame.close();
        }
        if (i % 8 === 0) {
          await Promise.all([colourEncoder.flush(), maskEncoder.flush()]);
          progress(i / (lastFrame + 1));
          await new Promise(resolve => setTimeout(resolve, 0));
        }
      }
      await Promise.all([colourEncoder.flush(), maskEncoder.flush()]);
      abortIfNeeded();
      if (video.length !== lastFrame + 1 || alpha.size !== video.length) throw new Error('The browser missed video frames. Try exporting again.');
      const audio = muted ? null : await encodeAudio(doc.querySelector('audio'), videoDuration);
      abortIfNeeded();
      progress(1);
      return webm(video, alpha, audio, videoDuration);
    } finally {
      for (const encoder of [colourEncoder, maskEncoder]) if (encoder && encoder.state !== 'closed') encoder.close();
      iframe.remove();
    }
  }
  function supported() { return !!(window.VideoEncoder && window.VideoFrame && window.AudioEncoder && window.AudioData); }
  window.StremeroTransitionExport = { render, supported };
})();
