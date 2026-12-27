import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { cpSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { after, before, test } from 'node:test';

const TASKS = `# Tarefas

### T1: Erro de digitação (M9)

**Depends on**: None

### T2: Outra tarefa

**Depends on**: T1
`;
let root;

/** Roda um comando no repositório de teste. As variáveis do Git de um hook não podem vazar. */
function run(command, ...args) {
  const env = Object.fromEntries(
    Object.entries(process.env).filter(([name]) => !name.startsWith('GIT_')),
  );
  const result = spawnSync(command, args, { cwd: root, env, encoding: 'utf8', timeout: 20_000 });
  return { code: result.status, out: result.stdout, err: result.stderr };
}
const runAgent = (...args) => run('scripts/run-agent.sh', ...args);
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
