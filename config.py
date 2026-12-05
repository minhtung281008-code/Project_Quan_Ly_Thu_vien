from pathlib import Path


LOAN_DAYS: int = 14
MAX_ACTIVE_LOANS: int = 3
FINE_PER_DAY: int = 1000

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"

BOOKS_PATH: str = str(DATA_DIR / "books.txt")
MEMBERS_PATH: str = str(DATA_DIR / "members.txt")
ACCOUNTS_PATH: str = str(DATA_DIR / "accounts.txt")
LOANS_PATH: str = str(DATA_DIR / "loans.dat")
