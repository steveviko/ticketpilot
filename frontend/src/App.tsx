
import { useState } from 'react'
import {
  BrowserRouter,
  Navigate,
  NavLink,
  Route,
  Routes,
  useNavigate,
} from 'react-router-dom'

import DashboardPage from './features/dashboard/DashboardPage'
import LoginPage from './features/auth/LoginPage'
import CustomerLoginPage from './features/auth/CustomerLoginPage'
import CustomerRegistrationPage from './features/auth/CustomerRegistrationPage'
import CustomerDashboardPage from './features/customerPortal/CustomerDashboardPage'
import TicketsPage from './features/tickets/TicketsPage'
import TicketDetailPage from './features/tickets/details/TicketDetailPage'
import CustomersPage from './features/customers/CustomersPage'
import CustomerDetailPage from './features/customers/CustomerDetailPage'
import HomePage from './features/home/HomePage'
import TriagePage from './features/triage/TriagePage'
import AssistantWidget from './features/assistant/AssistantWidget'
import type { AssistantRole } from './types/assistant'

import './App.css'

interface DashboardLayoutProps {
  accessToken: string
  onLogout: () => void
}

const navigationItems = [
  { label: 'Dashboard', path: '/dashboard' },
  { label: 'Tickets', path: '/tickets' },
  { label: 'AI Triage', path: '/ai-triage' },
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
              path="/ai-triage"
              element={<TriagePage accessToken={accessToken} />}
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

function AppRoutes() {
  const [agentAccessToken, setAgentAccessToken] = useState<string | null>(
    null,
  )

  const [customerAccessToken, setCustomerAccessToken] = useState<
    string | null
  >(null)

  const navigate = useNavigate()

  function handleAgentLogin(accessToken: string) {
    setCustomerAccessToken(null)
    setAgentAccessToken(accessToken)
    navigate('/dashboard')
  }

  function handleCustomerLogin(accessToken: string) {
    setAgentAccessToken(null)
    setCustomerAccessToken(accessToken)
    navigate('/customer/dashboard')
  }

  function handleCustomerRegistration() {
    navigate('/customer/login')
  }

  function handleAgentLogout() {
    setAgentAccessToken(null)
    navigate('/login')
  }

  function handleCustomerLogout() {
    setCustomerAccessToken(null)
    navigate('/customer/login')
  }

  const role: AssistantRole = agentAccessToken
    ? 'agent'
    : customerAccessToken
      ? 'customer'
      : 'public'

  const assistantAccessToken =
    agentAccessToken ?? customerAccessToken

  return (
    <>
      {agentAccessToken ? (
        <DashboardLayout
          accessToken={agentAccessToken}
          onLogout={handleAgentLogout}
        />
      ) : customerAccessToken ? (
        <Routes>
          <Route
            path="/"
            element={<HomePage isCustomerAuthenticated />}
          />

          <Route
            path="/customer/dashboard"
            element={
              <CustomerDashboardPage
                accessToken={customerAccessToken}
                onLogout={handleCustomerLogout}
              />
            }
          />

          <Route
            path="/customer/login"
            element={
              <Navigate to="/customer/dashboard" replace />
            }
          />

          <Route
            path="/register"
            element={
              <Navigate to="/customer/dashboard" replace />
            }
          />

          <Route
            path="*"
            element={<Navigate to="/customer/dashboard" replace />}
          />
        </Routes>
      ) : (
        <Routes>
          <Route path="/" element={<HomePage />} />

          <Route
            path="/login"
            element={<LoginPage onLoginSuccess={handleAgentLogin} />}
          />

          <Route
            path="/customer/login"
            element={
              <CustomerLoginPage onLoginSuccess={handleCustomerLogin} />
            }
          />

          <Route
            path="/register"
            element={
              <CustomerRegistrationPage
                onRegistrationSuccess={handleCustomerRegistration}
              />
            }
          />

          <Route
            path="/customer/dashboard"
            element={<Navigate to="/customer/login" replace />}
          />

          <Route
            path="*"
            element={<Navigate to="/login" replace />}
          />
        </Routes>
      )}

      <AssistantWidget
        key={role}
        role={role}
        accessToken={assistantAccessToken}
      />
    </>
  )
}

function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  )
}

export default App
