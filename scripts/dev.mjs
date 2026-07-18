#!/usr/bin/env node
// Dev bootstrap: configure the AI-chat provider/key (console, before startup),
// then start backend (:8000) and frontend (:5173) together.
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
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

const PROVIDERS = [
  { id: '1', name: 'OpenAI', model: 'gpt-4o-mini', baseUrl: '', keyHint: 'sk-…  (platform.openai.com/api-keys)' },
  { id: '2', name: 'Groq', model: 'llama-3.3-70b-versatile', baseUrl: 'https://api.groq.com/openai/v1', keyHint: 'gsk_… (console.groq.com — free tier)' },
  { id: '3', name: 'OpenRouter', model: 'openai/gpt-4o-mini', baseUrl: 'https://openrouter.ai/api/v1', keyHint: 'sk-or-… (openrouter.ai/keys)' },
  { id: '4', name: 'DeepSeek', model: 'deepseek-chat', baseUrl: 'https://api.deepseek.com', keyHint: 'sk-… (platform.deepseek.com)' },
]

const readEnv = () => {
  if (!existsSync(envFile)) return {}
  const out = {}
  for (const line of readFileSync(envFile, 'utf8').split('\n')) {
    const m = line.match(/^([A-Z_]+)=(.*)$/)
    if (m) out[m[1]] = m[2].trim()
  }
  return out
}

const writeEnv = (vars) => {
  // Never write empty optional vars: an empty OPENAI_BASE_URL in the env
  // breaks the OpenAI SDK (it uses "" as the request base URL).
  const lines = Object.entries(vars)
    .filter(([k, v]) => k === 'OPENAI_API_KEY' || (v && String(v).trim()))
    .map(([k, v]) => `${k}=${v ?? ''}`)
  writeFileSync(envFile, lines.join('\n') + '\n')
}

const env = readEnv()
const hasKey = Boolean(env.OPENAI_API_KEY)

if (!hasKey && process.stdin.isTTY) {
  const rl = readline.createInterface({ input: process.stdin, output: process.stdout })
  console.log('\n\x1b[35m── AI chat setup ──\x1b[0m')
  console.log('The chat panel needs an LLM API key (any OpenAI-compatible provider).')
  console.log('The key is saved to backend/.env, which is gitignored.\n')
  for (const p of PROVIDERS) console.log(`  [${p.id}] ${p.name.padEnd(11)} ${p.model}`)
  console.log('  [Enter] Skip — play without AI chat\n')

  const choice = (await rl.question('Choose a provider [1-4, Enter to skip]: ')).trim()
  const provider = PROVIDERS.find((p) => p.id === choice)

  if (!provider) {
    rl.close()
    writeEnv({ OPENAI_API_KEY: '' })
    console.log('\x1b[33m➜ Skipped — AI chat disabled. Run `npm run dev` again anytime to configure it.\x1b[0m')
  } else {
    const key = (await rl.question(`${provider.name} API key  ${provider.keyHint}\n> `)).trim()
    let model = provider.model
    const customModel = (
      await rl.question(`Model [Enter = ${provider.model}]: `)
    ).trim()
    if (customModel) model = customModel
    rl.close()
    writeEnv({ OPENAI_API_KEY: key, OPENAI_BASE_URL: provider.baseUrl, CHAT_MODEL: model })
    console.log(
      key
        ? `\x1b[32m✔ ${provider.name} configured (${model}) → backend/.env\x1b[0m`
        : '\x1b[33m➜ Empty key — AI chat disabled. Run `npm run dev` again to retry.\x1b[0m',
    )
  }
} else if (!hasKey) {
  if (!existsSync(envFile)) writeEnv({ OPENAI_API_KEY: '' })
  console.log('\x1b[33m➜ No API key configured (non-interactive run): AI chat disabled.\x1b[0m')
} else {
  console.log(`\x1b[32m✔ AI chat configured (${env.CHAT_MODEL || 'gpt-4o-mini'})\x1b[0m`)
}

console.log('\n\x1b[36m➜ Starting backend :8000 and frontend :5173 …\x1b[0m')
console.log('\x1b[32m➜ Open http://localhost:5173\x1b[0m\n')

// concurrently Node API (not the CLI): per-command cwd keeps the commands free
// of absolute paths, which break shell quoting when the repo path has spaces.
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
