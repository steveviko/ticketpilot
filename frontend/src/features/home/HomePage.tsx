
import { Link } from 'react-router-dom'
import './HomePage.css'

interface HomePageProps {
  isCustomerAuthenticated?: boolean
}

function HomePage({
  isCustomerAuthenticated = false,
}: HomePageProps) {
  return (
    <div className="home-page">
      <header className="home-header">
        <Link to="/" className="home-brand" aria-label="TicketPilot home">
          <span className="home-brand-mark">T</span>
          <span>TicketPilot</span>
        </Link>

        <nav aria-label="Main navigation" className="home-navigation">
          {isCustomerAuthenticated ? (
            <Link
              to="/customer/dashboard"
              className="home-nav-cta"
            >
              My Dashboard
            </Link>
          ) : (
            <>
              <Link to="/customer/login" className="home-sign-in">
                Customer Sign In
              </Link>

              <Link to="/login" className="home-agent-sign-in">
                Agent Sign In
              </Link>

              <Link to="/register" className="home-nav-cta">
                Get Support
              </Link>
            </>
          )}
        </nav>
      </header>

      <main>
        <section className="home-hero">
          <div className="home-hero-content">
            <span className="home-eyebrow">
              YOUR SUPPORT, SIMPLIFIED
            </span>

            <h1>Support that keeps things moving.</h1>

            <p>
              Get the help you need, follow your support requests,
              and stay informed every step of the way.
            </p>

            <div className="home-hero-actions">
              {isCustomerAuthenticated ? (
                <Link
                  to="/customer/dashboard"
                  className="home-primary-cta"
                >
                  Go to Dashboard
                </Link>
              ) : (
                <>
                  <Link to="/register" className="home-primary-cta">
                    Get Support
                  </Link>

                  <Link to="/customer/login" className="home-secondary-cta">
                    Sign In
                  </Link>
                </>
              )}
            </div>
          </div>

          <div className="home-hero-visual" aria-hidden="true">
            <div className="home-support-card">
              <div className="home-card-top">
                <span className="home-card-icon">T</span>
                <span className="home-card-status">Support active</span>
              </div>

              <h2>How can we help?</h2>
              <p>Your support journey starts here.</p>

              <div className="home-card-ticket">
                <span className="home-ticket-dot" />
                Support request
                <span className="home-ticket-arrow">→</span>
              </div>

              <div className="home-card-footer">
                <span>TicketPilot Support</span>
                <span>Always here to help</span>
              </div>
            </div>
          </div>
        </section>

        <section className="home-benefits" aria-labelledby="benefits-heading">
          <div className="home-section-heading">
            <span className="home-eyebrow">A BETTER SUPPORT EXPERIENCE</span>
            <h2 id="benefits-heading">Help, without the hassle.</h2>
            <p>
              Everything you need to manage your support requests
              in one place.
            </p>
          </div>

          <div className="home-benefit-grid">
            <article className="home-benefit-card">
              <span className="home-benefit-number">01</span>
              <h3>Submit a support request</h3>
              <p>
                Tell us what you need help with and get your request
                into the right hands.
              </p>
            </article>

            <article className="home-benefit-card">
              <span className="home-benefit-number">02</span>
              <h3>Track your requests</h3>
              <p>
                Keep track of your support requests and see their
                progress in one place.
              </p>
            </article>

            <article className="home-benefit-card">
              <span className="home-benefit-number">03</span>
              <h3>Get updates</h3>
              <p>
                Stay informed as our support team responds and
                works towards a resolution.
              </p>
            </article>
          </div>
        </section>
      </main>

      <footer className="home-footer">
        <Link to="/" className="home-footer-brand">
          TicketPilot
        </Link>
        <p>Support that keeps things moving.</p>
        <span>© {new Date().getFullYear()} TicketPilot</span>
      </footer>
    </div>
  )
}

export default HomePage
