/* The visible link a job page offers to its form; Python opens its address and never clicks it. */
() => {
  const words = /^(apply|apply now|apply here|apply online|apply for (this )?(job|position|role)|jetzt bewerben|bewerben|postuler|candidater)$/i;
  // A button's text can change once used ("Apply again"); its accessible name names the job.
  const named = /^(apply for|bewerben als|postuler)\b/i;
  for (const a of document.querySelectorAll("a[href]")) {
    const label = (a.innerText || "").replace(/\s+/g, " ").trim();
    const name = (a.getAttribute("aria-label") || a.getAttribute("title") || "").trim();
    if (!(words.test(label) || named.test(name)) || a.closest("form") || a.getClientRects().length === 0) continue;
    if (/^https?:/.test(a.href)) return a.href;
  }
  return null;
}
