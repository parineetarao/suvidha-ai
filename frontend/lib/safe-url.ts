/**
 * A scheme's website address comes from scraped data. Only http and https
 * addresses may be opened; anything else (javascript:, data:, a bare word)
 * gives an empty string, and the caller hides its link.
 */
export function safeHttpUrl(url: string | null | undefined): string {
  const raw = (url ?? "").trim()
  if (!raw) return ""
  // "www.pmkisan.gov.in/apply" is a web address written without its protocol.
  const candidate = /^[a-z0-9-]+(\.[a-z0-9-]+)+(\/|$)/i.test(raw) ? `https://${raw}` : raw
  try {
    const parsed = new URL(candidate)
    return parsed.protocol === "https:" || parsed.protocol === "http:" ? parsed.href : ""
  } catch {
    return ""
  }
}

/** Where login may send the user back to: a path on this site, never another site. */
export function safeNextPath(next: string | null | undefined): string {
  if (!next || !next.startsWith("/") || next.startsWith("//") || next.includes("\\")) return "/"
  return next
}
