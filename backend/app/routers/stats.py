"""FastAPI router for Dashboard KPI stats, CSV export, and .txt/.dat snapshot."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response

from ..deps import SessionUser, require_librarian
from ..schemas.loan import DashboardStats, SnapshotResponse
from ..services import report_service

router = APIRouter(tags=["Stats & Reports"])


@router.get("/api/stats", response_model=DashboardStats)
def get_stats(
    _librarian: SessionUser = Depends(require_librarian),
) -> DashboardStats:
    """Return library KPI summary and chart datasets (librarian only)."""
    return report_service.get_dashboard_stats()


@router.get("/api/reports/export.csv")
def get_export_csv(
    _librarian: SessionUser = Depends(require_librarian),
) -> Response:
    """Download UTF-8-BOM CSV report of all loans (librarian only)."""
    csv_content = report_service.export_loans_csv()
    return Response(
        content=csv_content.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="libraflow-loans-report.csv"'
        },
    )


@router.post("/api/reports/snapshot", response_model=SnapshotResponse)
def post_snapshot(
    _librarian: SessionUser = Depends(require_librarian),
) -> SnapshotResponse:
    """Export atomic snapshot to data/books.txt (UTF-8) and data/loans.dat (pickle)."""
    return report_service.write_snapshot()
