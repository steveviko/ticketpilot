from sqlalchemy import inspect

from backend.app.models.customer import Customer


def test_customer_has_expected_columns():
    columns = inspect(Customer).columns

    assert set(columns.keys()) == {
        "id",
        "full_name",
        "email",
        "password_hash",
        "phone",
        "created_at",
    }


def test_customer_id_is_primary_key():
    columns = inspect(Customer).columns

    assert columns["id"].primary_key is True


def test_customer_required_fields_cannot_be_null():
    columns = inspect(Customer).columns

    assert columns["full_name"].nullable is False
    assert columns["email"].nullable is False


def test_customer_email_is_unique():
    columns = inspect(Customer).columns

    assert columns["email"].unique is True


def test_customer_phone_is_optional():
    columns = inspect(Customer).columns

    assert columns["phone"].nullable is True


def test_customer_created_at_is_required():
    columns = inspect(Customer).columns

    assert columns["created_at"].nullable is False
    assert columns["created_at"].default is not None


def test_customer_created_at_default_is_timezone_aware():
    columns = inspect(Customer).columns

    created_at = columns["created_at"].default.arg(None)

    assert created_at.tzinfo is not None
    assert created_at.utcoffset().total_seconds() == 0


def test_customer_has_tickets_relationship():
    relationships = inspect(Customer).relationships

    assert "tickets" in relationships
    assert relationships["tickets"].back_populates == "customer"


def test_customer_password_hash_is_optional():
    columns = inspect(Customer).columns

    assert columns["password_hash"].nullable is True
