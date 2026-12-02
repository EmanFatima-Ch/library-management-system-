from flask import Blueprint, jsonify, request
from sqlalchemy import or_

from ..extensions import db
from ..models import Book, Loan
from ..utils import admin_required

bp = Blueprint("books", __name__, url_prefix="/api/books")


@bp.get("")
def list_books():
    query = Book.query
    search = (request.args.get("search") or "").strip()
    category = (request.args.get("category") or "").strip()
    if search:
        pattern = f"%{search}%"
        query = query.filter(or_(
            Book.title.ilike(pattern),
            Book.author.ilike(pattern),
            Book.category.ilike(pattern),
            Book.isbn.ilike(pattern),
        ))
    if category:
        query = query.filter(db.func.lower(Book.category) == category.lower())
    books = query.order_by(Book.title.asc()).all()
    return jsonify(books=[book.to_dict() for book in books])


@bp.get("/categories")
def list_categories():
    categories = db.session.execute(
        db.select(Book.category).distinct().order_by(Book.category.asc())
    ).scalars().all()
    return jsonify(categories=categories)


@bp.get("/<int:book_id>")
def get_book(book_id):
    book = db.session.get(Book, book_id)
    if not book:
        return jsonify(error="Book not found."), 404
    return jsonify(book=book.to_dict())


@bp.post("")
@admin_required
def create_book():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    author = (data.get("author") or "").strip()
    isbn = (data.get("isbn") or "").strip() or None
    if not title or not author:
        return jsonify(error="Title and author are required."), 400
    try:
        total = int(data.get("total_copies", 1))
    except (TypeError, ValueError):
        return jsonify(error="total_copies must be a positive integer."), 400
    if total < 1:
        return jsonify(error="total_copies must be a positive integer."), 400
    if isbn and Book.query.filter_by(isbn=isbn).first():
        return jsonify(error="A book with this ISBN already exists."), 409
    book = Book(
        isbn=isbn,
        title=title,
        author=author,
        category=(data.get("category") or "General").strip() or "General",
        total_copies=total,
        available_copies=total,
    )
    db.session.add(book)
    db.session.commit()
    return jsonify(book=book.to_dict()), 201


@bp.patch("/<int:book_id>")
@bp.put("/<int:book_id>")
@admin_required
def update_book(book_id):
    book = db.session.get(Book, book_id)
    if not book:
        return jsonify(error="Book not found."), 404
    data = request.get_json(silent=True) or {}
    if "isbn" in data:
        isbn = (data.get("isbn") or "").strip() or None
        duplicate = Book.query.filter(Book.isbn == isbn, Book.id != book.id).first() if isbn else None
        if duplicate:
            return jsonify(error="A book with this ISBN already exists."), 409
        book.isbn = isbn
    for field in ("title", "author", "category"):
        if field in data:
            value = (data[field] or "").strip()
            if not value:
                return jsonify(error=f"{field.capitalize()} is required."), 400
            setattr(book, field, value)
    if "total_copies" in data:
        try:
            total = int(data["total_copies"])
        except (TypeError, ValueError):
            return jsonify(error="total_copies must be a positive integer."), 400
        if total < 1:
            return jsonify(error="total_copies must be a positive integer."), 400
        borrowed = Loan.query.filter_by(book_id=book.id, returned_at=None).count()
        if total < borrowed:
            return jsonify(error="total_copies cannot be less than the number of active loans."), 400
        book.total_copies = total
        book.available_copies = total - borrowed
    db.session.commit()
    return jsonify(book=book.to_dict())


@bp.delete("/<int:book_id>")
@admin_required
def delete_book(book_id):
    book = db.session.get(Book, book_id)
    if not book:
        return jsonify(error="Book not found."), 404
    if Loan.query.filter_by(book_id=book.id, returned_at=None).count():
        return jsonify(error="A book with active loans cannot be deleted."), 409
    db.session.delete(book)
    db.session.commit()
    return jsonify(ok=True)
