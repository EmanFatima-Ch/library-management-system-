def test_catalogue_listing_search_and_category(client, book_factory):
    book_factory(title="Python Basics", author="Ada", isbn="111", category="Programming", copies=2)
    book_factory(title="Garden Guide", author="Grace", isbn="222", category="Nature", copies=1)
    all_books = client.get("/api/books")
    assert all_books.status_code == 200
    assert len(all_books.get_json()["books"]) == 2
    search = client.get("/api/books", query_string={"search": "python"})
    assert len(search.get_json()["books"]) == 1
    assert search.get_json()["books"][0]["title"] == "Python Basics"
    category = client.get("/api/books", query_string={"category": "nature"})
    assert len(category.get_json()["books"]) == 1
    assert category.get_json()["books"][0]["category"] == "Nature"


def test_categories_returns_empty_list_and_distinct_values(client, book_factory):
    assert client.get("/api/books/categories").get_json() == {"categories": []}

    book_factory(title="First", category="Programming")
    book_factory(title="Second", category="Programming")
    book_factory(title="Third", category="Nature")

    response = client.get("/api/books/categories")
    assert response.status_code == 200
    assert response.get_json() == {"categories": ["Nature", "Programming"]}


def test_public_read_missing_record_and_admin_crud(client, member, admin, book_factory):
    book = book_factory(title="Public Book", isbn="123")
    assert client.get("/api/books").status_code == 200
    assert client.get(f"/api/books/{book.id}").status_code == 200
    assert client.get("/api/books/999999").status_code == 404
    assert client.post("/api/books", json={"title": "A", "author": "B"}).status_code == 401

    login = client.post("/api/auth/login", json={"email": member.email, "password": "secret1"})
    assert login.status_code == 200
    assert client.post("/api/books", json={"title": "A", "author": "B"}).status_code == 403
    client.post("/api/auth/logout")
    assert client.post("/api/auth/login", json={"email": admin.email, "password": "secret1"}).status_code == 200
    assert client.post("/api/books", json={
        "title": "A", "author": "B", "isbn": "ISBN-1", "total_copies": 3,
    }).status_code == 201


def test_book_validation_duplicate_and_copy_limits(admin_client):
    assert admin_client.post("/api/books", json={"title": "", "author": ""}).status_code == 400
    assert admin_client.post("/api/books", json={"title": "A", "author": "B", "total_copies": 0}).status_code == 400
    assert admin_client.post("/api/books", json={"title": "A", "author": "B", "total_copies": "many"}).status_code == 400
    first = admin_client.post("/api/books", json={
        "title": "A", "author": "B", "isbn": "ISBN-1", "total_copies": 3,
    })
    assert first.status_code == 201
    assert first.get_json()["book"]["available_copies"] == 3
    duplicate = admin_client.post("/api/books", json={
        "title": "Another", "author": "C", "isbn": "ISBN-1",
    })
    assert duplicate.status_code == 409


def test_update_delete_and_copy_synchronization(admin_client, book_factory, member, loan_factory):
    book = book_factory(copies=3)
    updated = admin_client.patch(f"/api/books/{book.id}", json={"title": "Renamed", "total_copies": 5})
    assert updated.status_code == 200
    assert updated.get_json()["book"]["total_copies"] == 5
    assert updated.get_json()["book"]["available_copies"] == 5
    assert admin_client.patch("/api/books/999999", json={"title": "Missing"}).status_code == 404
    assert admin_client.patch(f"/api/books/{book.id}", json={"total_copies": 0}).status_code == 400

    loan_factory(member, book)
    book.available_copies -= 1
    from app.extensions import db
    db.session.commit()
    assert admin_client.patch(f"/api/books/{book.id}", json={"total_copies": 1}).status_code == 200
    assert admin_client.patch(f"/api/books/{book.id}", json={"total_copies": 1}).get_json()["book"]["available_copies"] == 0
    assert admin_client.delete(f"/api/books/{book.id}").status_code == 409
    assert admin_client.delete("/api/books/999999").status_code == 404
