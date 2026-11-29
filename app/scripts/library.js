const api = window.gameLibrary;
const byId = id => document.getElementById(id);
const dialog = byId('library-dialog');
let state = { games: [], clients: [] };
let editing = { kind: 'games', id: null, executable: true };

async function request(promise) {
  const result = await promise;
  if (!result.success) throw new Error(result.error);
  return result.data;
}
function button(text, action) {
  const node = document.createElement('button');
  node.textContent = text;
  node.type = 'button';
  node.onclick = async () => {
    node.disabled = true;
    try { await action(); } catch (error) { byId('library-status').textContent = error.message; }
    finally { node.disabled = false; }
  };
  return node;
}
function render() {
  for (const kind of ['games', 'clients']) {
    const container = byId(`library-${kind}`);
    container.replaceChildren();
    if (!state[kind].length) {
      const empty = document.createElement('p');
      empty.textContent = kind === 'games' ? 'Your library is empty. Add a game to get started.' : 'No custom clients added yet.';
      container.append(empty);
    }
    for (const item of state[kind]) {
      const card = document.createElement('article');
      card.className = 'library-card';
      const title = document.createElement('h3');
      title.textContent = item.name;
      const detail = document.createElement('p');
      detail.textContent = kind === 'games' ? (state.clients.find(client => client.id === item.clientId)?.name || 'Direct launch') : item.github;
      const location = document.createElement('p');
      location.className = 'library-location';
      location.textContent = item.path;
      const actions = document.createElement('div');
      actions.className = 'library-toolbar';
      if (kind === 'games') actions.append(button('Play', async () => {
        await request(api.launch(item.id));
        byId('library-status').textContent = `Launch request sent for ${item.name}.`;
      }));
      else actions.append(button('Releases', () => request(api.openGitHub(item.github))));
      actions.append(button('Edit', () => openEditor(kind, item, kind === 'clients' || !item.clientId)));
      actions.append(button('Remove', async () => {
        if (!window.confirm(`Remove ${item.name} from the launcher? Files will stay on disk.`)) return;
        state = await request(api.remove(kind, item.id));
        render();
      }));
      card.append(title, detail, location, actions);
      container.append(card);
    }
  }
}
function openEditor(kind, item = {}, executable = false) {
  editing = { kind, id: item.id, executable };
  byId('library-form').reset();
  byId('library-error').textContent = '';
  byId('library-dialog-title').textContent = `${item.id ? 'Edit' : 'Add'} ${kind === 'clients' ? 'GitHub client' : executable ? 'installed game' : 'game file'}`;
  byId('library-name').value = item.name || '';
  byId('library-path').value = item.path || '';
  byId('library-github').value = item.github || '';
  byId('library-github').required = kind === 'clients';
  byId('client-fields').hidden = kind !== 'clients';
  byId('client-choice').hidden = kind === 'clients';
  byId('library-arguments').value = item.arguments?.join('\n') ?? (kind === 'clients' ? '{game}' : '');
  byId('argument-help').textContent = kind === 'clients'
    ? 'Use the client’s documented arguments, one per line. Include {game} for the game file; {gameDir} inserts its folder. Do not add quotes around paths.'
    : 'Optional extra arguments, one per line. These are appended after the client arguments. Direct launch requires a .exe file.';
  const select = byId('library-client');
  select.replaceChildren(new Option('Direct launch (.exe only)', ''));
  for (const client of state.clients) select.add(new Option(client.name, client.id));
  select.value = item.clientId || (!executable && kind === 'games' ? (state.clients[0]?.id || '') : '');
  dialog.showModal();
  byId('library-name').focus();
}
byId('add-installed').onclick = () => openEditor('games', {}, true);
byId('add-file').onclick = () => openEditor('games');
byId('add-client').onclick = () => openEditor('clients', {}, true);
byId('library-cancel').onclick = () => dialog.close();
byId('library-browse').onclick = async () => {
  try {
    const selected = await request(api.browse(editing.executable));
    if (selected) {
      byId('library-path').value = selected;
      if (!byId('library-name').value) byId('library-name').value = selected.split(/[\\/]/).pop().replace(/\.[^.]+$/, '');
    }
  } catch (error) { byId('library-error').textContent = error.message; }
};
byId('client-releases').onclick = async () => {
  try { await request(api.openGitHub(byId('library-github').value)); }
  catch (error) { byId('library-error').textContent = error.message; }
};
byId('library-form').onsubmit = async event => {
  event.preventDefault();
  const submit = event.submitter;
  submit.disabled = true;
  try {
    state = await request(api.save(editing.kind, {
      id: editing.id, name: byId('library-name').value, path: byId('library-path').value,
      github: byId('library-github').value, clientId: byId('library-client').value,
      arguments: byId('library-arguments').value
    }));
    render();
    dialog.close();
    byId('library-status').textContent = 'Library saved.';
  } catch (error) { byId('library-error').textContent = error.message; }
  finally { submit.disabled = false; }
};
request(api.list()).then(data => { state = data; render(); }).catch(error => {
  byId('library-status').textContent = error.message;
});
