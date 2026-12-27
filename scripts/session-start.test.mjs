import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { cpSync, mkdirSync, mkdtempSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { after, before, test } from 'node:test';

let root;

function run(command, ...args) {
  const env = Object.fromEntries(
    Object.entries(process.env).filter(([name]) => !name.startsWith('GIT_')),
  );
  env.PATH = `${join(root, 'bin')}:${env.PATH}`;
  return spawnSync(command, args, { cwd: root, env, encoding: 'utf8', timeout: 20_000 });
}

before(() => {
  root = mkdtempSync(join(tmpdir(), 'session-start-'));
  for (const folder of ['scripts', '.specs', 'bin']) mkdirSync(join(root, folder));
  cpSync(resolve(import.meta.dirname, 'session-start.sh'), join(root, 'scripts/session-start.sh'));
  writeFileSync(
    join(root, '.specs/STATE.md'),
    '## Decisions\nantiga\n\n## Handoff\n\n- **Next step**: T2\n',
  );
  writeFileSync(join(root, 'TAREFAS.md'), '- [x] **T1 Feita**\n- [ ] **T2 Aberta**\n');
  // Um gh sem login. O teste não pode acessar a rede.
  writeFileSync(join(root, 'bin/gh'), '#!/bin/sh\nexit 1\n', { mode: 0o755 });
  run('git', 'init', '-q', '-b', 'main');
  run('git', 'add', '-A');
});
after(() => rmSync(root, { recursive: true, force: true }));

test('mostra branch, Handoff e tarefas abertas, mesmo sem acesso aos PRs', () => {
  const { status, stdout } = run('scripts/session-start.sh');

  assert.equal(status, 0);
  assert.match(stdout, /Branch: main/);
  assert.match(stdout, /\*\*Next step\*\*: T2/);
  assert.match(stdout, /T2 Aberta/);
  assert.doesNotMatch(stdout, /T1 Feita|antiga/);
  assert.match(stdout, /O gh não respondeu/);
});

test('mostra os arquivos mudados quando a árvore não está limpa', () => {
  const { stdout } = run('scripts/session-start.sh');

  assert.match(stdout, /Árvore: A[\s\S]*A {2}TAREFAS\.md/);
  assert.doesNotMatch(stdout, /Árvore: limpa/);
});

test('não muda nenhum arquivo nem o índice do Git', () => {
  const index = join(root, '.git/index');
  // Data diferente da gravada no índice: um git status comum regravaria o índice.
  writeFileSync(join(root, 'TAREFAS.md'), '- [x] **T1 Feita**\n- [ ] **T2 Aberta**\n');
  const before = [statSync(index).mtimeMs, run('git', 'ls-files', '--debug').stdout];

  run('scripts/session-start.sh');

  assert.deepEqual([statSync(index).mtimeMs, run('git', 'ls-files', '--debug').stdout], before);
});
