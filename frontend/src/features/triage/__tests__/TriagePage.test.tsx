
import { afterEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { triageTicket } from '../../../api/triage'
import type { TriageResponse } from '../../../types/triage'
import TriagePage from '../TriagePage'

vi.mock('../../../api/triage', () => ({
  triageTicket: vi.fn(),
}))

const mockResponse: TriageResponse = {
  category: 'shipping',
  tools_called: [
    'classify_ticket_category',
    'lookup_order_status',
  ],
  drafted_reply:
    'Thank you for contacting us. Your order has been shipped.',
  safety_limit_reached: false,
}

describe('TriagePage', () => {
  afterEach(() => {
    vi.clearAllMocks()
  })

  function renderPage() {
    return render(
      <TriagePage accessToken="agent-access-token" />,
    )
  }

  function fillRequiredFields() {
    fireEvent.change(screen.getByLabelText(/ticket subject/i), {
      target: { value: 'Where is my order?' },
    })

    fireEvent.change(screen.getByLabelText(/ticket details/i), {
      target: {
        value: 'I have not received my package. Please check the delivery.',
      },
    })
  }

  it('displays the AI triage form', () => {
    renderPage()

    expect(
      screen.getByRole('heading', { name: /ai triage/i }),
    ).toBeInTheDocument()

    expect(screen.getByLabelText(/ticket subject/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/ticket details/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/customer email/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/order id/i)).toBeInTheDocument()

    expect(
      screen.getByRole('button', { name: /run ai triage/i }),
    ).toBeInTheDocument()
  })

  it('submits a ticket and displays the structured triage result', async () => {
    vi.mocked(triageTicket).mockResolvedValue(mockResponse)

    renderPage()
    fillRequiredFields()

    fireEvent.change(screen.getByLabelText(/customer email/i), {
      target: { value: 'customer@example.com' },
    })

    fireEvent.change(screen.getByLabelText(/order id/i), {
      target: { value: 'ORD-1001' },
    })

    fireEvent.click(
      screen.getByRole('button', { name: /run ai triage/i }),
    )

    await waitFor(() => {
      expect(triageTicket).toHaveBeenCalledWith(
        'agent-access-token',
        {
          subject: 'Where is my order?',
          body: 'I have not received my package. Please check the delivery.',
          customer_email: 'customer@example.com',
          order_id: 'ORD-1001',
        },
      )
    })

    expect(
      await screen.findByText('Shipping'),
    ).toBeInTheDocument()

    expect(
      screen.getByText('classify_ticket_category'),
    ).toBeInTheDocument()

    expect(
      screen.getByText('lookup_order_status'),
    ).toBeInTheDocument()

    expect(
      screen.getByText(mockResponse.drafted_reply),
    ).toBeInTheDocument()
  })

  it('omits optional fields when they are empty', async () => {
    vi.mocked(triageTicket).mockResolvedValue(mockResponse)

    renderPage()
    fillRequiredFields()

    fireEvent.click(
      screen.getByRole('button', { name: /run ai triage/i }),
    )

    await waitFor(() => {
      expect(triageTicket).toHaveBeenCalledWith(
        'agent-access-token',
        {
          subject: 'Where is my order?',
          body: 'I have not received my package. Please check the delivery.',
        },
      )
    })
  })

  it('shows a loading state while triage is running', () => {
    vi.mocked(triageTicket).mockReturnValue(
      new Promise(() => {}),
    )

    renderPage()
    fillRequiredFields()

    fireEvent.click(
      screen.getByRole('button', { name: /run ai triage/i }),
    )

    expect(screen.getByRole('status')).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: /analysing/i }),
    ).toBeDisabled()
  })

  it('displays an error when triage fails', async () => {
    vi.mocked(triageTicket).mockRejectedValue(
      new Error('Triage service unavailable'),
    )

    renderPage()
    fillRequiredFields()

    fireEvent.click(
      screen.getByRole('button', { name: /run ai triage/i }),
    )

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent('Triage service unavailable')
  })

  it('displays a warning when the agent reaches the safety limit', async () => {
    vi.mocked(triageTicket).mockResolvedValue({
      ...mockResponse,
      safety_limit_reached: true,
    })

    renderPage()
    fillRequiredFields()

    fireEvent.click(
      screen.getByRole('button', { name: /run ai triage/i }),
    )

    expect(
      await screen.findByText(/safety limit/i),
    ).toBeInTheDocument()
  })

  it('allows the agent to start a new triage', async () => {
    vi.mocked(triageTicket).mockResolvedValue(mockResponse)

    renderPage()
    fillRequiredFields()

    fireEvent.click(
      screen.getByRole('button', { name: /run ai triage/i }),
    )

    expect(
      await screen.findByText(mockResponse.drafted_reply),
    ).toBeInTheDocument()

    fireEvent.click(
      screen.getByRole('button', { name: /start new triage/i }),
    )

    expect(
      screen.queryByText(mockResponse.drafted_reply),
    ).not.toBeInTheDocument()

    expect(screen.getByLabelText(/ticket subject/i)).toHaveValue('')
    expect(screen.getByLabelText(/ticket details/i)).toHaveValue('')
  })

  it('displays an unclassified result when the category is null', async () => {
    vi.mocked(triageTicket).mockResolvedValue({
      ...mockResponse,
      category: null,
    })

    renderPage()
    fillRequiredFields()

    fireEvent.click(
      screen.getByRole('button', { name: /run ai triage/i }),
    )

    expect(
      await screen.findByText(/not classified/i),
    ).toBeInTheDocument()
  })
})
