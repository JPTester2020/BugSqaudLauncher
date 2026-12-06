from pathlib import Path

from PySide6.QtCore import QCoreApplication, QUrl

from bugsquad.backend.games.game_manager import GameManager
from bugsquad.backend.games.library_model import GameLibraryModel
from bugsquad.database.game_repository import GameRepository


def test_library_model_registration_search_and_favorites(tmp_path: Path) -> None:
    app = QCoreApplication.instance() or QCoreApplication([])
    executable = tmp_path / "game.exe"
    executable.write_text("harmless test file", encoding="utf-8")
    repository = GameRepository(tmp_path / "library.sqlite3")
    manager = GameManager(repository)
    model = GameLibraryModel(repository, manager)
    errors: list[str] = []
    model.error_occurred.connect(errors.append)
    try:
        game_id = model.add_game("Model Game", str(executable), "QA", "")
        assert game_id
        assert model.rowCount() == 1
        index = model.index(0, 0)
        assert model.data(index, model.GameIdRole) == game_id
        assert model.data(index, model.NameRole) == "Model Game"
        assert model.data(index, model.ExistsRole) is True
        assert (
            Path(model.local_path(QUrl.fromLocalFile(str(executable)).toString()))
            == executable
        )

        model.set_search("no match")
        assert model.rowCount() == 0
        model.set_search("model")
        model.set_category("QA")
        assert model.rowCount() == 1
        model.toggle_favorite(game_id)
        assert model.data(model.index(0, 0), model.FavoriteRole) is True
        assert errors == []
    finally:
        manager.close()
        app.processEvents()
