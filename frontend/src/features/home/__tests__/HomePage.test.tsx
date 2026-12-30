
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

  it('provides separate customer and agent sign-in links', () => {
    renderHomePage()

    const navigation = screen.getByRole('navigation', {
      name: /main navigation/i,
    })

    expect(
      within(navigation).getByRole('link', {
        name: /customer sign in/i,
      }),
    ).toHaveAttribute('href', '/customer/login')

    expect(
      within(navigation).getByRole('link', {
        name: /agent sign in/i,
      }),
    ).toHaveAttribute('href', '/login')
  })

  it('directs the header get support link to customer registration', () => {
    renderHomePage()

    const navigation = screen.getByRole('navigation', {
      name: /main navigation/i,
    })

    expect(
      within(navigation).getByRole('link', {
        name: /get support/i,
      }),
    ).toHaveAttribute('href', '/register')
  })

  it('displays the main support message', () => {
    renderHomePage()

    expect(
      screen.getByRole('heading', {
        name: /support that keeps things moving/i,
      }),
    ).toBeInTheDocument()
  })

  it('directs the hero get support action to customer registration', () => {
    renderHomePage()

    const main = screen.getByRole('main')

    expect(
      within(main).getByRole('link', { name: /get support/i }),
    ).toHaveAttribute('href', '/register')
  })

  it('directs the hero sign in action to customer login', () => {
    renderHomePage()

    const main = screen.getByRole('main')

    expect(
      within(main).getByRole('link', { name: /^sign in$/i }),
    ).toHaveAttribute('href', '/customer/login')
  })

  it('explains the main benefits of TicketPilot', () => {
    renderHomePage()

    expect(screen.getByText(/submit a support request/i)).toBeInTheDocument()
    expect(screen.getByText(/track your requests/i)).toBeInTheDocument()
    expect(screen.getByText(/get updates/i)).toBeInTheDocument()
  })
})
