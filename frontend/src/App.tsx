
import { useState } from 'react'
import {
  BrowserRouter,
  Navigate,
  NavLink,
  Route,
  Routes,
} from 'react-router-dom'
import DashboardPage from './features/dashboard/DashboardPage'
import LoginPage from './features/auth/LoginPage'
import TicketsPage from './features/tickets/TicketsPage'
import TicketDetailPage from './features/tickets/details/TicketDetailPage'
import CustomersPage from './features/customers/CustomersPage'
import CustomerDetailPage from './features/customers/CustomerDetailPage'
import HomePage from './features/home/HomePage'
import './App.css'

interface DashboardLayoutProps {
  accessToken: string
  onLogout: () => void
}

const navigationItems = [
  { label: 'Dashboard', path: '/dashboard' },
  { label: 'Tickets', path: '/tickets' },
  { label: 'Customers', path: '/customers' },
  { label: 'Settings', path: '/settings' },
]

function DashboardLayout({
  accessToken,
  onLogout,
}: DashboardLayoutProps) {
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

            <button
              className="logout-button"
              type="button"
              onClick={onLogout}
            >
              Sign out
            </button>
          </div>
        </header>

        <main className="page-content">
          <Routes>
            <Route
              path="/dashboard"
              element={<DashboardPage accessToken={accessToken} />}
            />

            <Route
              path="/tickets"
              element={<TicketsPage accessToken={accessToken} />}
            />

            <Route
              path="/tickets/:ticketId"
              element={<TicketDetailPage accessToken={accessToken} />}
            />

            <Route
              path="/customers/:customerId"
              element={<CustomerDetailPage accessToken={accessToken} />}
            />

            <Route
              path="/customers"
              element={<CustomersPage accessToken={accessToken} />}
            />

            <Route
              path="/settings"
              element={<h2>Settings</h2>}
            />

            <Route
              path="*"
              element={<Navigate to="/dashboard" replace />}
            />
          </Routes>
        </main>
      </div>
    </div>
  )
}

function App() {
  const [accessToken, setAccessToken] = useState<string | null>(null)

  return (
    <BrowserRouter>
      {accessToken ? (
        <DashboardLayout
          accessToken={accessToken}
          onLogout={() => setAccessToken(null)}
        />
      ) : (
        <Routes>
          <Route path="/" element={<HomePage />} />

          <Route
            path="/login"
            element={<LoginPage onLoginSuccess={setAccessToken} />}
          />

          <Route
            path="*"
            element={<Navigate to="/login" replace />}
          />
        </Routes>
      )}
    </BrowserRouter>
  )
}

export default App
