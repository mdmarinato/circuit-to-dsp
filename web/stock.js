// Inventory drafts live only in this tab. OCR never triggers a comparison.
(() => {
  if (!hostedStudio) return;
  const dialog = $('#stock-dialog'), list = $('#stock-list'), status = $('#stock-status');
  const file = $('#stock-file'), results = $('#stock-results'), example = $('#stock-example');
  const compare = $('#stock-compare'), save = $('#stock-save');
  $('#stock-open').hidden = false;
  $('#stock-open').onclick = () => dialog.showModal();
  $('#stock-close').onclick = () => dialog.close();

  function reset(message = '') {
    results.replaceChildren();
    status.textContent = message;
    example.disabled = Boolean(list.value.trim());
    save.disabled = compare.disabled = !example.disabled;
  }
  list.oninput = () => reset();
  example.onclick = () => {
    list.value = 'R 10k 2\nC 100n 1\nR 300 1\nL 100mH 1';
    reset('Example inventory. Edit the quantities or compare now.');
  };
  save.onclick = () => {
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([list.value], {type:'text/plain'}));
    link.download = 'parts.txt';
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  };

  async function request(path, body, headers) {
    const response = await fetch(mount + path, {method:'POST', body, headers});
    if (!response.ok) throw Error(await response.text());
    return response.json();
  }
  async function run(message, task) {
    reset(message);
    list.readOnly = file.disabled = compare.disabled = example.disabled = true;
    try {
      await task();
    } catch (error) {
      reset(error.message);
    } finally {
      list.readOnly = file.disabled = false;
      example.disabled = Boolean(list.value.trim());
      save.disabled = compare.disabled = !example.disabled;
    }
  }
  const imports = $('#stock-imports');
  $('#stock-clear').onclick = () => {
    if (list.readOnly) return;
    list.value = '';
    imports.replaceChildren();
    reset();
  };
  window.openStockCSV = source => {
    if (!dialog.open) dialog.showModal();
    return appendFile(source);
  };
  file.onchange = () => {
    const [source] = file.files;
    file.value = '';
    if (source) appendFile(source);
  };
  function appendFile(source) {
    if (list.readOnly) return;
    return run('Reading list…', async () => {
      const photo = ['image/jpeg','image/png'].includes(source.type);
      if (!photo && !/\.(csv|txt)$/i.test(source.name)) throw Error('Choose TXT, CSV, JPEG or PNG.');
      if (source.size > (photo ? 10485760 : 65536)) throw Error('Use text up to 64 KB or a photo up to 10 MB.');
      const draft = photo ? (await request('/stock-photo', source)).draft : await source.text();
      const rows = draft.trim().replace(/^type,value,qty\r?\n/i, '');
      const combined = [list.value.trim(), rows].filter(Boolean).join('\n');
      if (!rows || new Blob([combined]).size > 65536) throw Error('Use a nonempty list up to 64 KB in total.');
      if (/\.csv$/i.test(source.name)) {
        const entries = rows.split(/\r?\n/).filter(row => row.trim()).map(row => row.split(',').map(s => s.trim()));
        if (entries.length && entries.every(([kind,value,qty,...rest]) =>
          !rest.length && /^(R|VR|C|L|IC|D)$/i.test(kind) && value && /^[1-9][0-9]{0,5}$/.test(qty))) {
          const count = entries.reduce((sum, entry) => sum + Number(entry[2]), 0);
          const card = add(imports, 'details', '');
          card.open = true;
          add(card, 'summary', source.name + ' · ' + count + ' parts at import');
          const table = add(card, 'table', '');
          const header = table.insertRow();
          for (const name of ['Type','Value','Qty']) add(header, 'th', name);
          for (const fields of entries) {
            const tr = table.insertRow();
            for (const field of fields) add(tr, 'td', field);
          }
        } else add(imports, 'p', source.name + ' · Check the imported rows below.');
      } else add(imports, 'p', source.name);
      list.value = combined;
      reset('Review the appended rows, especially units and quantities. Repeated entries add up.');
    });
  }

  function add(parent, tag, text) {
    const node = document.createElement(tag);
    node.textContent = text;
    parent.append(node);
    return node;
  }
  compare.onclick = () => run('Checking the circuit library…', async () => {
    const rows = await request('/stock', list.value);
    let previous = '';
    for (const row of rows) {
      const item = library.find(entry => entry.id === row.id);
      if (!item) continue;
      const group = !row.parts.length ? 'No inventory data' : row.note ? 'Partial models'
        : row.missing ? 'Missing parts' : 'All modeled parts in stock';
      if (group !== previous) add(results, 'h3', group);
      previous = group;
      const card = add(results, 'article', '');
      add(card, 'h4', item.name + ' · ' + item.category);
      if (row.note) add(card, 'p', row.note);
      if (row.parts.length) {
        add(card, 'p', row.parts.map(p => p.name + ' × ' + p.need).join(' · '));
        const short = row.parts.filter(p => p.short).map(p => p.name + ' × ' + p.short);
        if (short.length) add(card, 'strong', 'Need ' + short.join(' · '));
      }
      add(add(card, 'p', ''), 'button', item.mode === 'simulation' ? 'Open simulation' : 'Open reference').onclick = () => {
        dialog.close();
        $('#library').close();
        openEntry(item);
      };
    }
    const matches = rows.filter(row => !row.note && !row.missing).length;
    status.textContent = matches + ' complete model matches · ' + rows.length + ' library entries';
  });
  const mode = $('#part-mode'), input = $('#part-file'), canvas = $('#part-image');
  const preview = $('#part-preview'), message = $('#part-message'), choices = $('#part-choices');
  const ctx = canvas.getContext('2d');
  let original, start, snapshot, revision = 0;

  function clearReadings(text = '') {
    revision++;
    choices.replaceChildren();
    message.textContent = text;
    $('#part-read').disabled = false;
  }
  function display(source, rotate = false) {
    clearReadings();
    canvas.width = rotate ? source.height : source.width;
    canvas.height = rotate ? source.width : source.height;
    if (rotate) {
      ctx.translate(canvas.width, 0);
      ctx.rotate(Math.PI / 2);
    }
    ctx.drawImage(source, 0, 0);
    ctx.resetTransform();
    preview.hidden = false;
  }
  input.onchange = async () => {
    const [photo] = input.files;
    input.value = '';
    if (!photo) return;
    clearReadings();
    preview.hidden = true;
    original?.close();
    original = null;
    const current = revision;
    try {
      if (!['image/jpeg','image/png'].includes(photo.type) || photo.size > 10485760)
        throw Error('Choose a JPEG or PNG up to 10 MB.');
      const bitmap = await createImageBitmap(photo);
      if (current !== revision) return bitmap.close();
      if (bitmap.width * bitmap.height > 16000000) {
        bitmap.close();
        throw Error('Use a photo up to 16 megapixels.');
      }
      original = bitmap;
      display(original);
    } catch (error) {
      if (current === revision) clearReadings(error.message);
    }
  };
  mode.onchange = () => clearReadings();
  $('#part-reset').onclick = () => display(original);
  $('#part-rotate').onclick = () => {
    const copy = document.createElement('canvas');
    copy.width = canvas.width;
    copy.height = canvas.height;
    copy.getContext('2d').drawImage(canvas, 0, 0);
    display(copy, true);
  };
  function point(event) {
    const box = canvas.getBoundingClientRect();
    return [Math.round(canvas.width * Math.min(1, Math.max(0, (event.clientX-box.left)/box.width))),
      Math.round(canvas.height * Math.min(1, Math.max(0, (event.clientY-box.top)/box.height)))];
  }
  function selection(event) {
    const [x,y] = point(event);
    return [Math.min(x,start[0]), Math.min(y,start[1]), Math.abs(x-start[0]), Math.abs(y-start[1])];
  }
  canvas.onpointerdown = event => {
    if (!event.isPrimary) return;
    canvas.setPointerCapture(event.pointerId);
    start = point(event);
    snapshot = ctx.getImageData(0, 0, canvas.width, canvas.height);
  };
  canvas.onpointermove = event => {
    if (!start || !event.isPrimary) return;
    ctx.putImageData(snapshot, 0, 0);
    ctx.strokeStyle = '#00e7ac';
    ctx.lineWidth = 2 * canvas.width / canvas.clientWidth;
    ctx.strokeRect(...selection(event));
  };
  canvas.onpointerup = canvas.onpointercancel = event => {
    if (!start || !event.isPrimary) return;
    const [x,y,w,h] = selection(event);
    if (event.type === 'pointerup' && w >= 24 && h >= 16) {
      clearReadings();
      canvas.width = w;
      canvas.height = h;
      ctx.putImageData(snapshot, -x, -y);
    } else ctx.putImageData(snapshot, 0, 0);
    start = snapshot = null;
  };
  $('#part-read').onclick = async () => {
    clearReadings('Reading the selected area…');
    const current = revision, type = mode.value;
    $('#part-read').disabled = true;
    try {
      const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
      if (revision !== current) return;
      if (!blob || blob.size > 10485760) throw Error('Crop closer and try again.');
      const rows = await request('/stock-part', blob, {'X-Part-Type':type});
      if (revision !== current) return;
      message.textContent = rows.length ? 'Check the marking and direction. Choose one reading to append one part.'
        : 'No clear reading. Adjust the crop, check the selected type or enter the value manually.';
      for (const row of rows) {
        const line = [row.kind, row.value, 1].join(' ');
        add(choices, 'p', row.evidence);
        add(choices, 'button', 'Use reading · ' + line).onclick = () => {
          if (list.readOnly || revision !== current) return;
          list.value = [list.value.trim(), line].filter(Boolean).join('\n');
          reset();
          clearReadings('Added one part. Check the editable list below.');
          list.focus();
          list.setSelectionRange(list.value.length, list.value.length);
        };
      }
    } catch (error) {
      if (revision === current) clearReadings(error.message);
    } finally {
      if (revision === current) $('#part-read').disabled = false;
    }
  };
  reset();
})();
