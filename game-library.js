const fs = require('node:fs');
const path = require('node:path');
const { randomUUID } = require('node:crypto');

function githubRepository(value) {
  const url = new URL(value);
  if (url.protocol !== 'https:' || url.hostname !== 'github.com' || url.port || url.username || url.password ||
      !/^\/[\w.-]+\/[\w.-]+\/?$/.test(url.pathname)) {
    throw new Error('Enter a GitHub repository URL: https://github.com/owner/repository');
  }
  return `https://github.com${url.pathname.replace(/\/$/, '').replace(/\.git$/, '')}`;
}

function existingFile(value, executable = false) {
  if (typeof value !== 'string' || !path.isAbsolute(value)) {
    throw new Error('Choose an existing file.');
  }
  try {
    if (!fs.statSync(value).isFile()) {
      throw new Error('Choose an existing file.');
    }
  } catch (error) {
    if (error.code === 'ENOENT') {
      throw new Error(`File not found: ${value}. Please choose an existing file.`);
    }
    throw error;
  }
  if (executable && path.extname(value).toLowerCase() !== '.exe') {
    throw new Error('Choose a Windows .exe executable.');
  }
  return value;
}

function argumentsList(value) {
  if (typeof value !== 'string' || value.length > 16000) throw new Error('Invalid arguments.');
  return value.split(/\r?\n/).filter(line => line.length > 0);
}

class GameLibrary {
  constructor(file) { this.file = file; }
  read() {
    try {
      const data = JSON.parse(fs.readFileSync(this.file, 'utf8'));
      if (!Array.isArray(data.games) || !Array.isArray(data.clients)) throw new Error('Invalid library format.');
      return data;
    } catch (error) {
      if (error.code === 'ENOENT') return { games: [], clients: [] };
      throw new Error(`Could not read your library: ${error.message}`);
    }
  }
  write(data) {
    fs.mkdirSync(path.dirname(this.file), { recursive: true });
    fs.writeFileSync(`${this.file}.tmp`, JSON.stringify(data, null, 2));
    fs.renameSync(`${this.file}.tmp`, this.file);
    return data;
  }
  save(kind, input) {
    if (!['games', 'clients'].includes(kind)) throw new Error('Invalid library item.');
    if (!input || typeof input.name !== 'string' || !input.name.trim() || input.name.length > 120) throw new Error('Enter a name (up to 120 characters).');
    const data = this.read();
    if (input.id && !data[kind].some(item => item.id === input.id)) throw new Error('Item no longer exists.');
    const item = { id: input.id || randomUUID(), name: input.name.trim(), path: existingFile(input.path, kind === 'clients'), arguments: argumentsList(input.arguments || '') };
    if (kind === 'clients') {
      item.github = githubRepository(input.github);
      if (!item.arguments.some(arg => arg.includes('{game}'))) throw new Error('Client arguments must include {game}.');
    } else {
      item.clientId = input.clientId || '';
      if (item.clientId && !data.clients.some(client => client.id === item.clientId)) throw new Error('Choose an available client.');
      if (!item.clientId) existingFile(item.path, true);
    }
    const index = data[kind].findIndex(entry => entry.id === item.id);
    if (index < 0) data[kind].push(item); else data[kind][index] = item;
    return this.write(data);
  }
  remove(kind, id) {
    if (!['games', 'clients'].includes(kind)) throw new Error('Invalid library item.');
    const data = this.read();
    if (kind === 'clients' && data.games.some(game => game.clientId === id)) throw new Error('Change the games using this client before removing it.');
    data[kind] = data[kind].filter(item => item.id !== id);
    return this.write(data);
  }
  launchSpec(id) {
    const data = this.read();
    const game = data.games.find(item => item.id === id);
    if (!game) throw new Error('Game no longer exists.');
    existingFile(game.path);
    const client = game.clientId ? data.clients.find(item => item.id === game.clientId) : null;
    if (game.clientId && !client) throw new Error('The selected client is missing.');
    const executable = existingFile(client ? client.path : game.path, true);
    const args = client ? client.arguments.map(arg => arg.replaceAll('{game}', game.path).replaceAll('{gameDir}', path.dirname(game.path))).concat(game.arguments) : game.arguments;
    return { executable, args, cwd: path.dirname(executable) };
  }
}

module.exports = { GameLibrary, githubRepository };
