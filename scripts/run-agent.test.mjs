import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import {
  cpSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  realpathSync,
  rmSync,
  writeFileSync,
} from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { after, before, test } from 'node:test';

const TASKS = `# Tarefas

### T1: Erro de digitação (M9)

**Depends on**: None

### T2: Outra tarefa

**Depends on**: T1

### T12: Tarefa de dois dígitos

**Depends on**: T2
`;
let root;

/** Roda um comando no repositório de teste. As variáveis do Git de um hook não podem vazar. */
function run(command, ...args) {
  const env = Object.fromEntries(
    Object.entries(process.env).filter(([name]) => !name.startsWith('GIT_')),
  );
  // O claude e o uv são falsos em todos os testes: o agente real nunca pode ser iniciado aqui.
  env.PATH = `${join(root, 'bin')}:${env.PATH}`;
  const result = spawnSync(command, args, { cwd: root, env, encoding: 'utf8', timeout: 20_000 });
  return { code: result.status, out: result.stdout, err: result.stderr };
}
const runAgent = (...args) => run('scripts/run-agent.sh', ...args);
/** Comando falso que grava a pasta em que rodou e os argumentos, um por linha. */
function fakeCommand(name, code = 0) {
  const log = join(root, 'calls.log');
  const script = `#!/bin/sh\n{ echo ${name}; pwd -P; printf '%s\\n' "$@"; } >>'${log}'\nexit ${code}\n`;
  writeFileSync(join(root, 'bin', name), script, { mode: 0o755 });
}
const calls = () => readFileSync(join(root, 'calls.log'), 'utf8').trim().split('\n');
const branches = () => run('git', 'branch', '--format=%(refname:short)').out.trim().split('\n');

before(() => {
  root = mkdtempSync(join(tmpdir(), 'run-agent-'));
  const feature = join(root, '.specs/features/nova');
  mkdirSync(feature, { recursive: true });
  mkdirSync(join(root, 'scripts'));
  writeFileSync(join(feature, 'tasks.md'), TASKS);
  for (const name of ['run-agent.sh', 'specs.mjs']) {
    cpSync(resolve(import.meta.dirname, name), join(root, 'scripts', name));
  }
  mkdirSync(join(root, 'bin'));
  fakeCommand('uv');
  fakeCommand('claude');
  run('git', 'init', '-q', '-b', 'main');
  const author = ['-c', 'user.name=Teste', '-c', 'user.email=teste@example.com'];
  const commit = ['commit', '-q', '--allow-empty', '--no-gpg-sign', '-m', 'test: base'];
  assert.equal(run('git', ...author, ...commit).code, 0);
});
after(() => rmSync(root, { recursive: true, force: true }));

test('a simulação usa a branch e a feature da tarefa, sem criar nada', () => {
  const { code, out } = runAgent('--dry-run', 'T1');

  assert.equal(code, 0);
  assert.match(out, /'agent\/t1-erro-de-digitacao-m9'/);
  assert.match(out, /a T1 em \.specs\/features\/nova\/tasks\.md/);
  assert.match(out, /'claude' '-p'/);
  assert.match(out, /Não faça merge\./);
  assert.doesNotMatch(out, /dangerously/);
  assert.deepEqual(branches(), ['main']);
});

test('tarefa que não existe ou id malformado sai com erro, sem criar nada', () => {
  for (const id of ['T9', 't1', 'T', '', 'T1; touch invadido', '../T1', '--help']) {
    const { code, out, err } = runAgent(id);

    assert.equal(code, 2, id);
    assert.equal(out, '', id);
    assert.match(err, /Tarefa inválida/, id);
  }
  assert.equal(runAgent().code, 2);
  assert.deepEqual(branches(), ['main']);
});

test('tarefa que já tem branch é recusada, mesmo com outro resumo', () => {
  run('git', 'branch', 'agent/t2-nome-antigo');

  const real = runAgent('T2');
  assert.equal(real.code, 1);
  assert.match(real.err, /A T2 já tem branch: agent\/t2-nome-antigo/);
  assert.equal(real.out, '');
  assert.deepEqual(branches(), ['agent/t2-nome-antigo', 'main']);

  // A simulação só avisa, e a T1 não é confundida com a T2.
  assert.equal(runAgent('--dry-run', 'T2').code, 0);
  assert.equal(runAgent('--dry-run', 'T1').err, '');
});

test('branch que só existe no remoto também conta', () => {
  run('git', 'update-ref', 'refs/remotes/origin/agent/t1-de-outra-maquina', 'HEAD');

  const { code, out, err } = runAgent('T1');
  assert.equal(code, 1);
  assert.equal(out, '');
  assert.match(err, /A T1 já tem branch: origin\/agent\/t1-de-outra-maquina/);

  run('git', 'update-ref', '-d', 'refs/remotes/origin/agent/t1-de-outra-maquina');
});

test('pasta que já existe é recusada antes de criar a branch', () => {
  mkdirSync(join(root, '.worktrees/T1'), { recursive: true });
  const before = branches();

  const { code, out, err } = runAgent('T1');
  assert.equal(code, 1);
  assert.equal(out, '');
  assert.match(err, /A pasta já existe: .*T1/);
  assert.deepEqual(branches(), before);
});

test('fora da simulação, cria o worktree e inicia o agente dentro dele', () => {
  rmSync(join(root, 'calls.log'), { force: true });
  const { code, err } = runAgent('T12');
  assert.equal(code, 0, err);

  const branch = 'agent/t12-tarefa-de-dois-digitos';
  const worktree = join(realpathSync(root), '.worktrees/T12');
  assert.equal(run('git', '-C', worktree, 'branch', '--show-current').out.trim(), branch);

  const [uv, uvFolder, sync, locked, option, folder, claude, claudeFolder, flag, prompt, ...rest] =
    calls();
  assert.deepEqual(
    [uv, sync, locked, option, folder],
    ['uv', 'sync', '--locked', '--directory', 'backend'],
  );
  assert.deepEqual([claude, flag], ['claude', '-p']);
  assert.deepEqual([uvFolder, claudeFolder], [worktree, worktree]);
  assert.match(prompt, /^Implemente só a tarefa T12\./);
  assert.match(prompt, /na branch agent\/t12-tarefa-de-dois-digitos:/);
  assert.match(prompt, /rode scripts\/check\.sh all/);
  assert.deepEqual(rest, []);

  // A branch da T12 não conta como branch da T1.
  assert.doesNotMatch(runAgent('--dry-run', 'T1').err, /já tem branch/);

  run('git', 'worktree', 'remove', '--force', worktree);
  run('git', 'branch', '-D', branch);
});

test('se o uv falha, o agente não é iniciado', () => {
  rmSync(join(root, 'calls.log'), { force: true });
  fakeCommand('uv', 3);

  assert.equal(runAgent('T12').code, 3);
  assert.equal(calls().includes('claude'), false);
});
