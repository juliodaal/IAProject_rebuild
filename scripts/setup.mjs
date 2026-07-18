#!/usr/bin/env node
// One-time setup: check Node, create the Python venv, install both apps' deps.
import { execSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const backend = path.join(root, 'backend')
const venv = path.join(backend, '.venv')
const py = process.platform === 'win32'
  ? path.join(venv, 'Scripts', 'python.exe')
  : path.join(venv, 'bin', 'python')

const run = (cmd, cwd = root) => {
  console.log(`\x1b[36m➜ ${cmd}\x1b[0m`)
  execSync(cmd, { cwd, stdio: 'inherit' })
}

const major = Number(process.versions.node.split('.')[0])
if (major < 20) {
  console.error(`Node 20+ required (you have ${process.versions.node})`)
  process.exit(1)
}

const pythonCmd = process.platform === 'win32' ? 'python' : 'python3'
try {
  execSync(`${pythonCmd} --version`, { stdio: 'pipe' })
} catch {
  console.error('Python 3.12+ is required but was not found on PATH.')
  process.exit(1)
}

console.log('\n— Python backend —')
if (!existsSync(venv)) run(`${pythonCmd} -m venv .venv`, backend)
run(`"${py}" -m pip install --upgrade pip -q`, backend)
run(`"${py}" -m pip install -r requirements.txt -q`, backend)

console.log('\n— Frontend —')
run('npm install --no-fund --no-audit', path.join(root, 'frontend'))

console.log('\n— Root orchestration —')
run('npm install --no-fund --no-audit', root)

console.log('\n\x1b[32m✔ Setup complete. Run: npm run dev\x1b[0m')
