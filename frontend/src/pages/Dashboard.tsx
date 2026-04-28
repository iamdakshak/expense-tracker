import { useEffect, useMemo, useState } from 'react';
import { Doughnut } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  ArcElement,
  Tooltip,
  Legend,
} from 'chart.js';
import { api, MonthlySummary } from '../api/client';

ChartJS.register(ArcElement, Tooltip, Legend);

function currentMonth() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`;
}

const FALLBACK_COLORS = ['#0d6efd', '#dc3545', '#ffc107', '#198754', '#6f42c1', '#fd7e14', '#20c997'];

export default function Dashboard() {
  const [month, setMonth] = useState(currentMonth());
  const [summary, setSummary] = useState<MonthlySummary | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    api<MonthlySummary>('/api/expenses/summary', { query: { month } })
      .then((s) => { if (!cancelled) setSummary(s); })
      .catch((e) => { if (!cancelled) setError(e.message ?? 'Failed to load summary'); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [month]);

  const chartData = useMemo(() => {
    const labels = summary?.byCategory.map((b) => b.categoryName) ?? [];
    const data = summary?.byCategory.map((b) => b.total) ?? [];
    const colors =
      summary?.byCategory.map((b, i) => b.color || FALLBACK_COLORS[i % FALLBACK_COLORS.length]) ?? [];
    return {
      labels,
      datasets: [{ data, backgroundColor: colors, borderWidth: 0 }],
    };
  }, [summary]);

  return (
    <>
      <div className="d-flex align-items-center justify-content-between mb-4">
        <h2 className="mb-0">Dashboard</h2>
        <div>
          <label className="form-label me-2 mb-0">Month</label>
          <input
            type="month"
            className="form-control d-inline-block"
            style={{ width: 'auto' }}
            value={month}
            onChange={(e) => setMonth(e.target.value)}
          />
        </div>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}
      {loading && <div className="text-muted">Loading…</div>}

      {summary && (
        <div className="row g-4">
          <div className="col-md-5">
            <div className="card shadow-sm h-100">
              <div className="card-body">
                <h6 className="text-muted">Total spent</h6>
                <h2 className="display-6">${Number(summary.total).toFixed(2)}</h2>
                <p className="text-muted mb-0">in {summary.month}</p>
              </div>
            </div>
          </div>
          <div className="col-md-7">
            <div className="card shadow-sm h-100">
              <div className="card-body">
                <h6 className="text-muted mb-3">By category</h6>
                {summary.byCategory.length === 0 ? (
                  <p className="text-muted mb-0">No expenses yet for this month.</p>
                ) : (
                  <div style={{ maxHeight: 320 }}>
                    <Doughnut
                      data={chartData}
                      options={{ maintainAspectRatio: false, plugins: { legend: { position: 'right' } } }}
                    />
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
