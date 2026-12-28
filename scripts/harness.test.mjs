import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, readdirSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { after, beforeEach, test } from 'node:test';
import { spawnSync } from 'node:child_process';

import { checkHarness } from './harness.mjs';
import { branchName, parseArrows, parseTasks, requirementIds } from './specs.mjs';

// Rodando dentro de um hook, estas variáveis apontariam para o repositório real.
for (const name of Object.keys(process.env)) if (name.startsWith('GIT_')) delete process.env[name];

const root = mkdtempSync(join(tmpdir(), 'harness-'));
assert.equal(spawnSync('git', ['init', '-q'], { cwd: root }).status, 0);
after(() => rmSync(root, { recursive: true, force: true }));

const decision = (id, extra = '') => `### ${id}
- **Decision**: Usar algo.
- **Reason**: é simples
- **Trade-off**: não registrado
- **Scope**: tudo
- **Date**: 2026-12-27
- **Status**: active
${extra}`;

const TASKS = '.specs/features/nova/tasks.md';
const SPEC = '.specs/features/nova/spec.md';
const STATE = '.specs/STATE.md';
const ADR = 'docs/adr/AD-002-banco.md';
const INDEX = 'docs/adr/README.md';
/** Repositório mínimo sem erro. Cada caso abaixo quebra uma coisa. */
const VALID = {
  'AGENTS.md':
    '# Regras\n\nAbra `docs/guia.md`, `scripts/<nome>` e [o guia](docs/guia.md#título-é-este-1).\n',
  'rules/a.md': 'Abra `docs/guia.md`.\n',
  'docs/guia.md':
    '# Guia\n\n## Título é este\n\n## Título, é este!\n\n```\n[exemplo](nada.md)\n```\n[fora](https://example.com)\n',
  [STATE]: `# STATE

## Decisions

${decision('AD-001').replace('active', 'superseded by AD-002')}
${decision('AD-002', `- **ADR**: [${ADR}](../${ADR})\n`)}
## Handoff

- **Feature**: nova
- **Phase / Task**: T2
- **Next step**: T2
- **Blockers**: nenhum
- **Branch**: main
`,
  [ADR]: `# AD-002: Banco

- **Status**: aceito
- **Data**: 2026-12-27
- **Decisores**: dono

## Contexto

a

## Decisão

b

## Alternativas consideradas

Não registrado.

## Consequências

c
`,
  [INDEX]: '# ADRs\n\n[AD-002](AD-002-banco.md)\n',
  'TAREFAS.md':
    '- [x] **T1 Um:** a\n- [ ] **T2 Dois:** b\n- [ ] **T3 Três:** c\n- [ ] **T9 Ideia:** d\n',
  [SPEC]: `# Spec

1. **CHAT-01** WHEN a THEN b SHALL c.
2. **CHAT-02** WHEN a THEN b SHALL c.
3. **CHAT-03** WHEN a THEN b SHALL c.

## Requirement Traceability

| Requirement ID | Story | Phase | Status |
| --- | --- | --- | --- |
| CHAT-01 | Chat | T1 | Not Proven (falta teste) |
| CHAT-02 | Chat | T1, T2 | Not Met (E23) |
| CHAT-03 | Chat | T3 | In Tasks |

**Coverage:** 3 total
`,
  [TASKS]: `# Tarefas

## Gate Check Commands

| Gate Level | Command |
| --- | --- |
| Quick | x |

## Execution Plan

\`\`\`
T2 -> T3
\`\`\`

## Task Breakdown

### Phase 1: Um

### T1: Um

**Depends on**: None
**Requirement**: CHAT-01 a CHAT-02
**Tests**: unit
**Gate**: quick
**Status**: Na \`main\` (PR #1)

### Phase 2: Dois

### T2: Dois

**Depends on**: T1
**Requirement**: CHAT-02
**Tests**: unit
**Gate**: quick

### T3: Três

**Depends on**: T2
**Requirement**: CHAT-03
**Tests**: unit
**Gate**: quick
`,
};

function write(path, text) {
  mkdirSync(dirname(join(root, path)), { recursive: true });
  writeFileSync(join(root, path), text);
}

beforeEach(() => {
  for (const name of readdirSync(root).filter((item) => item !== '.git')) {
    rmSync(join(root, name), { recursive: true, force: true });
  }
  for (const [path, text] of Object.entries(VALID)) write(path, text);
});

test('o repositório mínimo não tem erro', () => {
  assert.deepEqual(checkHarness(root), []);
});

/** [o que quebra, arquivo, trecho, troca, erro esperado] */
const BROKEN = [
  ['ligação para arquivo ausente', 'AGENTS.md', '(docs/guia.md', '(docs/outro.md', /não existe/],
  ['ligação para título ausente', 'AGENTS.md', '-é-este-1', '-é-este-2', /título que não existe/],
  ['caminho ausente em um guia', 'AGENTS.md', '`docs/guia.md`', '`docs/x.md`', /`docs\/x\.md` não/],
  [
    'caminho ausente em uma regra',
    'rules/a.md',
    '`docs/guia.md`',
    '`docs/x.md`',
    /rules\/a\.md: o/,
  ],
  ['decisão fora da sequência', STATE, '### AD-002', '### AD-003', /esperava AD-002/],
  ['decisão sem trade-off', STATE, '- **Trade-off**: não registrado\n', '', /"Trade-off"/],
  ['data que não existe', STATE, '2026-12-27', '2026-13-27', /data inválida/],
  ['status de decisão inventado', STATE, 'superseded by AD-002', 'velha', /fora do formato/],
  ['decisão nova que não existe', STATE, 'by AD-002', 'by AD-009', /AD-009 não existe/],
  ['STATE sem decisões', STATE, '## Decisions', '## Outras', /nenhuma decisão/],
  ['Handoff sem próximo passo', STATE, '- **Next step**: T2\n', '', /"Next step"/],
  [
    'Handoff longo',
    STATE,
    '- **Branch**: main\n',
    `- **Branch**: main\n${'- a\n'.repeat(11)}`,
    /Handoff: 16 linhas/,
  ],
  [
    'decisão sem ligação para o ADR',
    STATE,
    `- **ADR**: [${ADR}](../${ADR})\n`,
    '',
    /falta "- \*\*ADR/,
  ],
  ['ADR fora do índice', INDEX, '[AD-002](AD-002-banco.md)', '', /uma vez no índice/],
  ['ADR repetido no índice', INDEX, '[AD-002](', '[a](AD-002-banco.md) [b](', /uma vez no índice/],
  ['ADR com título de outro', ADR, '# AD-002', '# AD-001', /título não começa/],
  ['ADR sem data', ADR, '- **Data**: 2026-12-27\n', '', /"Data"/],
  ['ADR com seção vazia', ADR, '\nNão registrado.\n', '', /"Alternativas consideradas"/],
  ['ADR substituído só no arquivo', ADR, 'aceito', 'substituído por AD-003', /não combina/],
  ['dependência que não existe', TASKS, 'on**: T1', 'on**: T8', /T8, que não existe/],
  ['dependência de fase posterior', TASKS, 'on**: None', 'on**: T2', /fase posterior/],
  ['seta que falta', TASKS, 'T2 -> T3', '', /falta a seta T2 -> T3/],
  ['seta sem dependência', TASKS, 'T2 -> T3', 'T1 -> T2 -> T3', /a seta T1 -> T2 não tem/],
  ['tarefa sem testes', TASKS, '**Tests**: unit\n', '', /T1 não tem o campo "Tests"/],
  ['gate que não existe', TASKS, '**Gate**: quick', '**Gate**: full', /gate "full"/],
  [
    'tarefa com critério fora da spec',
    TASKS,
    ': CHAT-03',
    ': CHAT-03, CHAT-07',
    /CHAT-07, que não/,
  ],
  ['tarefa sem nenhum critério', TASKS, ': CHAT-03', ': AD-020', /T3 não cita nenhum critério/],
  ['tarefa que não cita o critério', TASKS, ': CHAT-03', ': CHAT-02', /CHAT-03 aponta para a T3/],
  [
    'critério sem linha na tabela',
    SPEC,
    '| CHAT-03 | Chat | T3 | In Tasks |\n',
    '',
    /CHAT-03 precisa/,
  ],
  ['linha sem critério', SPEC, '3. **CHAT-03** WHEN', '3. WHEN', /CHAT-03 está na tabela/],
  ['critério sem tarefa', SPEC, '| T3 | In', '| - | In', /CHAT-03 não tem tarefa/],
  ['critério repetido', SPEC, '2. **CHAT-02**', '2. **CHAT-01**', /CHAT-01 repetido/],
  ['status inventado', SPEC, 'In Tasks', 'Quase', /status "Quase"/],
  ['contagem errada', SPEC, '3 total', '4 total', /"Coverage" diz 4/],
  ['tarefa fora da lista', 'TAREFAS.md', '**T3 ', '**T4 ', /falta a T3/],
  ['caixa vazia do que está na main', 'TAREFAS.md', '- [x]', '- [ ]', /caixa da T1/],
  ['caixa marcada antes da hora', 'TAREFAS.md', '- [ ] **T2', '- [x] **T2', /caixa da T2/],
];
for (const [name, path, from, to, expected] of BROKEN) {
  test(`acusa ${name}`, () => {
    assert.ok(VALID[path].includes(from), 'o caso não altera nada');
    write(path, VALID[path].replace(from, to));

    assert.match(checkHarness(root).join('\n'), expected);
  });
}

/** [o que não é erro, arquivo, trecho, troca] */
const ACCEPTED = [
  [
    'Handoff com 15 linhas',
    STATE,
    '- **Branch**: main\n',
    `- **Branch**: main\n${'- a\n'.repeat(10)}`,
  ],
  ['decisão e norma citadas junto do critério', TASKS, ': CHAT-03', ': CHAT-03 (AD-020), em UTF-8'],
  [
    'linha de tabela alinhada',
    SPEC,
    '| CHAT-03 | Chat | T3 | In Tasks |',
    '| CHAT-03   | Chat  | T3     | In Tasks  |',
  ],
  ['gate de tabela alinhada', TASKS, '| Quick | x |', '| Quick      | x    |'],
  ['barra dentro de uma célula', SPEC, '| CHAT-03 | Chat |', '| CHAT-03 | Chat \\| voz |'],
  [
    'exemplo de ligação entre crases',
    'docs/guia.md',
    '# Guia',
    '# Guia\n\nEscreva `[texto](arquivo.md)`.',
  ],
  ['dependência que só está no TAREFAS.md', TASKS, 'on**: T2', 'on**: T2, T9'],
];
for (const [name, path, from, to] of ACCEPTED) {
  test(`aceita ${name}`, () => {
    assert.ok(VALID[path].includes(from), 'o caso não altera nada');
    write(path, VALID[path].replace(from, to));

    assert.deepEqual(checkHarness(root), []);
  });
}

const otherFeature = (dependency) =>
  VALID[TASKS].replace(/### Phase 1[\s\S]*/, '').replace('T2 -> T3', '').concat(`### Phase 1: Um

### T9: Ideia

**Depends on**: ${dependency}
**Tests**: unit
**Gate**: quick
`);

test('aceita dependência de outra feature, com ou sem seta, e recusa a que não existe', () => {
  const path = '.specs/features/outra/tasks.md';
  write(path, otherFeature('T3'));
  assert.deepEqual(checkHarness(root), []);

  write(path, otherFeature('T3').replace('```\n\n```', '```\nT3 -> T9\n```'));
  assert.deepEqual(checkHarness(root), []);

  write(path, otherFeature('T77'));
  assert.match(checkHarness(root).join('\n'), /a T9 depende da T77, que não existe/);
});

test('a mensagem da caixa diz como o Status precisa começar', () => {
  write(TASKS, VALID[TASKS].replace('Na `main` (PR #1)', 'Na main (PR #1)'));
  const errors = checkHarness(root).join('\n');
  assert.match(errors, /caixa da T1 está marcada/);
  assert.match(errors, /é "Na main \(PR #1\)"/);
  assert.match(errors, /começando com "Na `main`", com as crases/);
});

test('confere o .md novo, e não o que o Git ignora nem o que foi apagado', () => {
  write('.gitignore', 'notas/\n');
  write('notas/local.md', 'a\n'.repeat(150));
  assert.deepEqual(checkHarness(root), []);

  write('docs/novo.md', 'a\n'.repeat(150));
  assert.match(checkHarness(root).join('\n'), /^docs\/novo\.md: 150 linhas/);

  assert.equal(spawnSync('git', ['add', 'docs/novo.md'], { cwd: root }).status, 0);
  rmSync(join(root, 'docs/novo.md'));
  assert.deepEqual(checkHarness(root), []);
  spawnSync('git', ['rm', '-q', '--cached', 'docs/novo.md'], { cwd: root });
});

test('acusa documento com mais de 100 linhas, menos os que são anteriores ao limite', () => {
  write('docs/guia.md', VALID['docs/guia.md'] + 'a\n'.repeat(90));
  assert.deepEqual(checkHarness(root), []);

  write('docs/guia.md', VALID['docs/guia.md'] + 'a\n'.repeat(91));
  assert.match(checkHarness(root).join('\n'), /^docs\/guia\.md: 101 linhas/);

  write('docs/guia.md', VALID['docs/guia.md']);
  write('README.md', 'a\n'.repeat(300));
  assert.deepEqual(checkHarness(root), []);
});

test('acusa ADR com nome fora do padrão e ADR sem decisão no STATE', () => {
  write('docs/adr/banco.md', VALID[ADR]);
  write('docs/adr/AD-007-fila.md', VALID[ADR].replace('AD-002', 'AD-007'));

  const errors = checkHarness(root).join('\n');
  assert.match(errors, /banco\.md: o nome precisa ser/);
  assert.match(errors, /AD-007 não está no STATE/);
});

test('acusa o mesmo número de tarefa em duas features', () => {
  write('.specs/features/outra/tasks.md', VALID[TASKS]);
  assert.match(checkHarness(root).join('\n'), /T1 já existe em/);
});

test('o comando sai com 0 sem erro e com 1 com erro, também por ligação simbólica', () => {
  const link = join(root, 'atalho');
  symlinkSync(import.meta.dirname, link);
  const run = (folder = import.meta.dirname) =>
    spawnSync(process.execPath, [resolve(folder, 'harness.mjs'), root], {
      encoding: 'utf8',
    });
  assert.equal(run().status, 0);

  write('AGENTS.md', '[a](nada.md)\n');
  const failed = run();
  assert.equal(failed.status, 1);
  assert.match(failed.stderr, /nada\.md/);
  assert.match(failed.stdout, /1 erro/);
  assert.equal(run(link).status, 1);
});

test('lê tarefas, setas em cadeia, faixas de critérios e o nome da branch', () => {
  const [first, second] = parseTasks(VALID[TASKS]);
  assert.deepEqual([first.id, first.phase, second.phase], ['T1', '1', '2']);
  assert.deepEqual(parseTasks('```\n### T5: Exemplo\n```\n'), []);
  assert.deepEqual(parseArrows('T8 -> T9\n```\nT1 -> T2 -> T3\n```\n'), ['T1 -> T2', 'T2 -> T3']);
  assert.deepEqual(requirementIds('KB-09 a KB-11, UI-01').sort(), [
    'KB-09',
    'KB-10',
    'KB-11',
    'UI-01',
  ]);
  assert.equal(
    branchName({ id: 'T16', title: 'Atraso, à mão (M4b)' }),
    'agent/t16-atraso-a-mao-m4b',
  );
});
