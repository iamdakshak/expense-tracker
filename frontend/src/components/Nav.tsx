import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';

export default function Nav() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate('/login');
  }

  const linkClass = ({ isActive }: { isActive: boolean }) =>
    'nav-link' + (isActive ? ' active' : '');

  return (
    <nav className="navbar navbar-expand navbar-dark bg-dark">
      <div className="container">
        <NavLink className="navbar-brand" to="/dashboard">
          💸 Expense Tracker
        </NavLink>
        <ul className="navbar-nav me-auto">
          <li className="nav-item">
            <NavLink className={linkClass} to="/dashboard">Dashboard</NavLink>
          </li>
          <li className="nav-item">
            <NavLink className={linkClass} to="/expenses">Expenses</NavLink>
          </li>
          <li className="nav-item">
            <NavLink className={linkClass} to="/categories">Categories</NavLink>
          </li>
        </ul>
        <span className="text-light me-3">{user?.username}</span>
        <button className="btn btn-outline-light btn-sm" onClick={handleLogout}>
          Logout
        </button>
      </div>
    </nav>
  );
}
