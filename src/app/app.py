import tkinter as tk
from typing import Dict
from src.app.auth_guard import AuthGuard
from src.pages.dashboard.dashboard_page import DashboardPage
from src.pages.login.login_page import LoginPage
from src.pages.profile.profile_page import ProfilePage
from src.pages.report_history.report_history_page import ReportHistoryPage
from src.pages.upload.upload_page import UploadPage
from src.shared.components.app_layout import AppLayout
from src.shared.components.state_view import StateView
from src.shared.models.types import User
from src.shared.services.auth_service import AuthService
from src.shared.services.log_service import LogService
from src.shared.services.profile_service import ProfileService
from src.shared.services.report_service import ReportService
from src.shared.theme.theme_manager import ThemeManager


PAGE_TITLES: Dict[str, str] = {
    "dashboard": "Dashboard",
    "upload": "Upload Logs",
    "report_history": "Report History",
    "profile": "Profile",
}


class LogAnalyserApp:
    """Root application controller managing window, services, auth guard, and routing."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Log Analyser")
        self.root.geometry("1280x760")
        self.root.minsize(1280, 720)

        self.theme = ThemeManager(root, initial_theme="dark")
        self.auth_service = AuthService()
        self.log_service = LogService()
        self.report_service = ReportService()
        self.profile_service = ProfileService()
        self.auth_guard = AuthGuard(self.auth_service)

        self.layout: AppLayout | None = None
        self.current_view: tk.Widget | None = None
        self._current_route: str = "dashboard"
        self.theme.subscribe(self._on_theme_changed)
        self.show_login()

    def _clear_root(self) -> None:
        for child in self.root.winfo_children():
            child.destroy()
        self.layout = None
        self.current_view = None

    def show_login(self) -> None:
        self._clear_root()
        login_view = LoginPage(self.root, self.theme, self.auth_service, self._on_authenticated)
        login_view.pack(fill="both", expand=True)
        self.current_view = login_view

    def _on_authenticated(self, user: User) -> None:
        self._clear_root()
        self.layout = AppLayout(self.root, self.theme, self.navigate, self._on_sign_out)
        self.layout.pack(fill="both", expand=True)
        self.layout.sidebar.set_user_initials(user.name)
        self.navigate("dashboard")

    def _on_theme_changed(self) -> None:
        if self.layout is not None and self.auth_guard.is_authenticated():
            self.navigate(self._current_route)

    def _on_sign_out(self) -> None:
        self.auth_service.sign_out()
        self.show_login()

    def navigate(self, route: str) -> None:
        if not self.auth_guard.is_authenticated():
            self.show_login()
            return
        if self.layout is None:
            return

        self._current_route = route
        self.layout.sidebar.set_active(route)

        for child in self.layout.content_frame.winfo_children():
            child.destroy()

        if route == "dashboard":
            DashboardPage(self.layout.content_frame, self.theme, self.report_service).pack(fill="both", expand=True)
            return

        if route == "upload":
            UploadPage(
                self.layout.content_frame,
                self.theme,
                self.log_service,
                on_analysis_complete=lambda rep: (
                    self.report_service.add_report(rep),
                    self.profile_service.record_analysis(),
                    self.navigate("report_history"),
                ),
            ).pack(fill="both", expand=True)
            return

        if route == "report_history":
            ReportHistoryPage(self.layout.content_frame, self.theme, self.report_service).pack(fill="both", expand=True)
            return

        if route == "profile":
            ProfilePage(self.layout.content_frame, self.theme, self.auth_service, self.profile_service).pack(fill="both", expand=True)
            return

        StateView(
            self.layout.content_frame,
            self.theme,
            state="empty",
            title=f"{PAGE_TITLES.get(route, route)} (Coming Next)",
            message="This page will be built in the next step.",
        ).pack(fill="both", expand=True)
