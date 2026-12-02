from flask import Blueprint, jsonify

from ..extensions import db
from ..models import Book, Loan, User, utcnow
from ..utils import admin_required


bp = Blueprint("stats", __name__, url_prefix="/api/stats")


@bp.route("", methods=["GET"])
@admin_required
def get_stats():
    titles = db.session.execute(
        db.select(db.func.count()).select_from(Book)
    ).scalar()
    total_users = db.session.execute(
        db.select(db.func.count()).select_from(User)
    ).scalar()
    active_users = db.session.execute(
        db.select(db.func.count()).select_from(User).where(User.is_active.is_(True))
    ).scalar()

    total_books = db.session.execute(
        db.select(db.func.coalesce(db.func.sum(Book.total_copies), 0))
    ).scalar()
    available_books = db.session.execute(
        db.select(db.func.coalesce(db.func.sum(Book.available_copies), 0))
    ).scalar()

    total_loans = db.session.execute(
        db.select(db.func.count()).select_from(Loan)
    ).scalar()
    active_loans = db.session.execute(
        db.select(db.func.count())
        .select_from(Loan)
        .where(Loan.returned_at.is_(None))
    ).scalar()
    overdue_loans = db.session.execute(
        db.select(db.func.count())
        .select_from(Loan)
        .where(Loan.returned_at.is_(None), Loan.due_date < utcnow())
    ).scalar()

    return jsonify(
        titles=titles,
        total_users=total_users,
        active_users=active_users,
        total_books=total_books,
        available_books=available_books,
        total_loans=total_loans,
        active_loans=active_loans,
        overdue_loans=overdue_loans,
    )
