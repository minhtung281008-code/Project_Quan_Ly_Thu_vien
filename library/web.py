import copy
import os
from datetime import date
from functools import wraps
from pathlib import Path

from flask import (
    Flask,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from library.models import Book, Reader
from library.services import (
    add_book,
    add_reader,
    borrow_book,
    is_overdue,
    late_days,
    late_fee,
    restore_book,
    restore_reader,
    return_book,
    search_books,
    soft_delete_book,
    soft_delete_reader,
    sort_books,
    update_book,
    update_reader,
)
from library.storage import DataFileError, load_data, save_data


def _management_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def _state() -> tuple[list[Book], list[Reader], list]:
    return current_app.extensions["library_data"]


def _change_state(change) -> None:
    updated_state = copy.deepcopy(_state())
    change(updated_state)
    save_data(current_app.extensions["library_data_dir"], *updated_state)
    current_app.extensions["library_data"] = updated_state


def _form_integer(field_name: str, label: str) -> int:
    value = request.form.get(field_name, "").strip()
    try:
        return int(value)
    except ValueError as error:
        raise ValueError(f"{label} must be a whole number") from error


def _book_from_form() -> Book:
    return Book(
        id=request.form.get("id", ""),
        title=request.form.get("title", ""),
        author=request.form.get("author", ""),
        category=request.form.get("category", ""),
        year=_form_integer("year", "Year"),
        quantity=_form_integer("quantity", "Quantity"),
    )


def _reader_from_form() -> Reader:
    return Reader(
        id=request.form.get("id", ""),
        full_name=request.form.get("full_name", ""),
        email=request.form.get("email", ""),
    )


def _render_books(
    query: str = "",
    sort_by: str = "title",
    direction: str = "asc",
    status: int = 200,
):
    books, _, loans = _state()
    filtered_books = search_books(books, query)
    if direction not in ("asc", "desc"):
        flash("Thứ tự sắp xếp không hợp lệ.", "error")
        direction = "asc"
    try:
        sorted_books = sort_books(
            filtered_books,
            sort_by,
            descending=direction == "desc",
        )
    except ValueError:
        flash("Tiêu chí sắp xếp không hợp lệ.", "error")
        sort_by = "title"
        sorted_books = sort_books(filtered_books, sort_by)

    active_loans_by_book = {}
    for loan in loans:
        if loan.returned_at is None:
            key = loan.book_id.casefold()
            active_loans_by_book[key] = active_loans_by_book.get(key, 0) + 1
    book_rows = [
        {
            "book": book,
            "available": max(
                0,
                book.quantity - active_loans_by_book.get(book.id.casefold(), 0),
            ),
        }
        for book in sorted_books
    ]
    return render_template(
        "books.html",
        book_rows=book_rows,
        query=query,
        sort_by=sort_by,
        direction=direction,
    ), status


def _render_readers(status: int = 200):
    _, readers, _ = _state()
    return render_template(
        "readers.html",
        readers=[reader for reader in readers if not reader.is_deleted],
    ), status


def _render_loans(status: int = 200):
    books, readers, loans = _state()
    active_books = [book for book in books if not book.is_deleted]
    active_readers = [reader for reader in readers if not reader.is_deleted]
    books_by_id = {book.id.casefold(): book for book in books}
    readers_by_id = {reader.id.casefold(): reader for reader in readers}
    loan_rows = [
        {
            "loan": loan,
            "book": books_by_id.get(loan.book_id.casefold()),
            "reader": readers_by_id.get(loan.reader_id.casefold()),
            "overdue": is_overdue(loan),
            "late_days": late_days(loan),
            "late_fee": late_fee(loan),
        }
        for loan in loans
    ]
    return render_template(
        "loans.html",
        loans=loan_rows,
        books=active_books,
        readers=active_readers,
    ), status


def create_app(data_dir: Path | None = None) -> Flask:
    project_root = Path(__file__).resolve().parents[1]
    app = Flask(
        __name__,
        template_folder=str(project_root / "templates"),
        static_folder=str(project_root / "static"),
    )
    app.config.update(
        SECRET_KEY=os.environ.get("LIBRARY_SECRET_KEY", "local-demo-only-change-me"),
        ADMIN_USERNAME=os.environ.get("LIBRARY_ADMIN_USERNAME", "admin"),
        ADMIN_PASSWORD_HASH=generate_password_hash(
            os.environ.get("LIBRARY_ADMIN_PASSWORD", "library123")
        ),
    )

    if data_dir is None:
        data_dir = project_root / "data"
    data_dir = Path(data_dir)
    app.extensions["library_data"] = load_data(data_dir)
    app.extensions["library_data_dir"] = data_dir

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if "username" in session:
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            if (
                username == app.config["ADMIN_USERNAME"]
                and check_password_hash(app.config["ADMIN_PASSWORD_HASH"], password)
            ):
                session.clear()
                session["username"] = username
                return redirect(url_for("dashboard"))
            flash("Tên đăng nhập hoặc mật khẩu không đúng.", "error")
        return render_template("login.html")

    @app.post("/logout")
    def logout():
        session.clear()
        flash("Bạn đã đăng xuất.", "success")
        return redirect(url_for("login"))

    @app.get("/")
    @_management_required
    def dashboard():
        books, readers, loans = _state()
        active_books = [book for book in books if not book.is_deleted]
        active_readers = [reader for reader in readers if not reader.is_deleted]
        active_loans = [loan for loan in loans if loan.returned_at is None]
        active_loans_by_book = {}
        for loan in active_loans:
            key = loan.book_id.casefold()
            active_loans_by_book[key] = active_loans_by_book.get(key, 0) + 1
        book_lookup = {book.id.casefold(): book for book in books}
        reader_lookup = {reader.id.casefold(): reader for reader in readers}
        recent_loans = [
            {
                "loan": loan,
                "book": book_lookup.get(loan.book_id.casefold()),
                "reader": reader_lookup.get(loan.reader_id.casefold()),
                "overdue": is_overdue(loan),
                "late_fee": late_fee(loan),
            }
            for loan in sorted(loans, key=lambda item: item.borrowed_at, reverse=True)[:5]
        ]
        return render_template(
            "dashboard.html",
            books=active_books,
            readers=active_readers,
            active_loans=active_loans,
            available_copies=sum(
                max(0, book.quantity - active_loans_by_book.get(book.id.casefold(), 0))
                for book in active_books
            ),
            overdue_count=sum(is_overdue(loan) for loan in active_loans),
            recent_loans=recent_loans,
        )

    @app.get("/books")
    @_management_required
    def books():
        return _render_books(
            query=request.args.get("q", ""),
            sort_by=request.args.get("sort_by", "title"),
            direction=request.args.get("direction", "asc"),
        )

    @app.route("/books/new", methods=["GET", "POST"])
    @_management_required
    def new_book():
        if request.method == "POST":
            try:
                book = _book_from_form()
                _change_state(lambda state: add_book(state[0], book))
            except (ValueError, LookupError, DataFileError) as error:
                flash(str(error), "error")
                return render_template("book_form.html", book=request.form), 200
            flash("Đã thêm sách.", "success")
            return redirect(url_for("books"))
        return render_template("book_form.html", book=None)

    @app.route("/books/<book_id>/edit", methods=["GET", "POST"])
    @_management_required
    def edit_book(book_id: str):
        books, _, _ = _state()
        book = next(
            (item for item in books if item.id.casefold() == book_id.casefold() and not item.is_deleted),
            None,
        )
        if book is None:
            flash("Không tìm thấy sách đang hoạt động.", "error")
            return redirect(url_for("books"))
        if request.method == "POST":
            try:
                updated = _book_from_form()
                _change_state(lambda state: update_book(state[0], book_id, updated))
            except (ValueError, LookupError, DataFileError) as error:
                flash(str(error), "error")
                return render_template("book_form.html", book=request.form), 200
            flash("Đã cập nhật sách.", "success")
            return redirect(url_for("books"))
        return render_template("book_form.html", book=book)

    @app.post("/books/<book_id>/delete")
    @_management_required
    def delete_book(book_id: str):
        try:
            _change_state(
                lambda state: soft_delete_book(state[0], book_id, state[2])
            )
        except (ValueError, LookupError, DataFileError) as error:
            flash(str(error), "error")
            return _render_books()
        flash("Đã chuyển sách vào thùng rác.", "success")
        return redirect(url_for("books"))

    @app.post("/books/<book_id>/restore")
    @_management_required
    def restore_book_route(book_id: str):
        try:
            _change_state(lambda state: restore_book(state[0], book_id))
        except (ValueError, LookupError, DataFileError) as error:
            flash(str(error), "error")
            return _render_books()
        flash("Đã khôi phục sách.", "success")
        return redirect(url_for("books"))

    @app.get("/readers")
    @_management_required
    def readers():
        return _render_readers()

    @app.route("/readers/new", methods=["GET", "POST"])
    @_management_required
    def new_reader():
        if request.method == "POST":
            try:
                reader = _reader_from_form()
                _change_state(lambda state: add_reader(state[1], reader))
            except (ValueError, LookupError, DataFileError) as error:
                flash(str(error), "error")
                return render_template("reader_form.html", reader=request.form), 200
            flash("Đã thêm độc giả.", "success")
            return redirect(url_for("readers"))
        return render_template("reader_form.html", reader=None)

    @app.route("/readers/<reader_id>/edit", methods=["GET", "POST"])
    @_management_required
    def edit_reader(reader_id: str):
        _, readers, _ = _state()
        reader = next(
            (
                item
                for item in readers
                if item.id.casefold() == reader_id.casefold() and not item.is_deleted
            ),
            None,
        )
        if reader is None:
            flash("Không tìm thấy độc giả đang hoạt động.", "error")
            return redirect(url_for("readers"))
        if request.method == "POST":
            try:
                updated = _reader_from_form()
                _change_state(lambda state: update_reader(state[1], reader_id, updated))
            except (ValueError, LookupError, DataFileError) as error:
                flash(str(error), "error")
                return render_template("reader_form.html", reader=request.form), 200
            flash("Đã cập nhật độc giả.", "success")
            return redirect(url_for("readers"))
        return render_template("reader_form.html", reader=reader)

    @app.post("/readers/<reader_id>/delete")
    @_management_required
    def delete_reader(reader_id: str):
        try:
            _change_state(lambda state: soft_delete_reader(state[1], reader_id))
        except (ValueError, LookupError, DataFileError) as error:
            flash(str(error), "error")
            return _render_readers()
        flash("Đã chuyển độc giả vào thùng rác.", "success")
        return redirect(url_for("readers"))

    @app.post("/readers/<reader_id>/restore")
    @_management_required
    def restore_reader_route(reader_id: str):
        try:
            _change_state(lambda state: restore_reader(state[1], reader_id))
        except (ValueError, LookupError, DataFileError) as error:
            flash(str(error), "error")
            return _render_readers()
        flash("Đã khôi phục độc giả.", "success")
        return redirect(url_for("readers"))

    @app.get("/trash")
    @_management_required
    def trash():
        books, readers, _ = _state()
        return render_template(
            "trash.html",
            books=[book for book in books if book.is_deleted],
            readers=[reader for reader in readers if reader.is_deleted],
        )

    @app.get("/loans")
    @_management_required
    def loans():
        return _render_loans()

    @app.post("/loans/borrow")
    @_management_required
    def borrow():
        book_id = request.form.get("book_id", "")
        reader_id = request.form.get("reader_id", "")
        try:
            _change_state(
                lambda state: borrow_book(
                    state[0],
                    state[1],
                    state[2],
                    book_id,
                    reader_id,
                    today=date.today(),
                )
            )
        except (ValueError, LookupError, DataFileError) as error:
            flash(str(error), "error")
            return _render_loans()
        flash("Đã tạo phiếu mượn.", "success")
        return redirect(url_for("loans"))

    @app.post("/loans/<loan_id>/return")
    @_management_required
    def return_loan(loan_id: str):
        try:
            _change_state(
                lambda state: return_book(state[2], loan_id, today=date.today())
            )
        except (ValueError, LookupError, DataFileError) as error:
            flash(str(error), "error")
            return _render_loans()
        flash("Đã ghi nhận trả sách.", "success")
        return redirect(url_for("loans"))

    return app
