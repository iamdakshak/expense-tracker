import { FormEvent, useEffect, useState } from 'react';
import { api, Category } from '../api/client';

const DEFAULT_COLOR = '#0d6efd';

export default function Categories() {
  const [items, setItems] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [name, setName] = useState('');
  const [color, setColor] = useState(DEFAULT_COLOR);
  const [editingId, setEditingId] = useState<number | null>(null);

  async function load() {
    try {
      setLoading(true);
      setItems(await api<Category[]>('/api/categories'));
      setError(null);
    } catch (e: any) {
      setError(e.message ?? 'Failed to load categories');
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  function reset() {
    setName('');
    setColor(DEFAULT_COLOR);
    setEditingId(null);
  }

  async function save(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const body = { name, color };
      if (editingId == null) {
        await api<Category>('/api/categories', { method: 'POST', body });
      } else {
        await api<Category>(`/api/categories/${editingId}`, { method: 'PUT', body });
      }
      reset();
      load();
    } catch (e: any) {
      setError(e.message ?? 'Save failed');
    }
  }

  async function remove(id: number) {
    if (!confirm('Delete this category? Existing expenses will keep the reference.')) return;
    await api(`/api/categories/${id}`, { method: 'DELETE' });
    load();
  }

  function edit(c: Category) {
    setEditingId(c.id);
    setName(c.name);
    setColor(c.color || DEFAULT_COLOR);
  }

  return (
    <>
      <h2 className="mb-4">Categories</h2>
      {error && <div className="alert alert-danger">{error}</div>}

      <div className="row g-4">
        <div className="col-md-4">
          <div className="card shadow-sm">
            <div className="card-body">
              <h5>{editingId ? 'Edit category' : 'New category'}</h5>
              <form onSubmit={save}>
                <div className="mb-3">
                  <label className="form-label">Name</label>
                  <input
                    className="form-control"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    maxLength={60}
                    required
                  />
                </div>
                <div className="mb-3">
                  <label className="form-label">Color</label>
                  <input
                    type="color"
                    className="form-control form-control-color"
                    value={color}
                    onChange={(e) => setColor(e.target.value)}
                  />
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
          <div className="card shadow-sm">
            <div className="card-body">
              {loading ? (
                <p className="text-muted mb-0">Loading…</p>
              ) : items.length === 0 ? (
                <p className="text-muted mb-0">No categories yet.</p>
              ) : (
                <table className="table align-middle mb-0">
                  <thead>
                    <tr>
                      <th>Color</th>
                      <th>Name</th>
                      <th style={{ width: 160 }}></th>
                    </tr>
                  </thead>
                  <tbody>
                    {items.map((c) => (
                      <tr key={c.id}>
                        <td>
                          <span
                            style={{
                              display: 'inline-block',
                              width: 24,
                              height: 24,
                              borderRadius: 4,
                              backgroundColor: c.color || '#888',
                            }}
                          />
                        </td>
                        <td>{c.name}</td>
                        <td className="text-end">
                          <button className="btn btn-sm btn-outline-primary me-2" onClick={() => edit(c)}>
                            Edit
                          </button>
                          <button className="btn btn-sm btn-outline-danger" onClick={() => remove(c.id)}>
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
