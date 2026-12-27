// O contato mostrado na tela é uma cópia do que está na base. Este teste impede que os dois divirjam.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';

import { CONTACT_EMAIL, CONTACT_REPLY_TIME } from '../frontend/src/app/support/contact.ts';

const document = await readFile(
  new URL('../knowledge-base/canais-horarios.md', import.meta.url),
  'utf8',
);

test('o e-mail da tela é o único e-mail de canais-horarios.md', () => {
  const emails = document.match(/[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g) ?? [];
  assert.deepEqual([...new Set(emails)], [CONTACT_EMAIL]);
});

test('o prazo da tela é o único prazo de resposta de canais-horarios.md', () => {
  const times = document.match(/até \S+ (?:dias?|horas?)(?: (?:útil|úteis|corridos?))?/g) ?? [];
  assert.deepEqual([...new Set(times)], [CONTACT_REPLY_TIME]);

  const section = document.split(/^## /m).find((part) => part.startsWith('Atendimento por e-mail'));
  assert.ok(section?.includes(`A resposta chega em ${CONTACT_REPLY_TIME}.`));
});
