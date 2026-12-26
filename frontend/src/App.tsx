import {
  BrowserRouter,
  Navigate,
  NavLink,
  Route,
  Routes,
} from 'react-router-dom'
import './App.css'

const navigationItems = [
  { label: 'Dashboard', path: '/dashboard' },
  { label: 'Tickets', path: '/tickets' },
  { label: 'Customers', path: '/customers' },
  { label: 'Settings', path: '/settings' },
]

function DashboardLayout() {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">T</div>
          <h1>TicketPilot</h1>
        </div>

        <div className="workspace-label">WORKSPACE</div>

        <nav aria-label="Main navigation" className="sidebar-nav">
          {navigationItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                isActive ? 'nav-link active' : 'nav-link'
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="agent-avatar">SA</div>
          <div className="agent-info">
            <strong>Support Agent</strong>
            <span>Agent workspace</span>
          </div>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="breadcrumb">Workspace / Support</div>
          <div className="topbar-actions">
            <span className="status-indicator">Online</span>
            <button className="profile-button" type="button">
              SA
            </button>
          </div>
        </header>

        <main className="page-content">
          <Routes>
            <Route
              path="/dashboard"
              element={
                <>
                  <h2>Dashboard</h2>
                  <p className="page-description">
                    Welcome to your support workspace.
                  </p>
                </>
              }
            />
            <Route
              path="/tickets"
              element={<h2>Tickets</h2>}
            />
            <Route
              path="/customers"
              element={<h2>Customers</h2>}
            />
            <Route
              path="/settings"
              element={<h2>Settings</h2>}
            />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </main>
      </div>
    </div>
  )
}

function App() {
  return (
    <BrowserRouter>
      <DashboardLayout />
    </BrowserRouter>
  )
}

export default App