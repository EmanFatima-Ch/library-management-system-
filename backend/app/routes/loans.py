from flask import Blueprint, current_app, jsonify, request

from ..extensions import db
from ..models import Book, Loan, User, utcnow
from ..utils import current_user, login_required

bp = Blueprint("loans", __name__, url_prefix="/api/loans")


@bp.get("")
@login_required
def list_loans():
    user = current_user()
    query = Loan.query
    if user.role != "admin":
        query = query.filter_by(user_id=user.id)
    status = (request.args.get("status") or "").strip().lower()
    if status == "active":
        query = query.filter(Loan.returned_at.is_(None))
    elif status == "returned":
        query = query.filter(Loan.returned_at.is_not(None))
    elif status == "overdue":
        query = query.filter(Loan.returned_at.is_(None), Loan.due_date < utcnow())
    loans = query.order_by(Loan.borrowed_at.desc()).all()
    return jsonify(loans=[loan.to_dict() for loan in loans])


@bp.get("/mine")
@login_required
def list_my_loans():
    user = current_user()
    loans = Loan.query.filter_by(user_id=user.id).order_by(Loan.borrowed_at.desc()).all()
    return jsonify(loans=[loan.to_dict() for loan in loans])


@bp.get("/<int:loan_id>")
@login_required
def get_loan(loan_id):
    user = current_user()
    loan = db.session.get(Loan, loan_id)
    if not loan:
        return jsonify(error="Loan not found."), 404
    if user.role != "admin" and loan.user_id != user.id:
        return jsonify(error="You can only view your own loans."), 403
    return jsonify(loan=loan.to_dict())


@bp.post("")
@bp.post("/borrow")
@login_required
def borrow_book():
    data = request.get_json(silent=True) or {}
    user = current_user()
    book_id = data.get("book_id")
    target_id = data.get("user_id", user.id)

    if not isinstance(book_id, int):
        return jsonify(error="A valid book_id is required."), 400
    if not isinstance(target_id, int):
        return jsonify(error="A valid user_id is required."), 400
    if user.role != "admin" and target_id != user.id:
        return jsonify(error="Members can only borrow books for themselves."), 403

    member = db.session.get(User, target_id)
    if not member or not member.is_active:
        return jsonify(error="User not found."), 404
    book = db.session.get(Book, book_id)
    if not book:
        return jsonify(error="Book not found."), 404

    active_count = Loan.query.filter_by(user_id=member.id, returned_at=None).count()
    if active_count >= current_app.config["MAX_ACTIVE_LOANS"]:
        return jsonify(error="Maximum active loan limit reached."), 409
    if Loan.query.filter_by(user_id=member.id, book_id=book.id, returned_at=None).first():
        return jsonify(error="This user already has an active loan for this book."), 409
    if book.available_copies < 1:
        return jsonify(error="No copies of this book are available."), 409

    loan = Loan(
        user_id=member.id,
        book_id=book.id,
        due_date=Loan.new_due_date(),
    )
    book.available_copies -= 1
    db.session.add(loan)
    db.session.commit()
    return jsonify(loan=loan.to_dict()), 201


@bp.post("/<int:loan_id>/return")
@login_required
def return_loan_post(loan_id):
    return _return_loan(loan_id)


@bp.patch("/<int:loan_id>/return")
@login_required
def return_loan_patch(loan_id):
    return _return_loan(loan_id)


def _return_loan(loan_id):
    user = current_user()
    loan = db.session.get(Loan, loan_id)
    if not loan:
        return jsonify(error="Loan not found."), 404
    if user.role != "admin" and loan.user_id != user.id:
        return jsonify(error="You can only return your own loans."), 403
    if loan.returned_at:
        return jsonify(error="This loan has already been returned."), 409

    overdue_days = loan.overdue_days
    fine = overdue_days * current_app.config["FINE_PER_DAY"]
    loan.returned_at = utcnow()
    loan.fine = fine
    loan.book.available_copies = min(
        loan.book.total_copies,
        loan.book.available_copies + 1,
    )
    db.session.commit()
    return jsonify(loan=loan.to_dict())
