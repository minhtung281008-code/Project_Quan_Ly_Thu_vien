# Library Console Main-Branch Foundation — Design

## Intent

Turn the existing `library-management` project into the Console Python application described by the user's Claude implementation plan. The user chose conversion of this project rather than a second Console project; the Flask website is no longer the target product. The goal for this first stage is a detailed, reviewable `main` branch foundation that a three-person student team can understand and extend task by task.

The reference repository is `kiethk/fbus-shuttle-reservation`. Its useful qualities are a clear top-level README, explicit directory responsibilities, setup and run instructions, business/API documentation, QA guidance, and a documented branch/PR workflow. Its Java/Spring, Next.js, PostgreSQL, and deployment stack are explicitly not part of this Python Console project.

## Approaches

1. **Convert the existing `library-management` project into the planned Console app (selected by the user).** Reuse the requested project location, create a local Git repository with `main`, and replace the Flask product surface with the Console structure and documentation. This matches the supplied plan and avoids maintaining two competing implementations.
2. **Create a separate Console repository and keep the Flask website.** This would preserve both products but conflicts with the user's explicit choice to convert the current project.
3. **Keep the Flask website and only add Console documentation.** This would leave the actual project and its main branch inconsistent with the Console plan.

## Goals

- Establish a local Git repository whose default branch is `main`; no remote is configured and nothing is pushed.
- Make the initial `main` branch clear and useful: project overview, architecture/tree, setup, run/test instructions, data formats, team workflow, demo guidance, and the task plan.
- Follow the plan's first foundation tasks: `config.py`, dataclass models and `AppState`, shared terminal input/output helpers, resilient text-file primitives, password authentication/account persistence, and a runnable `main.py` with the four main menu entries wired to clearly marked not-yet-implemented menu handlers.
- Use Python 3.10+ and the standard library only.
- Keep service functions independent of terminal I/O and report invalid user data with Vietnamese `ValueError` messages.
- Preserve the ability to recover the current Flask version from Git history by recording the current project as an initial baseline before the Console conversion. The final `main` tree is the Console project.
- Record implementation and verification steps in focused commits on `main` for the initial foundation; later tasks can follow the documented feature-branch/PR workflow.

## Non-goals

- Implement the full book, member, loan, search, persistence, statistics, and demo feature set in this first foundation stage. Those remain the subsequent tasks in the supplied plan.
- Implement the optional Flask web interface, React/Next.js, a database, deployment, or third-party packages.
- Create a GitHub repository, remote, issues, project board, or push commits without a separate request.
- Claim the sample authentication mechanism is production-ready.

## Constraints and decisions

- The local workspace currently contains a Flask app under `library-management`, but neither it nor its parent is a Git repository. The chosen repository root will be `D:\quản lý thư viện\library-management`.
- The existing Flask implementation will be preserved in the initial Git baseline commit before the final tree is converted; it will not be copied into an extra runtime subfolder. This avoids silently losing the existing work while keeping the final project focused.
- The Claude plan's data contract is the source of truth:
  - `Book(book_id, title, author, category, year, total, available, is_deleted)`
  - `Member(member_id, name, contact, is_deleted)`
  - `Loan(loan_id, book_id, member_id, borrow_date, due_date, return_date)`
  - `Account(username, password_hash)`
  - `AppState(books, members, loans, accounts)`
- Constants and files follow the plan: `LOAN_DAYS = 14`, `MAX_ACTIVE_LOANS = 3`, `FINE_PER_DAY = 1000`; `data/books.txt`, `data/members.txt`, `data/accounts.txt`, and `data/loans.dat`.
- The reference's main-branch documentation practices will be adapted to a single-process Console app: README, `docs/` requirements/flows/contracts/tasks/QA/demo/summary, `.gitignore`, a standard-library unittest suite, and a lightweight GitHub Actions test workflow. No backend/frontend split is appropriate for this product.
- Password storage must not be plaintext. Use a standard-library salted PBKDF2-HMAC-SHA256 hash rather than a fast unsalted SHA-256 digest; document demo-only default credentials and that the app is not a production authentication system.
- Existing `data/library.txt` and ignored `data/library.dat` belong to the Flask schema and must not be overwritten as if they were Console records. Console storage will use only the separately named plan files.
- The approved plan's example/admin credentials are `admin` / `admin123`. Account initialization should create the default record only when `accounts.txt` does not exist and must persist only a password hash.
- Initial branch/repository operations are local only. Do not configure origin, push, create remote branches, or publish the demo credentials/data.
- Persistence behavior follows the plan: missing text data files are created; malformed delimited rows are skipped with a Vietnamese warning containing the line number; text writes use a sibling temporary file and atomic replace; malformed binary loan data is backed up as `.bak`, reported, and loaded as an empty loan list rather than crashing. Duplicate IDs include soft-deleted records, generated IDs do not reuse them, and each user-visible mutation is saved after it succeeds.
- Search is partial, case-insensitive, and limited to the fields specified by each task: book ID/title/author, and member ID/name. Sort keys are the explicit values in the plan; unsupported keys raise `ValueError`.
- Loan rules are exactly those in the plan: 14 days, at most three active loans per member, 1,000 VND per late day, no borrowing deleted/unavailable records, and return of an already-returned loan is rejected. Renewals are not part of this project.
- The program is a synchronous, single-user local CLI, so no multi-user locking or concurrent transactions are required. Validate each operation before changing in-memory state, then persist it; report persistence failures instead of showing success.
- Terminal output is for human use in Vietnamese, not a machine-readable protocol. The menu loops until the user chooses the documented exit option; normal termination uses exit code 0, and unexpected storage failures are surfaced clearly. CSV import/export and web/API schemas are out of scope.

## Main-branch foundation scope

The first delivery is the common base (equivalent to the plan's Tasks 1–4), not the whole four-week roadmap:

1. Repository and docs: README, ignore rules, config, project structure, idea checklist, data-contract and workflow documentation.
2. Models and UI helpers: dataclasses, `AppState`, safe/re-prompting `ask_text`/`ask_int`, `confirm`, and `print_table`.
3. Text storage primitives: UTF-8 `read_records`, atomic `write_records`, and explicit corrupt-file backup helper.
4. Authentication and entry point: accounts file load/save, password hash/check, login/logout loop, four menu choices, and graceful exit. Feature-specific menus can show a clear “chưa triển khai” message until their roadmap task is completed.
5. Tests for each foundation component, with the full standard-library test suite passing before the foundation commit.

## Acceptance criteria

- `git status` is clean on local branch `main` after the foundation commit(s); the pre-conversion Flask snapshot is reachable in Git history.
- The final tracked tree is Console-oriented and includes the documented structure and onboarding material.
- `python main.py` starts, can authenticate using the documented local demo account, shows the main menu, returns from menu to login, and exits cleanly.
- `python -m unittest discover -s tests -v` and `python -m compileall .` succeed.
- No Flask dependency or web-only template/static files remain in the final Console tree; stale web data is retained but ignored by Console loaders.
- README paths, commands, credentials, data formats, branch policy, and current feature completion status match the implementation.

## Builder-resolved details

- Exact section ordering and Markdown formatting for README and `docs/`.
- The precise allowed bounds for generic `ask_int` and the table layout in `print_table`.
- A concise, consistent Vietnamese phrasing for not-yet-implemented menu notices and storage warnings.
- The initial seed records beyond the required default admin; do not invent team member names or claim unverified contributions.
- Use a clear non-zero exit only for an unrecoverable startup/storage failure; ordinary invalid input is re-prompted or reported and leaves the program usable.
