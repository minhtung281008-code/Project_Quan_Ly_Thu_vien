# Library Console Main-Branch Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Convert `library-management` into a well-documented, testable, standard-library Python Console project and establish its local `main` branch.

**Architecture:** Keep domain data in dataclasses collected by `AppState`; keep terminal prompts in `ui.py`, account rules in `auth.py`, and file formats under `storage/`. `main.py` coordinates login and menus; menu handlers for future features show explicit not-yet-implemented messages.

**Tech Stack:** Python 3.10+, standard library (`dataclasses`, `datetime`, `hashlib`, `hmac`, `secrets`, `pickle`, `unittest`), Git, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-06-library-console-main-design.md`

## Global Constraints

- Use Python 3.10+ and the standard library only.
- The final application is an interactive Vietnamese Console program; no Flask, web templates, JavaScript, database, or network service.
- Initialize a local repository at `D:\quản lý thư viện\library-management`, with branch `main`; do not configure a remote or push.
- Commit the current Flask project as a recoverable baseline before converting the final tree.
- Use `LOAN_DAYS = 14`, `MAX_ACTIVE_LOANS = 3`, `FINE_PER_DAY = 1000`.
- Use `data/books.txt`, `data/members.txt`, `data/accounts.txt`, and `data/loans.dat`; leave legacy `data/library.txt` and ignored `data/library.dat` untouched and never load them as Console data.
- Data text rows are UTF-8 with `|` separators; reject delimiter characters in field values and report malformed rows with their source line number.
- Use `is_deleted` as integer `0` or `1`; never reuse IDs, including soft-deleted IDs.
- Persist only salted PBKDF2-HMAC-SHA256 password hashes; local demo account is `admin` / `admin123`.
- Services must not call `input()` or `print()`; invalid domain data raises Vietnamese `ValueError`.
- Use `unittest`; validate with `python -m unittest discover -s tests -v` and `python -m compileall .`.
- Foundation scope is plan Tasks 1–4 only; book/member/loan features remain explicitly marked as future tasks.
- Every created commit message includes `Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>`.

## Review Focus

- Missing account file creates a default hashed admin account; an existing account file is never silently replaced — test in Task 4.
- Invalid UTF-8, unreadable paths, or `|` in a field must be visible and must not yield success-shaped data — test in Task 3.
- Incorrect password, unknown user, malformed hash, or empty password never authenticates — test in Task 4.
- Invalid text/integer input must be retried without escaping as `ValueError`; accepted text is trimmed — test in Task 2.
- A user selecting an unfinished feature must return to the menu, while `0` at the main menu logs out and `0` at login exits — test in Task 4.

---

### Task 1: Establish `main`, project configuration, and onboarding documentation

**Files:**
- Create: Git repository metadata at `library-management/.git` and local `main` branch
- Modify: `.gitignore`
- Modify: `README.md`
- Create: `config.py`
- Create: `tests/test_config.py`
- Create: `.github/workflows/tests.yml`
- Create: `docs/PROJECT_BRIEF.md`
- Create: `docs/FLOWS.md`
- Create: `docs/DATA_CONTRACTS.md`
- Create: `docs/TASKS.md`
- Create: `docs/IDEA_CHECKLIST.md`
- Create: `docs/TEST_CASES.md`
- Create: `docs/DEMO.md`
- Create: `docs/SUMMARY_TEMPLATE.md`
- Modify: `docs/superpowers/plans/2026-12-05-library-management.md`

**Interfaces:**
- `config.py` exports `LOAN_DAYS: int = 14`, `MAX_ACTIVE_LOANS: int = 3`, `FINE_PER_DAY: int = 1000`, and absolute project-root paths `BOOKS_PATH: str`, `MEMBERS_PATH: str`, `ACCOUNTS_PATH: str`, and `LOANS_PATH: str`.
- Paths resolve relative to the project root, not the current terminal directory.
- Documentation lists the final Console tree, setup/run/test commands, data schemas, plan stages, branch/PR rules, demo credentials, and clearly marks features not yet implemented.

- [ ] **Step 1: Record and verify the current Flask baseline before conversion.** Run the current full unittest suite and `python -m compileall library app.py`; both must pass. Initialize Git in this directory with `git init --initial-branch=main`, add and commit the current files with a message describing the recoverable Flask baseline and the required Co-authored-by trailer. Ensure ignored generated files such as `data/library.dat` and `__pycache__` are not staged.
- [ ] **Step 2: Add a failing config test** in `tests/test_config.py` asserting the three business constants, four exact data filenames, and project-root-relative paths when the process working directory differs.
- [ ] **Step 3: Run `python -m unittest tests.test_config -v`** and confirm failure because `config.py` is absent.
- [ ] **Step 4: Add `config.py`, `.gitignore`, and a GitHub Actions workflow.** Ignore `.venv/`, `__pycache__/`, bytecode, `data/accounts.txt`, `data/loans.dat`, temporary files, and backups; keep text sample files trackable. CI checks out the project, sets up Python 3.10 and 3.13, then runs the full unittest and compile commands.
- [ ] **Step 5: Write the documentation files** with the approved Console scope and exact config paths: project brief (goal/scope), flows (login and planned book/member/loan actions), data contracts (fields and storage rows), tasks (the full 15-task roadmap and A/B/C assignment labels), idea checklist (questions/checks for the course approver), test cases (steps/expected/tester/date/result columns), demo agenda, and summary prompts (learning, challenges, contributions, AI use). Do not invent member identities or completed features.
- [ ] **Step 6: Write the foundation README** with the final Console tree, Python-only setup, commands, current status, data formats, team workflow, and planned feature roadmap. Mark `python main.py` as “foundation in progress” until Task 4; do not claim future feature menus work.
- [ ] **Step 7: Mark the previous Flask plan as superseded** by linking the new Console design and plan, without deleting the historical plan.
- [ ] **Step 8: Run `python -m unittest tests.test_config -v`, the existing full suite, and `python -m compileall .`; verify all succeed.**
- [ ] **Step 9: Commit Task 1** on `main` with the required Co-authored-by trailer.

### Task 2: Add domain dataclasses and shared terminal helpers

**Files:**
- Create: `models.py`
- Create: `ui.py`
- Create: `tests/test_models.py`
- Create: `tests/test_ui.py`

**Interfaces:**
- `Book(book_id: str, title: str, author: str, category: str, year: int, total: int, available: int, is_deleted: int = 0)`
- `Member(member_id: str, name: str, contact: str, is_deleted: int = 0)`
- `Loan(loan_id: str, book_id: str, member_id: str, borrow_date: date, due_date: date, return_date: date | None = None)`
- `Account(username: str, password_hash: str)`
- `AppState(books: list[Book], members: list[Member], loans: list[Loan], accounts: list[Account])`; each list uses `field(default_factory=list)`.
- `ask_text(prompt: str, allow_empty: bool = False) -> str`: trim; reprompt on blank unless allowed.
- `ask_int(prompt: str, min_value: int, max_value: int) -> int`: parse and reprompt until within the inclusive range.
- `confirm(prompt: str) -> bool`: accept `y/yes/c/có` and `n/no/k/không`, case-insensitive; reprompt otherwise.
- `print_table(headers: list[str], rows: list[list[str]]) -> None`: render a readable aligned terminal table without mutating input.

- [ ] **Step 1: Write tests** for dataclass defaults/field equality and UI trimming, allowed/disallowed empty text, invalid integer then valid integer, lower/upper integer bounds, confirmation retries, and empty/non-empty table rendering.
- [ ] **Step 2: Run `python -m unittest tests.test_models tests.test_ui -v`** and confirm expected import failures.
- [ ] **Step 3: Implement only the dataclasses and shared UI functions** with standard-library code. Ensure invalid user input is handled by re-prompting at the UI boundary, not by domain services.
- [ ] **Step 4: Run `python -m unittest tests.test_models tests.test_ui -v` and the complete unittest suite**; verify they pass.
- [ ] **Step 5: Commit Task 2** on `main` with the required Co-authored-by trailer.

### Task 3: Implement safe UTF-8 delimited text storage primitives

**Files:**
- Create: `storage/__init__.py`
- Create: `storage/text_io.py`
- Create: `tests/test_text_io.py`

**Interfaces:**
- `read_records(path: str) -> list[tuple[int, list[str]]]`: ensure parent/file exist; skip blank lines; return original 1-based line number and split fields for each nonblank line.
- `write_records(path: str, rows: list[list[str]]) -> None`: validate rows, write UTF-8 text with `|` separators to a sibling temporary file, and atomically replace destination.
- `backup_corrupt(path: str) -> str`: copy the corrupt file to `path + ".bak"` and return the backup path.
- `read_records` and `write_records` accept the config path strings but use temporary directories in tests.

- [ ] **Step 1: Write tests** for missing file/parent creation, round-tripping Vietnamese fields, preserving real line numbers around blank lines, invalid UTF-8 and directory-path errors, rejecting `|` and newline characters in values, atomic-write failure leaving the old destination intact, and creating/returning the `.bak` copy.
- [ ] **Step 2: Run `python -m unittest tests.test_text_io -v`** and confirm expected import failures.
- [ ] **Step 3: Implement the three functions** using `pathlib`, UTF-8, `tempfile.NamedTemporaryFile` in the destination directory, `os.replace`, and cleanup in `finally`; allow filesystem/encoding failures to surface explicitly.
- [ ] **Step 4: Run `python -m unittest tests.test_text_io -v` and the complete unittest suite**; verify they pass.
- [ ] **Step 5: Commit Task 3** on `main` with the required Co-authored-by trailer.

### Task 4: Add account persistence, authentication, and a runnable Console entry point

**Files:**
- Create: `auth.py`
- Create: `storage/accounts_file.py`
- Create: `menus/__init__.py`
- Create: `menus/books_menu.py`
- Create: `menus/members_menu.py`
- Create: `menus/loans_menu.py`
- Create: `menus/reports_menu.py`
- Create: `tests/test_auth.py`
- Create: `tests/test_accounts_file.py`
- Create: `tests/test_main.py`
- Create: `main.py`
- Modify: `README.md`
- Modify: `.gitignore`
- Remove: `tests/test_web.py`
- Remove: `tests/test_services.py`
- Remove: `tests/test_storage.py`
- Remove: `tests/test_loans.py`
- Remove: `app.py`
- Remove: `requirements.txt`
- Remove: `library/`
- Remove: `templates/`
- Remove: `static/`
- Modify: `docs/superpowers/plans/2026-12-05-library-management.md` (superseded notice only)

**Interfaces:**
- `hash_password(password: str) -> str`: return versioned salted PBKDF2-HMAC-SHA256 data; use at least 600,000 iterations and a random salt.
- `check_login(accounts: list[Account], username: str, password: str) -> bool`: compare safely; malformed hash formats fail closed.
- `load_accounts(path: str = ACCOUNTS_PATH) -> tuple[list[Account], list[str]]`: parse `username|password_hash`; if missing, create `admin` / `admin123` with a derived hash and persist it; malformed rows produce line-numbered warnings.
- `save_accounts(accounts: list[Account], path: str = ACCOUNTS_PATH) -> None`: persist through `text_io` without plaintext passwords.
- `run_app(accounts_path: str = ACCOUNTS_PATH) -> None`: load accounts, show warnings, prompt login, show the main menu after valid login, log out to login, and exit on `0` at login.
- `main() -> None`: call `run_app()`; module guard runs `main`.
- Menu modules export `run_books_menu(state: AppState)`, `run_members_menu(state: AppState)`, and `run_loans_menu(state: AppState)`; each prints an explicit not-yet-implemented notice and returns to main menu.
- `menus/reports_menu.py` exports `run_reports_menu(state: AppState)` for the fourth main-menu option.

- [ ] **Step 1: Write authentication tests** for correct password, wrong password, unknown user, empty password, malformed hash fail-closed behavior, random-salt hashes, and hashes not containing the plaintext password.
- [ ] **Step 2: Write account-storage tests** for creating/persisting the default account only when the file is absent, reloading the hash, parsing malformed rows into warnings, and never replacing an existing account file with a default.
- [ ] **Step 3: Run `python -m unittest tests.test_auth tests.test_accounts_file -v`** and confirm expected import failures.
- [ ] **Step 4: Implement account hashing and file handling.** Encode hashes as `pbkdf2_sha256$iterations$salt_hex$digest_hex`; reject unknown versions or malformed components; use `hmac.compare_digest`; never log or print entered passwords.
- [ ] **Step 5: Write main-loop tests** for invalid login retry, successful login, main-menu option routing, unfinished feature message returning to menu, `0` logout returning to login, and `0` at login exiting.
- [ ] **Step 6: Run `python -m unittest tests.test_main -v`** and confirm the intended failures before implementing `main.py`.
- [ ] **Step 7: Implement the four menu stubs and `main.py`.** Keep input/output in the CLI layer; menu options are `1` books, `2` members, `3` borrow/return, `4` overdue/statistics, and `0` logout. At this stage, options 1–4 show concise “chưa triển khai” messages and remain safely returnable. If `accounts.txt` exists but contains no valid accounts, report the warnings and allow the user to exit rather than creating/replacing the file or looping on an impossible login.
- [ ] **Step 8: Finalize README** with `python main.py`, default credentials, the four data formats, password-hash caveat, current implemented/future features, test/compile commands, directory map, team responsibilities, and feature-branch/PR workflow.
- [ ] **Step 9: Remove Flask-only source and dependency files** listed above after the Console entry point and tests are green. Keep `data/library.txt` and ignored `data/library.dat` untouched; Console loaders must never read them.
- [ ] **Step 10: Run `python -m unittest discover -s tests -v`, `python -m compileall .`, and the documented manual `python main.py` login/menu/logout scenario.** Confirm all pass and the old Flask test modules are removed or replaced.
- [ ] **Step 11: Commit Task 4** on `main` with the required Co-authored-by trailer; verify `git status --short` is empty and `git log --oneline --decorate -5` shows the recoverable baseline plus foundation commits.

