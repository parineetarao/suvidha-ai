/**
 * Runs vitest from the true spelling of this folder. VS Code terminals on Windows may start in
 * "c:\..." instead of "C:\...", which makes vitest load itself twice and fail.
 */
import { spawnSync } from 'node:child_process'
import { realpathSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = realpathSync.native(fileURLToPath(new URL('..', import.meta.url)))
const args = [join(root, 'node_modules', 'vitest', 'vitest.mjs'), 'run', ...process.argv.slice(2)]
process.exit(spawnSync(process.execPath, args, { cwd: root, stdio: 'inherit' }).status ?? 1)
