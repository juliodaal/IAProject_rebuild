#!/usr/bin/env node
// Dev bootstrap: ensure the OpenAI key (first run only, optional), then start
// backend (:8000) and frontend (:5173) together.
import { existsSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import readline from 'node:readline/promises'
import { fileURLToPath } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const backend = path.join(root, 'backend')
const envFile = path.join(backend, '.env')
const py = process.platform === 'win32'
  ? path.join(backend, '.venv', 'Scripts', 'python.exe')
  : path.join(backend, '.venv', 'bin', 'python')

if (!existsSync(py)) {
  console.error('Backend venv not found — run `npm run setup` first.')
  process.exit(1)
}

// Prompt only on first run (no .env yet) and only when a human is attached.
// An empty OPENAI_API_KEY in .env means "user chose to skip" — don't nag again.
if (!existsSync(envFile) && !process.stdin.isTTY) {
  writeFileSync(envFile, 'OPENAI_API_KEY=\n')
  console.log('\x1b[33m➜ Non-interactive run: created backend/.env without a key (AI chat disabled).\x1b[0m')
}
if (!existsSync(envFile)) {
  const rl = readline.createInterface({ input: process.stdin, output: process.stdout })
  console.log('\n\x1b[35m── AI chat setup (optional) ──\x1b[0m')
  const key = (
    await rl.question(
      'Paste your OpenAI API key (saved to backend/.env, which is gitignored).\n' +
        'Press Enter to skip — the game works fully without it, only the AI chat is disabled:\n> ',
    )
  ).trim()
  rl.close()
  writeFileSync(envFile, `OPENAI_API_KEY=${key}\n`)
  console.log(
    key
      ? '\x1b[32m✔ Key saved to backend/.env\x1b[0m'
      : '\x1b[33m➜ Skipped — AI chat will show as disabled. Add the key to backend/.env anytime.\x1b[0m',
  )
}

console.log('\n\x1b[36m➜ Starting backend :8000 and frontend :5173 …\x1b[0m')
console.log('\x1b[32m➜ Open http://localhost:5173\x1b[0m\n')

// Node API (not the CLI): per-command cwd keeps the commands free of absolute
// paths, which breaks shell quoting when the repo path contains spaces.
const { default: concurrently } = await import('concurrently')
const pyRel = process.platform === 'win32'
  ? '.venv\\Scripts\\python.exe'
  : '.venv/bin/python'

const { result } = concurrently(
  [
    {
      command: `${pyRel} -m uvicorn app.main:app --port 8000`,
      name: 'api',
      cwd: backend,
      prefixColor: 'cyan',
    },
    {
      command: 'npm run dev',
      name: 'web',
      cwd: path.join(root, 'frontend'),
      prefixColor: 'magenta',
    },
  ],
  { killOthers: ['failure', 'success'] },
)

result.then(
  () => process.exit(0),
  () => process.exit(1),
)
