
import { render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import HomePage from '../HomePage'

function renderHomePage() {
  return render(
    <MemoryRouter>
      <HomePage />
    </MemoryRouter>,
  )
}

describe('HomePage', () => {
  it('displays the TicketPilot brand', () => {
    renderHomePage()

    expect(
      screen.getByRole('link', { name: /ticketpilot home/i }),
    ).toBeInTheDocument()
  })

  it('displays the main navigation', () => {
    renderHomePage()

    const navigation = screen.getByRole('navigation', {
      name: /main navigation/i,
    })

    expect(navigation).toBeInTheDocument()

    expect(
      within(navigation).getByRole('link', { name: /sign in/i }),
    ).toHaveAttribute('href', '/login')
  })

  it('displays the main support message', () => {
    renderHomePage()

    expect(
      screen.getByRole('heading', {
        name: /support that keeps things moving/i,
      }),
    ).toBeInTheDocument()
  })

  it('provides a get support call to action', () => {
    renderHomePage()

    const main = screen.getByRole('main')

    expect(
      within(main).getByRole('link', { name: /get support/i }),
    ).toBeInTheDocument()
  })

  it('explains the main benefits of TicketPilot', () => {
    renderHomePage()

    expect(screen.getByText(/submit a support request/i)).toBeInTheDocument()
    expect(screen.getByText(/track your requests/i)).toBeInTheDocument()
    expect(screen.getByText(/get updates/i)).toBeInTheDocument()
  })
})
