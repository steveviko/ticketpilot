
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getCustomers } from '../../api/customers'
import type { Customer } from '../../types/customer'
import './CustomersPage.css'

interface CustomersPageProps {
  accessToken: string
}

const PAGE_SIZE = 20

function CustomersPage({ accessToken }: CustomersPageProps) {
  const [customers, setCustomers] = useState<Customer[]>([])
  const [total, setTotal] = useState(0)
  const [offset, setOffset] = useState(0)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false

    async function fetchCustomers() {
      try {
        const response = await getCustomers(
          accessToken,
          PAGE_SIZE,
          offset,
        )

        if (cancelled) return

        setCustomers(response.items)
        setTotal(response.total)
        setError('')
      } catch (err) {
        if (cancelled) return

        setError(
          err instanceof Error
            ? err.message
            : 'Unable to load customers.',
        )
      } finally {
        if (!cancelled) {
          setIsLoading(false)
        }
      }
    }

    void fetchCustomers()

    return () => {
      cancelled = true
    }
  }, [accessToken, offset])

  function handleRetry() {
    setIsLoading(true)
    setError('')

    async function retryRequest() {
      try {
        const response = await getCustomers(
          accessToken,
          PAGE_SIZE,
          offset,
        )

        setCustomers(response.items)
        setTotal(response.total)
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : 'Unable to load customers.',
        )
      } finally {
        setIsLoading(false)
      }
    }

    void retryRequest()
  }

  function handlePreviousPage() {
    setIsLoading(true)
    setError('')
    setOffset((current) => Math.max(0, current - PAGE_SIZE))
  }

  function handleNextPage() {
    setIsLoading(true)
    setError('')
    setOffset((current) => current + PAGE_SIZE)
  }

  const currentPage = Math.floor(offset / PAGE_SIZE) + 1
  const totalPages = Math.ceil(total / PAGE_SIZE)

  return (
    <section className="customers-page">
      <div className="customers-heading">
        <div>
          <h2>Customers</h2>
          <p>View and manage your customer relationships.</p>
        </div>
      </div>

      <div className="customers-list-heading">
        <h3>Customer directory</h3>
        <span>{total} total customers</span>
      </div>

      {error && (
        <div className="customers-alert error">
          {error}
          <button type="button" onClick={handleRetry}>
            Retry
          </button>
        </div>
      )}

      {isLoading ? (
        <p className="customers-empty">Loading customers...</p>
      ) : customers.length === 0 ? (
        <div className="customers-empty">
          <h3>No customers yet</h3>
          <p>Customers will appear here when support tickets are created.</p>
        </div>
      ) : (
        <>
          <div className="customers-table-wrapper">
            <table className="customers-table">
              <thead>
                <tr>
                  <th>Customer</th>
                  <th>Phone</th>
                  <th>Tickets</th>
                  <th>Customer since</th>
                </tr>
              </thead>

              <tbody>
                {customers.map((customer) => (
                  <tr key={customer.id}>
                    <td>
                      <Link
                        className="customer-name-link"
                        to={`/customers/${customer.id}`}
                      >
                        {customer.full_name}
                      </Link>
                      <span className="customer-email">
                        {customer.email}
                      </span>
                    </td>

                    <td>{customer.phone || '—'}</td>

                    <td>
                      <span className="customer-ticket-count">
                        {customer.ticket_count}
                      </span>
                    </td>

                    <td>
                      {new Date(
                        customer.created_at,
                      ).toLocaleDateString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="customers-pagination">
            <span>
              Page {currentPage} of {totalPages}
            </span>

            <div>
              <button
                type="button"
                disabled={offset === 0 || isLoading}
                onClick={handlePreviousPage}
              >
                Previous
              </button>

              <button
                type="button"
                disabled={offset + PAGE_SIZE >= total || isLoading}
                onClick={handleNextPage}
              >
                Next
              </button>
            </div>
          </div>
        </>
      )}
    </section>
  )
}

export default CustomersPage
