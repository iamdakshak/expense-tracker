import { FormEvent, useEffect, useState } from 'react';
import { api, Category, Expense } from '../api/client';

function today(): string {
  return new Date().toISOString().slice(0, 10);
}

export default function Expenses() {
  const [items, setItems] = useState<Expense[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [from, setFrom] = useState('');
  const [to, setTo] = useState('');
  const [categoryFilter, setCategoryFilter] = useState<string>('');

  const [editingId, setEditingId] = useState<number | null>(null);
  const [amount, setAmount] = useState('');
  const [description, setDescription] = useState('');
  const [date, setDate] = useState(today());
  const [categoryId, setCategoryId] = useState<string>('');

  async function load() {
    try {
      setLoading(true);
      const [exp, cats] = await Promise.all([
        api<Expense[]>('/api/expenses', {
          query: { from, to, categoryId: categoryFilter },
        }),
        api<Category[]>('/api/categories'),
      ]);
      setItems(exp);
      setCategories(cats);
      setError(null);
    } catch (e: any) {
      setError(e.message ?? 'Failed to load expenses');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, [from, to, categoryFilter]);

  function reset() {
    setEditingId(null);
    setAmount('');
    setDescription('');
    setDate(today());
    setCategoryId('');
  }

  async function save(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const body = {
        amount: Number(amount),
        description: description || null,
        date,
        categoryId: categoryId ? Number(categoryId) : null,
      };
      if (editingId == null) {
        await api<Expense>('/api/expenses', { method: 'POST', body });
      } else {
        await api<Expense>(`/api/expenses/${editingId}`, { method: 'PUT', body });
      }
      reset();
      load();
    } catch (e: any) {
      setError(e.message ?? 'Save failed');
    }
  }

  function edit(ex: Expense) {
    setEditingId(ex.id);
    setAmount(String(ex.amount));
    setDescription(ex.description ?? '');
    setDate(ex.date);
    setCategoryId(ex.categoryId ? String(ex.categoryId) : '');
  }

  async function remove(id: number) {
    if (!confirm('Delete this expense?')) return;
    await api(`/api/expenses/${id}`, { method: 'DELETE' });
    load();
  }

  return (
    <>
      <h2 className="mb-4">Expenses</h2>
      {error && <div className="alert alert-danger">{error}</div>}

      <div className="row g-4">
        <div className="col-md-4">
          <div className="card shadow-sm">
            <div className="card-body">
              <h5>{editingId ? 'Edit expense' : 'New expense'}</h5>
              <form onSubmit={save}>
                <div className="mb-3">
                  <label className="form-label">Amount</label>
                  <input
                    type="number"
                    step="0.01"
                    min="0.01"
                    className="form-control"
                    value={amount}
                    onChange={(e) => setAmount(e.target.value)}
                    required
                  />
                </div>
                <div className="mb-3">
                  <label className="form-label">Description</label>
                  <input
                    className="form-control"
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    maxLength={255}
                  />
                </div>
                <div className="mb-3">
                  <label className="form-label">Date</label>
                  <input
                    type="date"
                    className="form-control"
                    value={date}
                    onChange={(e) => setDate(e.target.value)}
                    required
                  />
                </div>
                <div className="mb-3">
                  <label className="form-label">Category</label>
                  <select
                    className="form-select"
                    value={categoryId}
                    onChange={(e) => setCategoryId(e.target.value)}
                  >
                    <option value="">— Uncategorized —</option>
                    {categories.map((c) => (
                      <option key={c.id} value={c.id}>{c.name}</option>
                    ))}
                  </select>
                </div>
                <button className="btn btn-primary me-2" type="submit">
                  {editingId ? 'Update' : 'Add'}
                </button>
                {editingId && (
                  <button className="btn btn-outline-secondary" type="button" onClick={reset}>
                    Cancel
                  </button>
                )}
              </form>
            </div>
          </div>
        </div>

        <div className="col-md-8">
          <div className="card shadow-sm mb-3">
            <div className="card-body">
              <div className="row g-2 align-items-end">
                <div className="col">
                  <label className="form-label">From</label>
                  <input type="date" className="form-control" value={from} onChange={(e) => setFrom(e.target.value)} />
                </div>
                <div className="col">
                  <label className="form-label">To</label>
                  <input type="date" className="form-control" value={to} onChange={(e) => setTo(e.target.value)} />
                </div>
                <div className="col">
                  <label className="form-label">Category</label>
                  <select
                    className="form-select"
                    value={categoryFilter}
                    onChange={(e) => setCategoryFilter(e.target.value)}
                  >
                    <option value="">All</option>
                    {categories.map((c) => (
                      <option key={c.id} value={c.id}>{c.name}</option>
                    ))}
                  </select>
                </div>
                <div className="col-auto">
                  <button
                    className="btn btn-outline-secondary"
                    onClick={() => { setFrom(''); setTo(''); setCategoryFilter(''); }}
                  >
                    Clear
                  </button>
                </div>
              </div>
            </div>
          </div>

          <div className="card shadow-sm">
            <div className="card-body">
              {loading ? (
                <p className="text-muted mb-0">Loading…</p>
              ) : items.length === 0 ? (
                <p className="text-muted mb-0">No expenses match the current filter.</p>
              ) : (
                <table className="table align-middle mb-0">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Description</th>
                      <th>Category</th>
                      <th className="text-end">Amount</th>
                      <th style={{ width: 160 }}></th>
                    </tr>
                  </thead>
                  <tbody>
                    {items.map((ex) => (
                      <tr key={ex.id}>
                        <td>{ex.date}</td>
                        <td>{ex.description}</td>
                        <td>{ex.categoryName ?? <span className="text-muted">Uncategorized</span>}</td>
                        <td className="text-end">${Number(ex.amount).toFixed(2)}</td>
                        <td className="text-end">
                          <button className="btn btn-sm btn-outline-primary me-2" onClick={() => edit(ex)}>
                            Edit
                          </button>
                          <button className="btn btn-sm btn-outline-danger" onClick={() => remove(ex.id)}>
                            Delete
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
