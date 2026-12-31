#!/usr/bin/env node
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { parseArgs } from 'node:util';
import { cancel, intro, isCancel, log, multiselect, outro } from '@clack/prompts';

const SOURCES = {
  'juliusbrussee/caveman': ['caveman'],
  'callstack/agent-device': ['agent-device', 'dogfood'],
  'callstackincubator/agent-skills': ['react-native-best-practices', 'upgrading-react-native'],
  'obra/superpowers': ['systematic-debugging'],
  'cursor/plugins': ['unslop', 'thermo-nuclear-code-quality-review'],
  'affaan-m/ecc': ['react-patterns', 'accessibility'],
  'mattpocock/skills': ['pr', 'grilling', 'grill-me', 'handoff'],
  'vercel-labs/agent-skills': ['vercel-react-best-practices'],
  'callstackincubator/voltra': ['voltra'],
  'danyuchn/asd-ste100-skill': ['asd-ste100'],
  'emilkowalski/skills': ['emil-design-eng', 'apple-design'],
};

const USAGE = `Usage: kriptonian-agentic                    pick from a menu
       kriptonian-agentic --all              install everything
       kriptonian-agentic caveman unslop     install only these
       kriptonian-agentic --except voltra    install everything but these
       kriptonian-agentic --list             show the skills and their sources`;

const all = Object.values(SOURCES).flat();
const skillsDir = join(process.env.CLAUDE_CONFIG_DIR || join(homedir(), '.claude'), 'skills');
const isInstalled = (name) => existsSync(join(skillsDir, name));

function fail(message) {
  console.error(message);
  process.exit(2);
}

function readArgs() {
  const boolean = { type: 'boolean' };
  try {
    return parseArgs({
      allowPositionals: true,
      options: { all: boolean, except: boolean, list: boolean, help: { ...boolean, short: 'h' } },
    });
  } catch (error) {
    return fail(`${error.message}\n\n${USAGE}`);
  }
}

async function pickFromMenu() {
  if (!process.stdin.isTTY || !process.stdout.isTTY) fail(USAGE);
  intro('Kriptonian skills');
  const picked = await multiselect({
    message: 'Which skills do you want to install?',
    options: Object.entries(SOURCES).flatMap(([source, names]) =>
      names.map((name) => ({
        value: name,
        label: isInstalled(name) ? `${name} (installed)` : name,
        hint: source,
      })),
    ),
    initialValues: all.filter((name) => !isInstalled(name)),
    required: false,
  });
  if (isCancel(picked)) {
    cancel('Nothing installed.');
    process.exit(0);
  }
  return picked;
}

function install(picked) {
  const failed = [];
  for (const [source, names] of Object.entries(SOURCES)) {
    const wanted = names.filter((name) => picked.includes(name));
    if (!wanted.length) continue;
    log.step(`${source}: ${wanted.join(', ')}`);
    const args = ['-y', '--package=skills@latest', 'skills', 'add', source, '--skill', ...wanted, '-g', '-a', 'claude-code', '-y'];
    const { status } = spawnSync('npx', args, {
      stdio: ['ignore', 'inherit', 'inherit'],
      shell: process.platform === 'win32',
    });
    if (status !== 0) failed.push(source);
  }
  return failed;
}

const { values, positionals } = readArgs();
if (values.help) {
  console.log(USAGE);
  process.exit(0);
}
if (values.list) {
  for (const [source, names] of Object.entries(SOURCES)) {
    for (const name of names) console.log(`${name}\t${source}${isInstalled(name) ? '\tinstalled' : ''}`);
  }
  process.exit(0);
}

const unknown = positionals.filter((name) => !all.includes(name));
if (unknown.length) fail(`Unknown skill: ${unknown.join(', ')} (see --list)`);
if (values.all && (values.except || positionals.length)) fail(USAGE);
if (values.except && !positionals.length) fail(USAGE);

let picked;
if (values.all) picked = all;
else if (values.except) picked = all.filter((name) => !positionals.includes(name));
else if (positionals.length) picked = positionals;
else picked = await pickFromMenu();

const failed = install(picked);
if (failed.length) {
  log.error(`Failed: ${failed.join(', ')}`);
  process.exit(1);
}
outro(picked.length ? 'Done. Restart Claude Code to use the new skills.' : 'Nothing selected.');
