import { execFileSync } from 'node:child_process'
import { join, resolve } from 'node:path'

export const GENERATED = resolve(__dirname, '.generated')

/** Draws the synthetic documents before the tests run. */
export default function globalSetup() {
  const root = resolve(__dirname, '..')
  execFileSync(process.execPath, [join(root, 'node_modules', 'tsx', 'dist', 'cli.mjs'), join(__dirname, 'make-fixtures.mjs'), GENERATED], { cwd: root, stdio: 'inherit' })
}
