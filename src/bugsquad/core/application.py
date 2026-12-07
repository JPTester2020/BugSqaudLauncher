"""Small Qt bridge for application-level settings."""

import qtawesome as qta
from PySide6.QtCore import (
    Property,
    QBuffer,
    QIODevice,
    QObject,
    QSettings,
    QSize,
    QUrl,
    Slot,
)

from bugsquad.backend.bug_report_model import BugReportModel
from bugsquad.backend.diagnostics_model import DiagnosticsModel
from bugsquad.backend.games.game_manager import GameManager
from bugsquad.backend.games.library_model import GameLibraryModel
from bugsquad.backend.performance.fps_heatmap_model import FpsHeatmapModel
from bugsquad.backend.performance.hardware_controller import HardwareController
from bugsquad.core.paths import (
    get_app_icon_path,
    get_database_path,
    get_reports_path,
)
from bugsquad.database.game_repository import GameRepository
from bugsquad.update_manager import UpdateManager


class ApplicationController(QObject):
    """Expose basic persistent settings to QML."""

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._settings = QSettings()
        self._update_manager = UpdateManager(self)
        self._game_repository = GameRepository(get_database_path())
        self._game_manager = GameManager(self._game_repository, parent=self)
        self._game_library = GameLibraryModel(
            self._game_repository, self._game_manager, self
        )
        self._hardware_monitor = HardwareController(self)
        self._fps_heatmap = FpsHeatmapModel(self)
        self._diagnostics = DiagnosticsModel(self)
        self._bug_reports = BugReportModel(get_reports_path(), self)
        self._icon_cache: dict[tuple[str, str], str] = {}

    @Property(str, constant=True)
    def app_icon_source(self) -> str:
        """Expose the application icon as a local-file URL for QML."""
        return QUrl.fromLocalFile(str(get_app_icon_path())).toString()

    @Property(QObject, constant=True)
    def game_library(self) -> GameLibraryModel:
        """Expose the game library model to the QML context."""
        return self._game_library

    @Property(QObject, constant=True)
    def hardware_monitor(self) -> HardwareController:
        """Expose live hardware metrics to QML."""
        return self._hardware_monitor

    @Property(QObject, constant=True)
    def fps_heatmap(self) -> FpsHeatmapModel:
        """Expose imported frame-presentation samples to QML."""
        return self._fps_heatmap

    @Property(QObject, constant=True)
    def diagnostics(self) -> DiagnosticsModel:
        """Expose the searchable application log model."""
        return self._diagnostics

    @Property(QObject, constant=True)
    def bug_reports(self) -> BugReportModel:
        """Expose persisted bug reports to QML."""
        return self._bug_reports

    @Property(QObject, constant=True)
    def update_manager(self) -> UpdateManager:
        """Expose the GitHub release updater to the top toolbar."""
        return self._update_manager

    @Slot(str, result=str)
    def setting(self, key: str) -> str:
        """Read a setting as a string, returning an empty string if absent."""
        return str(self._settings.value(key, ""))

    @Slot(str, str)
    def set_setting(self, key: str, value: str) -> None:
        """Persist a string setting."""
        self._settings.setValue(key, value)
        self._settings.sync()

    @Slot(str, str, result=str)
    def icon_source(self, icon_name: str, color: str) -> str:
        """Render and cache a QtAwesome icon as a QML-friendly image URL."""
        cache_key = (icon_name, color)
        if cache_key in self._icon_cache:
            return self._icon_cache[cache_key]

        icon = qta.icon(icon_name, color=color)
        if icon.isNull():
            return ""
        image_data = QBuffer()
        image_data.open(QIODevice.OpenModeFlag.WriteOnly)
        icon.pixmap(QSize(64, 64)).save(image_data, "PNG")
        source = "data:image/png;base64," + image_data.data().toBase64().toStdString()
        self._icon_cache[cache_key] = source
        return source

    @Slot()
    def shutdown(self) -> None:
        """Stop process polling before Qt destroys the application objects."""
        self._game_manager.close()
        self._hardware_monitor.shutdown()
