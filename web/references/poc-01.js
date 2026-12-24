/* Local-only BMC011 bench. Reuse Studio's model, including sample timing. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  if (location.protocol === 'file:') $('studio-link').href = '../circuit-studio.html';
  const rate = 48000, maxFrames = rate * 10, maxBytes = maxFrames * 2 + 4096;
  const model = liveModels.module;
  const values = model.controls.map(control => control[5]);
  let input, prepared, selected = '', context, playing, revision = 0, reading = 0, pending = false, loading = false;

  function readPcm(buffer) {
    const view = new DataView(buffer);
    const fail = () => { throw Error('Choose an intact mono PCM16 WAV at 48 kHz, up to 10 seconds.'); };
    const tag = (at, value) => view.getUint32(at) === value;
    if (view.byteLength < 44 || !tag(0, 0x52494646) || !tag(8, 0x57415645) ||
        view.getUint32(4, true) !== view.byteLength - 8) fail();
    let fmt, data;
    for (let p = 12; p < view.byteLength;) {
      if (p + 8 > view.byteLength) fail();
      const n = view.getUint32(p + 4, true), start = p + 8, end = start + n;
      if (end + (n % 2) > view.byteLength) fail();
      if (tag(p, 0x666d7420)) {
        if (fmt || n < 16 || view.getUint16(start, true) !== 1 ||
            view.getUint16(start + 2, true) !== 1 || view.getUint32(start + 4, true) !== rate ||
            view.getUint32(start + 8, true) !== rate * 2 || view.getUint16(start + 12, true) !== 2 ||
            view.getUint16(start + 14, true) !== 16) fail();
        fmt = true;
      } else if (tag(p, 0x64617461)) {
        if (data || n < 2 || n % 2 || n / 2 > maxFrames) fail();
        data = [start, n / 2];
      }
      p = end + n % 2;
    }
    if (!fmt || !data) fail();
    const samples = new Float32Array(data[1]);
    for (let i = 0; i < samples.length; i++) samples[i] = 3 * view.getInt16(data[0] + i * 2, true) / 32768;
    return samples;
  }

  const probeIndex = () => Number($('probe').value);
  const isAudioProbe = () => [0, 4].includes(probeIndex());
  const status = message => { $('status').textContent = message; };
  function sync() {
    $('play').disabled = !input || !isAudioProbe() || loading || pending || Boolean(playing);
    $('stop').disabled = !pending && !playing;
  }
  function halt() {
    revision++;
    pending = false;
    if (playing) { playing.source.onended = null; playing.source.stop(); playing.disconnect(); playing = undefined; }
    sync();
  }
  function render(limit) {
    const out = new Float32Array(Math.min(limit, input.length)), state = model.init(), probe = probeIndex();
    for (let i = 0; i < out.length; i++) out[i] = model.sample(state, input[i], values, probe);
    return out;
  }
  function preview() {
    prepared = undefined;
    if (!input) return;
    const points = render(rate / 2);
    let min = Infinity, max = -Infinity, sum = 0;
    for (const v of points) { min = Math.min(min, v); max = Math.max(max, v); sum += v; }
    const ns = Math.min(600, points.length), path = [];
    for (let i = 0; i < ns; i++) {
      const pos = Math.floor(i * points.length / ns), end = Math.floor((i + 1) * points.length / ns);
      const x = (pos / (rate / 2 - 1) * 599).toFixed(1);
      let lo = points[pos], hi = points[pos];
      for (let j = pos + 1; j < end; j++) { lo = Math.min(lo, points[j]); hi = Math.max(hi, points[j]); }
      path.push('M' + x + ' ' + (65 - hi * (60 / 11)).toFixed(2) + 'v' +
        Math.max(.5, (hi - lo) * (60 / 11)).toFixed(2));
    }
    $('trace').setAttribute('d', path.join(' '));
    $('measurement').textContent = model.probes[probeIndex()] + ' · first ' +
      (points.length / rate).toFixed(3) + ' s · min ' + min.toFixed(2) + ' V · max ' +
      max.toFixed(2) + ' V · mean ' + (sum / points.length).toFixed(2) + ' V';
  }
  function ready() {
    status(loading ? 'Reading WAV locally…' : selected ? selected + (isAudioProbe() ? ' · ready to listen.' : ' · visual probe only.') :
      'No file selected. Playback always starts from the beginning.');
  }
  function update() { halt(); preview(); ready(); }

  for (const [i, [name, units, min, max, step, value]] of model.controls.entries()) {
    const letter = 'abc'[i], container = document.createElement('div');
    container.className = 'pot';
    container.innerHTML = '<label for="pot-' + letter + '">' + name + '</label>' +
      '<div class="dial"><span class="dial-face" aria-hidden="true"></span>' +
      '<input id="pot-' + letter + '" type="range" aria-describedby="rate-' + letter + '"><span class="dial-capture" aria-hidden="true"></span></div>' +
      '<output for="pot-' + letter + '"></output><small id="rate-' + letter + '"></small>';
    const control = container.querySelector('input');
    Object.assign(control, {min, max, step, value});
    function refresh() {
      const label = control.value + ' ' + units;
      container.querySelector('.dial').style.setProperty('--turn', (270 * (control.value - min) / (max - min) - 135) + 'deg');
      control.setAttribute('aria-valuetext', label);
      container.querySelector('output').value = label;
      const hz = liveKernels.Bmc011_wave_animator_lfo_rate(Number(control.value) * 1000);
      container.querySelector('small').textContent = hz.toFixed(2) + ' Hz nominal';
    }
    // The native range remains the only control. The dial adds relative mouse/touch
    // scrubbing without snapping when a musician grabs it at its current setting.
    let drag;
    const surface = container.querySelector('.dial-capture');
    surface.addEventListener('pointerdown', event => {
      if (event.button !== 0 || drag || matchMedia('(forced-colors: active)').matches) return;
      event.preventDefault();
      control.focus({preventScroll:true});
      surface.setPointerCapture(event.pointerId);
      drag = {id:event.pointerId, x:event.clientX, y:event.clientY, value:Number(control.value)};
    });
    function setDial(value) {
      const old = control.value;
      control.value = Math.round((value - min) / step) * step + min;
      if (control.value !== old) control.dispatchEvent(new Event('input', {bubbles:true}));
    }
    surface.addEventListener('pointermove', event => {
      if (drag?.id !== event.pointerId) return;
      const dx = event.clientX - drag.x, dy = drag.y - event.clientY;
      if (!drag.moved && Math.hypot(dx, dy) < 5) return;
      drag.moved = true;
      setDial(drag.value + (dx + dy) * (max - min) / 180);
    });
    function release(event) {
      if (drag?.id !== event.pointerId) return;
      if (event.type === 'pointerup' && !drag.moved) {
        const rect = surface.getBoundingClientRect(), radius = rect.width / 2;
        const x = event.clientX - rect.left - radius, y = event.clientY - rect.top - rect.height / 2;
        const turn = Math.atan2(x, -y) * 180 / Math.PI;
        // Centre taps only focus; the unmarked bottom sector is not a setting.
        if (Math.hypot(x, y) >= radius*.45 && Math.hypot(x, y) <= radius && Math.abs(turn) <= 135) {
          setDial(min + (turn + 135) / 270 * (max - min));
        }
      }
      drag = undefined;
    }
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) surface.addEventListener(type, release);
    control.addEventListener('input', () => { values[i] = Number(control.value); refresh(); update(); });
    refresh();
    $('pots').append(container);
  }
  model.probes.forEach((name, i) => $('probe').add(new Option(name, i)));
  $('probe').addEventListener('change', update);
  $('source-file').addEventListener('change', async event => {
    const file = event.target.files[0];
    if (!file) return;
    halt();
    const request = ++reading;
    loading = true; sync(); ready();
    event.target.value = '';
    try {
      if (file.size > maxBytes) throw Error('WAV exceeds the 10-second size limit.');
      const samples = readPcm(await file.arrayBuffer());
      if (reading !== request) return;
      loading = false;
      input = samples;
      selected = file.name;
      update();
    } catch (error) {
      if (reading !== request) return;
      loading = false; sync();
      status(error.message + (selected ? ' Kept ' + selected + '.' : ''));
    }
  });
  $('play').addEventListener('click', async () => {
    if (!input || !isAudioProbe() || loading || pending || playing) return;
    const request = ++revision;
    pending = true; sync();
    try {
      const Audio = window.AudioContext || window.webkitAudioContext;
      if (!Audio) throw Error('Audio playback is unavailable in this browser.');
      context ||= new Audio();
      if (context.state !== 'running') await context.resume();
      if (revision !== request) return;
      const samples = prepared ||= render(input.length);
      const buffer = context.createBuffer(1, samples.length, rate);
      const channel = buffer.getChannelData(0);
      for (let i = 0; i < samples.length; i++) channel[i] = samples[i] / 11;
      const source = context.createBufferSource(), dc = context.createBiquadFilter(), quiet = context.createGain();
      source.buffer = buffer;
      dc.type = 'highpass'; dc.frequency.value = 20; dc.Q.value = 0;
      quiet.gain.value = 0.12;
      source.connect(dc).connect(quiet).connect(context.destination);
      const disconnect = () => { source.disconnect(); dc.disconnect(); quiet.disconnect(); };
      source.onended = () => { disconnect(); if (playing?.source === source) { playing = undefined; sync(); ready(); } };
      source.start();
      playing = {source, disconnect};
      pending = false; sync();
      status('Listening to ' + model.probes[probeIndex()] + ' · ' + selected);
    } catch (error) {
      if (revision !== request) return;
      halt(); status(error.message + ' Try Listen again.');
    }
  });
  $('stop').addEventListener('click', () => { halt(); ready(); });
  window.addEventListener('pagehide', halt);
})();
