import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import App from '../App'

describe('TicketPilot application shell', () => {
  it('displays the TicketPilot brand', () => {
    render(<App />)

    expect(
      screen.getByRole('heading', { name: /ticketpilot/i }),
    ).toBeInTheDocument()
  })

  it('displays the primary navigation links', () => {
    render(<App />)

    expect(screen.getByRole('link', { name: /dashboard/i })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /tickets/i })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /customers/i })).toBeInTheDocument()
  })
})