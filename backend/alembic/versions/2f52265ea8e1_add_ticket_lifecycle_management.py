
"""add ticket lifecycle management

Revision ID: 2f52265ea8e1
Revises: af0f17956dcb
Create Date: 2026-12-25 22:03:08.114990

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "2f52265ea8e1"
down_revision: str | Sequence[str] | None = "af0f17956dcb"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add ticket assignment and lifecycle audit attribution."""

    # 1. Add an optional assigned agent to each ticket.
    op.add_column(
        "tickets",
        sa.Column("assigned_agent_id", sa.Integer(), nullable=True),
    )

    op.create_foreign_key(
        "fk_tickets_assigned_agent_id_agents",
        "tickets",
        "agents",
        ["assigned_agent_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_index(
        "ix_tickets_assigned_agent_id",
        "tickets",
        ["assigned_agent_id"],
    )

    # 2. Add the agent responsible for each audit event.
    op.add_column(
        "ticket_events",
        sa.Column("actor_id", sa.Integer(), nullable=True),
    )

    op.create_foreign_key(
        "fk_ticket_events_actor_id_agents",
        "ticket_events",
        "agents",
        ["actor_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_index(
        "ix_ticket_events_actor_id",
        "ticket_events",
        ["actor_id"],
    )

    # Historical agent events may have no actor_id.
    # New agent events will receive an actor_id from the application.
    # System events must not reference an agent.
    op.create_check_constraint(
        "ck_ticket_events_system_actor_has_no_agent",
        "ticket_events",
        "actor_type != 'system' OR actor_id IS NULL",
    )

    # 3. Allow NULL values for creation and unassignment events.
    op.alter_column(
        "ticket_events",
        "old_value",
        existing_type=sa.String(length=30),
        nullable=True,
    )

    op.alter_column(
        "ticket_events",
        "new_value",
        existing_type=sa.String(length=30),
        nullable=True,
    )

    # 4. Expand the permitted event types.
    op.drop_constraint(
        "ck_ticket_events_event_type_valid",
        "ticket_events",
        type_="check",
    )

    op.create_check_constraint(
        "ck_ticket_events_event_type_valid",
        "ticket_events",
        "event_type IN "
        "('created', 'status_changed', 'priority_changed', 'assigned')",
    )


def downgrade() -> None:
    """Reverse ticket lifecycle schema changes safely."""

    connection = op.get_bind()

    # Refuse to discard lifecycle data during downgrade.
    # The original schema cannot represent NULL old/new values
    # or the newly introduced event types.
    unsupported_events = connection.execute(
        sa.text(
            """
            SELECT COUNT(*)
            FROM ticket_events
            WHERE event_type NOT IN ('status_changed', 'priority_changed')
               OR old_value IS NULL
               OR new_value IS NULL
            """
        )
    ).scalar_one()

    if unsupported_events:
        raise RuntimeError(
            "Cannot downgrade: ticket_events contains lifecycle events "
            "that the previous schema cannot represent."
        )

    # 1. Restore the original event-type constraint.
    op.drop_constraint(
        "ck_ticket_events_event_type_valid",
        "ticket_events",
        type_="check",
    )

    op.create_check_constraint(
        "ck_ticket_events_event_type_valid",
        "ticket_events",
        "event_type IN ('status_changed', 'priority_changed')",
    )

    # 2. Restore NOT NULL on the original value columns.
    op.alter_column(
        "ticket_events",
        "old_value",
        existing_type=sa.String(length=30),
        nullable=False,
    )

    op.alter_column(
        "ticket_events",
        "new_value",
        existing_type=sa.String(length=30),
        nullable=False,
    )

    # 3. Remove actor attribution.
    op.drop_constraint(
        "ck_ticket_events_system_actor_has_no_agent",
        "ticket_events",
        type_="check",
    )

    op.drop_index(
        "ix_ticket_events_actor_id",
        table_name="ticket_events",
    )

    op.drop_constraint(
        "fk_ticket_events_actor_id_agents",
        "ticket_events",
        type_="foreignkey",
    )

    op.drop_column("ticket_events", "actor_id")

    # 4. Remove ticket assignment.
    op.drop_index(
        "ix_tickets_assigned_agent_id",
        table_name="tickets",
    )

    op.drop_constraint(
        "fk_tickets_assigned_agent_id_agents",
        "tickets",
        type_="foreignkey",
    )

    op.drop_column("tickets", "assigned_agent_id")
