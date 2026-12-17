from typing import Optional
from src.shared.models.types import DashboardMetrics
from src.shared.services.report_service import ReportService


class DashboardState:
    """State for dashboard metrics, charts, anomalies, and recent incidents."""

    def __init__(self, report_service: ReportService) -> None:
        self.report_service = report_service
        self.metrics: Optional[DashboardMetrics] = None

    def load(self) -> DashboardMetrics:
        self.metrics = self.report_service.get_dashboard_metrics()
        return self.metrics
