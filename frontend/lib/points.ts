/**
 * Breaks a paragraph into short points for a bulleted list: at line breaks, existing bullets, semicolons and
 * the ends of sentences (. । ? !). A full stop inside a number ("Rs 2.5 lakh") does not split.
 */
export function toPoints(text: string | null | undefined, max = 8): string[] {
  if (!text) return []
  const parts = text
    .replace(/\r/g, '')
    .split(/\n+|[•●▪◦]|;\s+|(?<=[.!?।])\s+(?=\S)/u)
    .map((p) => p.replace(/^\s*(?:[-–—*]|\d+[).])\s+/u, '').replace(/[.;,।]\s*$/u, '').trim())
    .filter((p) => p.length > 1)
  return [...new Set(parts)].slice(0, max)
}
