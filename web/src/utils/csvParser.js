/**
 * RFC-4180 aware lightweight CSV parser handling quoted fields and embedded commas.
 */
export function parseCsv(text) {
  const rows = [];
  let row = [];
  let field = '';
  let inQuotes = false;

  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    const next = text[i + 1];

    if (inQuotes) {
      if (ch === '"' && next === '"') {
        field += '"';
        i += 1;
      } else if (ch === '"') {
        inQuotes = false;
      } else {
        field += ch;
      }
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === ',') {
      row.push(field);
      field = '';
    } else if (ch === '\r') {
      // ignore CR
    } else if (ch === '\n') {
      row.push(field);
      if (row.length > 1 || row[0] !== '') {
        rows.push(row);
      }
      row = [];
      field = '';
    } else {
      field += ch;
    }
  }

  if (field.length > 0 || row.length > 0) {
    row.push(field);
    rows.push(row);
  }

  if (rows.length === 0) return [];
  const headers = rows[0].map((h) => h.trim());
  const records = [];

  for (let r = 1; r < rows.length; r += 1) {
    const vals = rows[r];
    if (vals.length === 1 && vals[0].trim() === '') continue;
    const obj = {};
    for (let c = 0; c < headers.length; c += 1) {
      obj[headers[c]] = vals[c] !== undefined ? vals[c].trim() : '';
    }
    records.push(obj);
  }
  return records;
}

export async function fetchCsv(url) {
  if (typeof window !== 'undefined' && window.__INLINE_DATA__ && window.__INLINE_DATA__[url] !== undefined) {
    return parseCsv(window.__INLINE_DATA__[url]);
  }
  const res = await fetch(url);
  if (!res.ok) {
    throw new Error(`Failed to fetch ${url}: HTTP ${res.status}`);
  }
  const text = await res.text();
  return parseCsv(text);
}

export async function fetchJson(url) {
  if (typeof window !== 'undefined' && window.__INLINE_DATA__ && window.__INLINE_DATA__[url] !== undefined) {
    const raw = window.__INLINE_DATA__[url];
    return typeof raw === 'string' ? JSON.parse(raw) : raw;
  }
  const res = await fetch(url);
  if (!res.ok) {
    throw new Error(`Failed to fetch ${url}: HTTP ${res.status}`);
  }
  return res.json();
}
