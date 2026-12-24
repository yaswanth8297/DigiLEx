import { useQuery } from "@tanstack/react-query";
import ErrorState from "../components/ErrorState.jsx";
import LoadingState from "../components/LoadingState.jsx";
import { Card, PageHeader, Stat } from "../components/ui/index.js";
import { adminRequest } from "./adminApi.js";

function SvgBarChart({ title, series = [], labelKey = "day", valueKey = "count" }) {
  const maxVal = Math.max(1, ...series.map((d) => Number(d[valueKey] || 0)));
  const width = 420;
  const height = 140;
  const barW = series.length > 0 ? Math.max(4, Math.floor((width - 20) / series.length) - 2) : 10;

  return (
    <Card module="admin" className="p-4">
      <h2 className="text-sm font-semibold text-admin-800">{title}</h2>
      {series.length === 0 ? (
        <p className="py-10 text-center text-xs text-ink-3">No data yet</p>
      ) : (
        <svg viewBox={`0 0 ${width} ${height + 24}`} className="mt-3 w-full" role="img" aria-label={title}>
          {series.map((item, idx) => {
            const val = Number(item[valueKey] || 0);
            const h = Math.round((val / maxVal) * (height - 16));
            const x = 10 + idx * ((width - 20) / series.length);
            const y = height - h;
            return (
              <g key={idx}>
                <rect x={x} y={y} width={barW} height={Math.max(2, h)} rx="2" className="fill-admin-800" />
                <title>{`${item[labelKey]}: ${val}`}</title>
              </g>
            );
          })}
          <line x1="8" y1={height} x2={width - 8} y2={height} className="stroke-line" strokeWidth="1" />
          <text x="10" y={height + 16} className="fill-ink-3 text-[10px]">
            {String(series[0]?.[labelKey] || "").slice(5)}
          </text>
          <text x={width - 10} y={height + 16} textAnchor="end" className="fill-ink-3 text-[10px]">
            {String(series[series.length - 1]?.[labelKey] || "").slice(5)}
          </text>
        </svg>
      )}
    </Card>
  );
}

export default function AdminDashboardPage() {
  const metricsQuery = useQuery({
    queryKey: ["admin-metrics"],
    queryFn: () => adminRequest("/admin/metrics"),
  });

  if (metricsQuery.isLoading) return <LoadingState />;
  if (metricsQuery.isError) {
    return <ErrorState message={metricsQuery.error.message} onRetry={() => metricsQuery.refetch()} />;
  }

  const m = metricsQuery.data || {};
  const byRole = m.users_by_role || {};
  const totalUsers = Object.values(byRole).reduce((a, b) => a + Number(b || 0), 0);
  const roleSeries = Object.entries(byRole).map(([role, count]) => ({ day: role, count }));

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        module="admin"
        title="Admin Dashboard"
        subtitle="Aggregate platform health and usage metrics (metadata only, zero document text)."
      />

      <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
        <Stat module="admin" label="Total users" value={totalUsers} />
        <Stat module="admin" label="Failed jobs" value={m.failed_jobs ?? 0} />
        <Stat module="admin" label="Queue depth" value={m.queue_depth ?? 0} />
        <Stat
          module="admin"
          label="Median / p95 time"
          value={`${m.median_processing_seconds ?? "—"}s / ${m.p95_processing_seconds ?? "—"}s`}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <SvgBarChart title="Users by role" series={roleSeries} labelKey="day" valueKey="count" />
        <SvgBarChart title="New users per day (30d)" series={m.new_users_per_day || []} />
        <SvgBarChart title="Documents processed per day" series={m.documents_processed_per_day || []} />
        <SvgBarChart title="Questions answered per day" series={m.questions_per_day || []} />
        <SvgBarChart title="LLM calls per day" series={m.llm_usage_per_day || []} valueKey="calls" />
        <SvgBarChart title="LLM estimated cost (USD)" series={m.llm_usage_per_day || []} valueKey="estimated_cost" />
      </div>
    </div>
  );
}
