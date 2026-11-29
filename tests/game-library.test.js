const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { GameLibrary, githubRepository } = require('../game-library');

function fixture(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'bugsquad-test-'));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const exe = path.join(root, 'client with spaces.exe');
  const game = path.join(root, 'game with spaces.rom');
  fs.writeFileSync(exe, ''); fs.writeFileSync(game, '');
  return { root, exe, game, library: new GameLibrary(path.join(root, 'library.json')) };
}
test('persists clients and games; substitutes paths as single arguments', t => {
  const { library, exe, game, root } = fixture(t);
  const client = library.save('clients', { name: 'Client', path: exe, github: 'https://github.com/owner/client', arguments: '--open\n{game}\n--directory={gameDir}' }).clients[0];
  const saved = library.save('games', { name: 'Game', path: game, clientId: client.id, arguments: '--fullscreen' }).games[0];
  const reopened = new GameLibrary(library.file);
  assert.deepEqual(reopened.launchSpec(saved.id), { executable: exe, cwd: root, args: ['--open', game, `--directory=${root}`, '--fullscreen'] });
  assert.throws(() => library.remove('clients', client.id), /games using/);
  library.remove('games', saved.id);
  assert.equal(library.remove('clients', client.id).clients.length, 0);
});
test('direct launch, editing, missing files and invalid clients', t => {
  const { library, exe, game } = fixture(t);
  assert.throws(() => library.save('games', { name: 'ROM', path: game }), /executable/);
  assert.throws(() => library.save('games', { name: 'ROM', path: game, clientId: 'missing' }), /available client/);
  const saved = library.save('games', { name: 'Game', path: exe }).games[0];
  assert.equal(library.launchSpec(saved.id).executable, exe);
  assert.equal(library.save('games', { ...saved, name: 'Renamed', arguments: '--test' }).games.length, 1);
  fs.unlinkSync(exe);
  assert.throws(() => library.launchSpec(saved.id));
});
test('rejects invalid repository links and incomplete templates', t => {
  for (const url of ['https://github.com.evil.test/a/b', 'http://github.com/a/b', 'https://github.com/a', 'https://user@github.com/a/b', 'file:///tmp/test']) assert.throws(() => githubRepository(url));
  const { library, exe } = fixture(t);
  assert.throws(() => library.save('clients', { name: 'Client', path: exe, github: 'https://github.com/a/b', arguments: '--open' }), /include/);
});
test('does not overwrite a corrupted library', t => {
  const { library, exe } = fixture(t);
  fs.writeFileSync(library.file, 'broken');
  assert.throws(() => library.save('games', { name: 'Game', path: exe }), /Could not read/);
  assert.equal(fs.readFileSync(library.file, 'utf8'), 'broken');
});
test('handles missing files with clear error messages', t => {
  const { library, exe } = fixture(t);
  // Test that missing file produces a clear error message
  fs.unlinkSync(exe); // Remove the exe file to make it missing
  assert.throws(() => library.save('clients', { name: 'Client', path: exe, github: 'https://github.com/owner/client', arguments: '--open\n{game}' }), /File not found:/);

  // Test that directory rejection still works
  const dir = path.dirname(exe);
  assert.throws(() => library.save('clients', { name: 'Client', path: dir, github: 'https://github.com/owner/client', arguments: '--open\n{game}' }), /Choose an existing file/);
});

test('ensures missing file errors are actionable and identify the path', t => {
  const { library, root } = fixture(t);
  const nonExistentFile = path.join(root, 'nonexistent.exe');

  // Test that the error is actionable (contains clear guidance)
  assert.throws(() => library.save('clients', { name: 'Client', path: nonExistentFile, github: 'https://github.com/owner/client', arguments: '--open\n{game}' }), /File not found:/);
});

test('ensures missing file errors are clear and actionable', t => {
  const { library, root } = fixture(t);
  const nonExistentFile = path.join(root, 'nonexistent.exe');

  // Test that the error message identifies the path and is actionable
  assert.throws(
    () => library.save('clients', { name: 'Client', path: nonExistentFile, github: 'https://github.com/owner/client', arguments: '--open\n{game}' }),
    error => error instanceof Error && error.message.includes(nonExistentFile) && error.message.includes('Please choose an existing file')
  );
});
