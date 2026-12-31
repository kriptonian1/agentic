import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { chmodSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { delimiter, join } from 'node:path';
import { after, test } from 'node:test';
import { fileURLToPath } from 'node:url';

const cli = fileURLToPath(new URL('../bin/install.mjs', import.meta.url));
const bin = mkdtempSync(join(tmpdir(), 'fake-npx-'));
writeFileSync(join(bin, 'npx'), '#!/bin/sh\necho "NPX $*"\n[ "$5" != "$FAIL_SOURCE" ]\n');
chmodSync(join(bin, 'npx'), 0o755);
after(() => rmSync(bin, { recursive: true }));

function run(args, env = {}) {
  const { status, stdout } = spawnSync(process.execPath, [cli, ...args], {
    encoding: 'utf8',
    env: { ...process.env, CLAUDE_CONFIG_DIR: bin, PATH: bin + delimiter + process.env.PATH, ...env },
  });
  const calls = stdout.split('\n').filter((line) => line.startsWith('NPX'));
  const skills = calls.flatMap((line) => line.match(/--skill (.*) -g/)[1].split(' '));
  return { status, stdout, calls, skills };
}

const listed = run(['--list']).stdout.trim().split('\n').map((line) => line.split('\t')[0]);

test('--all installs every listed skill', () => {
  assert.deepEqual(run(['--all']).skills, listed);
});

test('names install only those, with one call per source', () => {
  assert.deepEqual(run(['dogfood', 'agent-device']).calls, [
    'NPX -y --package=skills@latest skills add callstack/agent-device --skill agent-device dogfood -g -a claude-code -y',
  ]);
});

test('--except installs the rest', () => {
  const skipped = ['voltra', 'caveman'];
  assert.deepEqual(run(['--except', ...skipped]).skills, listed.filter((name) => !skipped.includes(name)));
});

for (const args of [['caveman', 'nope'], ['--except'], ['--all', 'caveman'], ['--all', '--except', 'caveman'], ['--nope'], []]) {
  test(`rejects "${args.join(' ')}" without installing`, () => {
    const { status, calls } = run(args);
    assert.equal(status, 2);
    assert.equal(calls.length, 0);
  });
}

test('a failing source is reported and the others still install', () => {
  const { status, skills } = run(['--all'], { FAIL_SOURCE: 'obra/superpowers' });
  assert.equal(status, 1);
  assert.deepEqual(skills, listed);
});
