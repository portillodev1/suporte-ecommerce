// Confere o que os agentes leem: ligações, tamanho, decisões, ADRs e rastreabilidade das specs.
// Uso: node scripts/harness.mjs [raiz]. Sai com 1 se achar erro; cada linha diz como corrigir.
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join, normalize, resolve } from 'node:path';

import {
  isMain,
  parseArrows,
  parseTasks,
  readFeatures,
  requirementIds,
  tableRows,
  taskIds,
  withoutFences,
} from './specs.mjs';

const MAX_LINES = 100;
const MAX_HANDOFF_LINES = 15;
/** Documentos anteriores ao limite, ou escritos por ferramenta. Um documento novo não entra aqui. */
const LONG_DOCUMENTS = [
  /^README\.md$/,
  /^\.specs\/(STATE|LESSONS)\.md$/,
  /^\.specs\/features\/suporte-rag\//,
  /^\.specs\/features\/[^/]+\/validation\.md$/,
  /^eval\/relatorio\.md$/,
];
/** Guias em que um caminho entre crases precisa existir. */
const GUIDES = /^(AGENTS|HARNESS)\.md$|^rules\//;
const REPOSITORY_PATH =
  /^(?:\.specs|\.github|\.claude|backend|docs|eval|frontend|knowledge-base|rules|scripts)\/[^\s<>*]*$/;
const DECISION_FIELDS = ['Decision', 'Reason', 'Trade-off', 'Scope', 'Date', 'Status'];
const HANDOFF_FIELDS = ['Feature', 'Phase / Task', 'Next step', 'Blockers', 'Branch'];
const ADR_FIELDS = ['Status', 'Data', 'Decisores'];
const ADR_SECTIONS = ['Contexto', 'Decisão', 'Alternativas consideradas', 'Consequências'];
const REQUIREMENT_STATUS = /^(Pending|In Tasks|Implementing|Verified|Not (Met|Proven) \(.+\))$/;

export function checkHarness(root) {
  const documents = readDocuments(root);
  return [
    ...checkSizes(documents),
    ...checkLinks(root, documents),
    ...checkDecisions(documents),
    ...checkSpecs(root, documents),
  ];
}

/** Os `.md` do Git e os novos que ele não ignora. Nota local e pasta de ferramenta ficam fora. */
function readDocuments(root) {
  const options = ['ls-files', '-z', '--cached', '--others', '--exclude-standard', '--', '*.md'];
  const paths = execFileSync('git', options, { cwd: root, encoding: 'utf8' })
    .split('\0')
    // Um arquivo apagado e ainda não commitado continua na lista do Git.
    .filter((path) => path && existsSync(join(root, path)));
  return new Map(paths.sort().map((path) => [path, readFileSync(join(root, path), 'utf8')]));
}

function checkSizes(documents) {
  return [...documents]
    .filter(([path]) => !LONG_DOCUMENTS.some((pattern) => pattern.test(path)))
    .map(([path, text]) => [path, text.replace(/\n$/, '').split('\n').length])
    .filter(([, lines]) => lines > MAX_LINES)
    .map(([path, lines]) => `${path}: ${lines} linhas, o limite é ${MAX_LINES}. Divida e ligue.`);
}

function checkLinks(root, documents) {
  const errors = [];
  for (const [path, text] of documents) {
    const prose = withoutFences(text);
    // Ligação entre crases é exemplo.
    const links = prose.replace(/`[^`\n]+`/g, '');
    for (const [, target] of links.matchAll(/\]\(([^)\s]+)\)/g)) {
      if (/^[a-z]+:/i.test(target)) continue;
      const [file, anchor] = decodeURIComponent(target).split('#');
      const linked = file ? normalize(join(dirname(path), file)) : path;
      if (!existsSync(join(root, linked))) {
        errors.push(`${path}: a ligação "${target}" aponta para um arquivo que não existe.`);
      } else if (anchor && documents.has(linked) && !anchors(documents.get(linked)).has(anchor)) {
        errors.push(`${path}: a ligação "${target}" aponta para um título que não existe.`);
      }
    }
    if (!GUIDES.test(path)) continue;
    for (const [, code] of prose.matchAll(/`([^`\n]+)`/g)) {
      if (REPOSITORY_PATH.test(code) && !existsSync(join(root, code))) {
        errors.push(`${path}: o caminho \`${code}\` não existe.`);
      }
    }
  }
  return errors;
}

/** Âncoras do GitHub: minúsculas, sem pontuação, espaços viram hífen, repetidas ganham número. */
function anchors(text) {
  const seen = new Map();
  const found = new Set();
  for (const [, title] of withoutFences(text).matchAll(/^#{1,6} +(.+?) *$/gm)) {
    const slug = title
      .toLowerCase()
      .replace(/[^\p{L}\p{N}\p{M}_\- ]/gu, '')
      .replaceAll(' ', '-');
    const times = seen.get(slug) ?? 0;
    seen.set(slug, times + 1);
    found.add(times ? `${slug}-${times}` : slug);
  }
  return found;
}

function checkDecisions(documents) {
  const errors = [];
  const state = documents.get('.specs/STATE.md') ?? '';
  const [, log = ''] = state.split(/^## Decisions$/m);
  const [decisionLog, handoff = ''] = log.split(/^## Handoff$/m);
  const decisions = new Map();

  for (const block of decisionLog.split(/^### /m).slice(1)) {
    const id = block.split('\n')[0].trim();
    const fields = parseFields(block);
    const expected = `AD-${String(decisions.size + 1).padStart(3, '0')}`;
    if (id !== expected) errors.push(`STATE.md: esperava ${expected} e achou ${id}. Não renumere.`);
    decisions.set(id, fields);
    for (const field of DECISION_FIELDS.filter((name) => !fields[name])) {
      errors.push(`STATE.md, ${id}: falta o campo "${field}".`);
    }
    if (fields.Date && !isDate(fields.Date)) errors.push(`STATE.md, ${id}: data inválida.`);
    if (fields.Status && !/^(active|superseded by AD-\d{3})$/.test(fields.Status)) {
      errors.push(`STATE.md, ${id}: status "${fields.Status}" fora do formato.`);
    }
  }
  if (decisions.size === 0)
    errors.push('STATE.md: nenhuma decisão "### AD-NNN" em "## Decisions".');
  for (const [id, { Status = '' }] of decisions) {
    const newer = Status.match(/AD-\d{3}/)?.[0];
    if (newer && !decisions.has(newer)) errors.push(`STATE.md, ${id}: ${newer} não existe.`);
  }

  const handoffFields = parseFields(handoff);
  for (const field of HANDOFF_FIELDS.filter((name) => !handoffFields[name])) {
    errors.push(`STATE.md, Handoff: falta o campo "${field}".`);
  }
  const handoffLines = handoff.split('\n').filter((line) => line.trim()).length;
  if (handoffLines > MAX_HANDOFF_LINES) {
    errors.push(
      `STATE.md, Handoff: ${handoffLines} linhas, o limite é ${MAX_HANDOFF_LINES}. ` +
        'Substitua a foto anterior; limite conhecido vai para docs/limites-conhecidos.md.',
    );
  }
  return [...errors, ...checkAdrs(documents, decisions)];
}

function checkAdrs(documents, decisions) {
  const errors = [];
  const folder = 'docs/adr/';
  const index = documents.get(`${folder}README.md`) ?? '';
  const indexed = [...index.matchAll(/\]\((AD-[^)]+\.md)\)/g)].map(([, file]) => file);
  const files = [...documents.keys()]
    .filter((path) => path.startsWith(folder) && path !== `${folder}README.md`)
    .map((path) => path.slice(folder.length));

  for (const file of files) {
    const text = documents.get(folder + file);
    const id = file.match(/^(AD-\d{3})-[a-z0-9-]+\.md$/)?.[1];
    if (!id) {
      errors.push(`${folder}${file}: o nome precisa ser AD-NNN-resumo.md.`);
      continue;
    }
    if (!text.startsWith(`# ${id}: `))
      errors.push(`${folder}${file}: o título não começa com ${id}.`);
    const fields = parseFields(text);
    for (const field of ADR_FIELDS.filter((name) => !fields[name])) {
      errors.push(`${folder}${file}: falta o campo "${field}".`);
    }
    for (const section of ADR_SECTIONS) {
      const body = text.split(`\n## ${section}\n`)[1]?.split('\n## ')[0];
      if (!body?.trim()) errors.push(`${folder}${file}: falta a seção "${section}".`);
    }
    if (indexed.filter((item) => item === file).length !== 1) {
      errors.push(`${folder}README.md: ${file} precisa aparecer uma vez no índice.`);
    }
    const decision = decisions.get(id);
    if (!decision) errors.push(`${folder}${file}: ${id} não está no STATE.md.`);
    else if (!decision.ADR?.includes(folder + file)) {
      errors.push(`STATE.md, ${id}: falta "- **ADR**:" com a ligação para ${folder}${file}.`);
    } else if ((decision.Status === 'active') !== (fields.Status === 'aceito')) {
      errors.push(`${folder}${file}: o status não combina com o do STATE.md.`);
    }
  }
  return errors;
}

function checkSpecs(root, documents) {
  const errors = [];
  const list = documents.get('TAREFAS.md') ?? '';
  const boxes = new Map(
    [...list.matchAll(/^- \[([ x])\] \*\*(T\d+) /gm)].map(([, mark, id]) => [id, mark === 'x']),
  );
  const owners = new Map();
  const features = readFeatures(root).map((feature) => ({
    ...feature,
    list: parseTasks(feature.tasks ?? ''),
  }));
  const known = new Set([
    ...boxes.keys(),
    ...features.flatMap(({ list }) => list.map((t) => t.id)),
  ]);

  for (const { path, spec, tasks: tasksText, list: tasks } of features) {
    for (const { id, Status = '' } of tasks) {
      if (owners.has(id)) errors.push(`${path}/tasks.md: ${id} já existe em ${owners.get(id)}.`);
      owners.set(id, path);
      if (!boxes.has(id)) errors.push(`TAREFAS.md: falta a ${id}, de ${path}/tasks.md.`);
      else if (boxes.get(id) !== Status.startsWith('Na `main`')) {
        errors.push(
          `TAREFAS.md: a caixa da ${id} está ${boxes.get(id) ? 'marcada' : 'vazia'}, e o Status em ` +
            `${path}/tasks.md é "${Status || 'vazio'}". Tarefa entregue tem a caixa marcada e o ` +
            'Status começando com "Na `main`", com as crases: "**Status**: Na `main` (PR #12)".',
        );
      }
    }
    if (tasksText) errors.push(...checkTasks(`${path}/tasks.md`, tasksText, tasks, known));
    if (spec) errors.push(...checkTraceability(path, spec, tasksText && tasks));
  }
  return errors;
}

function checkTasks(path, text, tasks, known) {
  const errors = [];
  const byId = new Map(tasks.map((task) => [task.id, task]));
  const gateTable = text.split(/^## Gate Check Commands$/m)[1]?.split(/^## /m)[0] ?? '';
  const gates = tableRows(gateTable).map(([name]) => name.toLowerCase());
  const arrows = new Set(parseArrows(text));
  const expected = new Set();

  for (const task of tasks) {
    for (const field of ['Depends on', 'Tests', 'Gate'].filter((name) => !task[name])) {
      errors.push(`${path}: a ${task.id} não tem o campo "${field}".`);
    }
    if (task.Gate && !gates.includes(task.Gate.toLowerCase())) {
      errors.push(
        `${path}: o gate "${task.Gate}" da ${task.id} não está em "Gate Check Commands".`,
      );
    }
    for (const dependency of taskIds(task['Depends on'])) {
      const other = byId.get(dependency);
      if (!other && known.has(dependency)) {
        // De outra feature: fase não se compara, e a seta é opcional.
        expected.add(`${dependency} -> ${task.id}`);
      } else if (!other) {
        errors.push(
          `${path}: a ${task.id} depende da ${dependency}, que não existe em nenhum tasks.md nem no TAREFAS.md.`,
        );
      } else if (Number(other.phase) > Number(task.phase)) {
        errors.push(`${path}: a ${task.id} depende da ${dependency}, de uma fase posterior.`);
      } else if (other.phase === task.phase) {
        expected.add(`${dependency} -> ${task.id}`);
        if (!arrows.has(`${dependency} -> ${task.id}`)) {
          errors.push(`${path}: falta a seta ${dependency} -> ${task.id} no diagrama da fase.`);
        }
      }
    }
  }
  for (const arrow of [...arrows].filter((item) => !expected.has(item))) {
    errors.push(`${path}: a seta ${arrow} não tem "Depends on" na mesma fase.`);
  }
  return errors;
}

function checkTraceability(path, spec, tasks) {
  const errors = [];
  const where = `${path}/spec.md`;
  const criteria = [...spec.matchAll(/^\d+\. \*\*([A-Z]+-\d+)\*\*/gm)].map(([, id]) => id);
  const table = spec.split(/^## Requirement Traceability$/m)[1]?.split(/^## /m)[0] ?? '';
  const rows = tableRows(table)
    .filter(([id]) => /^[A-Z]+-\d+$/.test(id))
    // Contadas do fim: uma célula do meio pode ter uma barra.
    .map((cells) => ({ id: cells[0], owners: cells.at(-2), status: cells.at(-1) }));
  // Só estes prefixos são de critério: AD-020 e UTF-8 também têm essa forma.
  const prefixes = new Set(criteria.map((id) => id.split('-')[0]));

  for (const id of new Set(criteria)) {
    if (criteria.filter((item) => item === id).length > 1) errors.push(`${where}: ${id} repetido.`);
    if (rows.filter((row) => row.id === id).length !== 1) {
      errors.push(`${where}: ${id} precisa de uma linha na tabela de rastreabilidade.`);
    }
  }
  for (const { id, owners, status } of rows) {
    if (!criteria.includes(id)) errors.push(`${where}: ${id} está na tabela, mas não é critério.`);
    if (!REQUIREMENT_STATUS.test(status)) errors.push(`${where}: status "${status}" em ${id}.`);
    if (!tasks) continue;
    if (taskIds(owners).length === 0) errors.push(`${where}: ${id} não tem tarefa.`);
    for (const owner of taskIds(owners)) {
      const task = tasks.find((item) => item.id === owner);
      if (!requirementIds(task?.Requirement).includes(id)) {
        errors.push(`${where}: ${id} aponta para a ${owner}, mas a tarefa não cita o critério.`);
      }
    }
  }
  for (const { id, Requirement } of tasks || []) {
    const cited = requirementIds(Requirement).filter((item) => prefixes.has(item.split('-')[0]));
    if (cited.length === 0) {
      errors.push(`${path}/tasks.md: a ${id} não cita nenhum critério da spec em "Requirement".`);
    }
    for (const missing of cited.filter((item) => !criteria.includes(item))) {
      errors.push(`${path}/tasks.md: a ${id} cita ${missing}, que não está na spec.`);
    }
  }
  const total = spec.match(/^\*\*Coverage:\*\* (\d+) total/m)?.[1];
  if (total && Number(total) !== new Set(criteria).size) {
    errors.push(
      `${where}: "Coverage" diz ${total}, e a spec tem ${new Set(criteria).size} critérios.`,
    );
  }
  return errors;
}

/** Campos `- **Nome**: valor`. */
function parseFields(text) {
  return Object.fromEntries(
    [...text.matchAll(/^- \*\*(.+?)\*\*: *(.+)$/gm)].map(([, name, value]) => [name, value.trim()]),
  );
}

const isDate = (text) => /^\d{4}-\d{2}-\d{2}$/.test(text) && !Number.isNaN(Date.parse(text));

if (isMain(import.meta.url)) {
  const errors = checkHarness(resolve(process.argv[2] ?? join(import.meta.dirname, '..')));
  for (const error of errors) console.error(error);
  console.log(errors.length ? `${errors.length} erro(s) no harness.` : 'Harness sem erros.');
  process.exit(errors.length ? 1 : 0);
}
