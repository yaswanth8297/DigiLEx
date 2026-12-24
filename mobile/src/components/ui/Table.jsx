export default function Table({ columns = [], rows = [], rowKey = "id", emptyMessage, className = "" }) {
  return (
    <div className={`overflow-x-auto rounded-card border border-line bg-surface shadow-soft ${className}`}>
      <table className="w-full border-collapse text-left text-sm">
        <thead>
          <tr className="border-b border-line bg-sunken">
            {columns.map((col) => (
              <th
                key={col.key}
                scope="col"
                className="px-4 py-3 text-xs font-semibold uppercase tracking-wide text-ink-2"
              >
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 ? (
            <tr>
              <td colSpan={Math.max(1, columns.length)} className="px-4 py-8 text-center text-ink-3">
                {emptyMessage}
              </td>
            </tr>
          ) : (
            rows.map((row, idx) => (
              <tr
                key={row[rowKey] ?? idx}
                className={`border-b border-line last:border-b-0 ${idx % 2 === 1 ? "bg-sunken/40" : "bg-surface"}`}
              >
                {columns.map((col) => (
                  <td key={col.key} className="px-4 py-3 align-top text-ink">
                    {col.render ? col.render(row) : row[col.key]}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
