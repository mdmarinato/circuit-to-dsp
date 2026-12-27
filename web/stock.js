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

  async function request(path, body) {
    const response = await fetch(mount + path, {method:'POST', body});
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
  file.onchange = () => {
    const [source] = file.files;
    file.value = '';
    if (!source) return;
    run('Reading list…', async () => {
      const photo = ['image/jpeg','image/png'].includes(source.type);
      if (!photo && !/\.(csv|txt)$/i.test(source.name)) throw Error('Choose TXT, CSV, JPEG or PNG.');
      if (source.size > (photo ? 10485760 : 65536)) throw Error('Use text up to 64 KB or a photo up to 10 MB.');
      const draft = photo ? (await request('/stock-photo', source)).draft : await source.text();
      const rows = draft.trim().replace(/^type,value,qty\r?\n/i, '');
      list.value = [list.value.trim(), rows].filter(Boolean).join('\n');
      reset('Review the appended rows, especially units and quantities. Repeated entries add up.');
    });
  };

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
  reset();
})();
