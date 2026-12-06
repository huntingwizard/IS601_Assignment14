// Shared helpers loaded on every page (see layout.html).

// FastAPI returns `detail` as a string (400/401/404) or a list of objects (422).
function formatDetail(detail, fallback) {
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((d) => String((d && d.msg) || d).replace(/^Value error, /, ''))
      .join('; ');
  }
  return fallback;
}

const NUMBER_RE = /^[+-]?(\d+\.?\d*|\.\d+)(e[+-]?\d+)?$/i;

// Strict parse of "5, 10, 15". Returns { numbers } or { error }.
function parseNumberList(text) {
  const parts = text.split(',').map((p) => p.trim());
  if (parts.length < 2 || parts.some((p) => p === '')) {
    return { error: 'Please enter at least two numbers separated by commas (e.g. 5, 10, 15).' };
  }
  const bad = parts.find((p) => !NUMBER_RE.test(p));
  if (bad !== undefined) {
    return { error: `"${bad}" is not a valid number.` };
  }
  return { numbers: parts.map(Number) };
}