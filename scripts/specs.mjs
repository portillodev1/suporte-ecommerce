// Leitura de tasks.md e spec.md. Usado por harness.mjs e run-agent.sh.
// Uso: node scripts/specs.mjs <id>   mostra a branch e a pasta da feature da tarefa.
import { readFileSync, readdirSync, realpathSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const FEATURES = '.specs/features';

/** O arquivo foi chamado pelo terminal? Vale também por uma ligação simbólica. */
export const isMain = (url) =>
  Boolean(process.argv[1]) && realpathSync(process.argv[1]) === fileURLToPath(url);

/** Troca as linhas de blocos de código por vazias, para a numeração não mudar. */
export function withoutFences(text) {
  let fenced = false;
  return text
    .split('\n')
    .map((line) => {
      const fence = /^\s*```/.test(line);
      if (fence) fenced = !fenced;
      return fence || fenced ? '' : line;
    })
    .join('\n');
}

export function readFeatures(root) {
  return readdirSync(join(root, FEATURES), { withFileTypes: true })
    .filter((entry) => entry.isDirectory())
    .map(({ name }) => ({
      name,
      path: `${FEATURES}/${name}`,
      spec: readOptional(join(root, FEATURES, name, 'spec.md')),
      tasks: readOptional(join(root, FEATURES, name, 'tasks.md')),
    }));
}

/** Tarefas de um tasks.md, na ordem do arquivo. A fase vem do título `### Phase N` anterior. */
export function parseTasks(text) {
  const tasks = [];
  let phase = null;
  for (const line of withoutFences(text).split('\n')) {
    const heading = line.match(/^### (T\d+): (.+)$/);
    const field = line.match(/^\*\*(Depends on|Requirement|Tests|Gate|Status)\*\*: *(.*)$/);
    phase = line.match(/^### Phase (\d+)/)?.[1] ?? phase;
    if (/^## /.test(line)) phase = null;
    if (heading) tasks.push({ id: heading[1], title: heading[2].trim(), phase });
    else if (field && tasks.length > 0) tasks.at(-1)[field[1]] ??= field[2].trim();
  }
  return tasks;
}

/** Setas `T1 -> T2` dos blocos de código. */
export function parseArrows(text) {
  const blocks = text.match(/^```[\s\S]*?^```/gm) ?? [];
  return blocks.flatMap((block) =>
    [...block.matchAll(/(T\d+)(?=\s*->\s*(T\d+))/g)].map(([, from, to]) => `${from} -> ${to}`),
  );
}

export const taskIds = (text = '') => text.match(/\bT\d+\b/g) ?? [];

/** Critérios citados, com as faixas abertas: "KB-01 a KB-03" vira três. */
export function requirementIds(text = '') {
  const ranges = [...text.matchAll(/\b([A-Z]+)-(\d+) a \1-(\d+)/g)].flatMap(
    ([, prefix, first, last]) =>
      Array.from({ length: last - first + 1 }, (_, i) => `${prefix}-${pad(Number(first) + i)}`),
  );
  return [...new Set([...ranges, ...(text.match(/\b[A-Z]+-\d+\b/g) ?? [])])];
}

/** `Recusa com contato`, da T11, vira `agent/t11-recusa-com-contato`. */
export function branchName({ id, title }) {
  const slug = title
    .normalize('NFD')
    .replace(/\p{M}/gu, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '');
  return `agent/${id.toLowerCase()}-${slug}`;
}

/** Células de cada linha de tabela, sem os espaços de alinhamento. */
export function tableRows(text) {
  return text
    .split('\n')
    .map((line) => line.trim())
    .filter((line) => line.startsWith('|'))
    .map((line) =>
      line
        .split('|')
        .slice(1, -1)
        .map((cell) => cell.trim()),
    );
}

const pad = (number) => String(number).padStart(2, '0');

function readOptional(path) {
  try {
    return readFileSync(path, 'utf8');
  } catch (error) {
    if (error.code === 'ENOENT') return null;
    throw error;
  }
}

if (isMain(import.meta.url)) {
  const id = process.argv[2];
  for (const { path, tasks } of readFeatures(resolve(import.meta.dirname, '..'))) {
    const task = parseTasks(tasks ?? '').find((item) => item.id === id);
    if (task) {
      console.log(`${branchName(task)} ${path}`);
      process.exit(0);
    }
  }
  console.error(
    `Tarefa inválida: ${id}. Ela precisa de um título "### ${id}: ..." em um tasks.md.`,
  );
  process.exit(1);
}
