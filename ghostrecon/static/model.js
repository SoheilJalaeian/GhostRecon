// Match endpoints first, then pair identical names to handle shared listeners.
// A PID changing across restarts is not by itself a change in ownership.
export function compare(before, after) {
  const groups = new Map();
  for (const [side, rows] of [before, after].entries()) {
    for (const row of rows) {
      const key = JSON.stringify([row.family, row.address, row.port]);
      if (!groups.has(key)) groups.set(key, [[], []]);
      groups.get(key)[side].push(row);
    }
  }
  const changes = [];
  for (const [old, current] of groups.values()) {
    const remaining = current.filter(row => {
      const i = old.findIndex(other => other.process === row.process);
      if (i < 0) return true;
      old.splice(i, 1);
      return false;
    });
    for (const row of remaining) {
      const previous = old.shift();
      changes.push(previous
        ? {...row, change: "Owner changed", previous: previous.process}
        : {...row, change: "Added"});
    }
    for (const row of old) changes.push({...row, change: "Removed"});
  }
  return changes;
}

export function selectRows(rows, {scope, family, search, sort, ascending}) {
  const query = search.trim().toLowerCase();
  const collator = new Intl.Collator(undefined, {numeric: true, sensitivity: "base"});
  return rows.filter(row =>
    (!scope || row.scope === scope) && (!family || row.family === family) &&
    Object.values(row).some(value => String(value ?? "").toLowerCase().includes(query))
  ).sort((a, b) => collator.compare(a[sort] ?? "", b[sort] ?? "") * (ascending ? 1 : -1));
}

export function csv(rows, columns) {
  function quote(value) {
    let cell = String(value ?? "");
    if (/^\s*[=+@-]|^[\t\r\n]/.test(cell)) cell = "'" + cell;
    return '"' + cell.replaceAll('"', '""') + '"';
  }
  return [columns, ...rows.map(row => columns.map(col => row[col]))]
    .map(row => row.map(quote).join(",")).join("\r\n");
}
