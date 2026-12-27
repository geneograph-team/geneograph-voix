from pathlib import Path
from unittest.mock import Mock

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog
from pytestqt.qtbot import QtBot
from test_scans import picture, tiff_with_pages
from test_window import App, Keys, app, editor  # pyright: ignore[reportUnusedImport]  # noqa: F401

from voix.ui.viewer import Viewer
from voix.ui.window import ABOVE, BESIDE, TABLE

CTRL = Qt.KeyboardModifier.ControlModifier


@pytest.fixture
def scans(tmp_path: Path) -> Path:
    folder = tmp_path / "Сканы"
    folder.mkdir()
    for number in range(1, 5):
        picture(folder / f"{number}.png", 1200, 1600 + number)
    return folder


def page(viewer: Viewer) -> str:
    return viewer.scan.place.path.name if viewer.scan else ""


def test_viewing_never_disturbs_dictation_or_typing(app: App, scans: Path, qtbot: QtBot) -> None:  # noqa: F811
    window, viewer = app.window, app.window.viewer
    window.layouts[BESIDE].click()
    window.dictation.start()
    app.go(0, "Имя")
    viewer.open(scans / "1.png")
    qtbot.waitUntil(lambda: page(viewer) == "1.png")
    session = window.dictation._session  # pyright: ignore[reportPrivateUsage]
    window.dictation.speech_started(session, False)
    app.press(Keys.Key_PageDown, CTRL)
    app.press(Keys.Key_PageDown, CTRL)
    qtbot.waitUntil(lambda: page(viewer) == "3.png")
    for key in (Keys.Key_Plus, Keys.Key_Minus, Keys.Key_0, Keys.Key_R):
        app.press(key, CTRL)
    QTest.mouseClick(viewer.view.viewport(), Qt.MouseButton.LeftButton)
    viewer.back.click()
    qtbot.waitUntil(lambda: page(viewer) == "2.png")
    assert window.grid.hasFocus() and window.dictation.listening and window.dictation.current == app.cell(0, "Имя")
    window.dictation.cancel()
    app.say("анна")
    assert app.table.text(app.cell(0, "Имя")) == "Анна"

    app.press(Keys.Key_A, text="З")
    app.press(Keys.Key_PageDown, CTRL)
    qtbot.waitUntil(lambda: page(viewer) == "3.png")
    line = editor(app)
    assert line and line.text() == "З" and window.dictation.current == app.cell(0, "Фамилия")
    app.press(Keys.Key_Escape)


def test_zoom_and_rotation_stay_and_a_new_page_starts_at_its_top(
    app: App,  # noqa: F811
    scans: Path,
    qtbot: QtBot,
) -> None:
    viewer, view = app.window.viewer, app.window.viewer.view
    app.window.layouts[BESIDE].click()
    viewer.open(scans)
    qtbot.waitUntil(lambda: page(viewer) == "1.png")
    qtbot.waitUntil(lambda: abs(view.zoom - (view.viewport().width() - 2) / 1200) < 0.001)
    assert view.horizontalScrollBar().maximum() == 0
    spot, at = view.mapToScene(QPoint(200, 150)), QPoint(200, 150)
    view.zoom_by(3, at)
    moved = view.mapFromScene(spot) - at
    assert abs(moved.x()) <= 1 and abs(moved.y()) <= 1
    view.rotate_by(90)
    zoom = view.zoom
    viewer.turn(1)
    qtbot.waitUntil(lambda: page(viewer) == "2.png")
    assert (view.zoom, view.rotation, view.fit) == (zoom, 90, "")
    corner = view.corner()
    assert abs(corner.x()) < 2 and abs(corner.y() - 1602) < 2  # The left bottom of the scan is on top now.


def test_the_place_and_layout_return_after_a_restart(app: App, scans: Path, tmp_path: Path, qtbot: QtBot) -> None:  # noqa: F811
    tiff_with_pages(scans / "5.tif")
    viewer = app.window.viewer
    app.window.layouts[ABOVE].click()
    viewer.open(scans / "3.png")
    qtbot.waitUntil(lambda: page(viewer) == "3.png")
    viewer.view.zoom_by(4)
    viewer.view.hold(QPointF(300, 700), QPoint(0, 0))
    zoom, sizes = viewer.view.zoom, app.window.splitter.sizes()
    app.close()

    again = App(tmp_path)
    viewer = again.window.viewer
    qtbot.waitUntil(lambda: page(viewer) == "3.png")
    corner = viewer.view.corner()
    assert viewer.view.zoom == zoom and abs(corner.x() - 300) < 2 and abs(corner.y() - 700) < 2
    assert again.window.layouts[ABOVE].isChecked() and again.window.splitter.sizes() == sizes
    viewer.turn(3)
    qtbot.waitUntil(lambda: page(viewer) == "5.tif")
    assert "page 2 of 3" in viewer.label.text()
    viewer.turn(-3)
    qtbot.waitUntil(lambda: page(viewer) == "3.png")
    again.window.layouts[TABLE].click()
    again.press(Keys.Key_PageDown, CTRL)
    again.close()

    # Without its drive the place stays remembered, and nothing is loaded until the scan is shown.
    moved = scans.rename(tmp_path / "Другой диск")
    again = App(tmp_path)
    assert again.window.viewer.scan is None
    again.window.layouts[BESIDE].click()
    qtbot.waitUntil(lambda: "not found" in again.window.viewer.note.text())
    again.close()
    moved.rename(scans)
    again = App(tmp_path)
    qtbot.waitUntil(lambda: page(again.window.viewer) == "3.png")
    again.close()


def test_f6_reaches_the_scan(app: App, scans: Path, qtbot: QtBot) -> None:  # noqa: F811
    app.window.layouts[BESIDE].click()
    app.window.viewer.open(scans)
    qtbot.waitUntil(lambda: page(app.window.viewer) == "1.png")
    places = [app.window.listen, app.window.viewer.view, app.window.grid]
    for place in places:
        app.press(Keys.Key_F6)
        assert QApplication.focusWidget() is place


def test_the_empty_area_offers_to_open_a_folder_or_an_image(
    app: App,  # noqa: F811
    scans: Path,
    qtbot: QtBot,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    window, viewer = app.window, app.window.viewer
    window.layouts[ABOVE].click()
    assert viewer.open_folder.isVisible() and viewer.open_image.isVisible() and not viewer.open_button.isVisible()
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", Mock(return_value=str(scans)))
    viewer.open_folder.click()
    qtbot.waitUntil(lambda: page(viewer) == "1.png")
    assert not viewer.open_folder.isVisible() and viewer.open_button.isVisible()


def test_the_wheel_zooms_and_arrows_turn_pages(app: App, scans: Path, qtbot: QtBot) -> None:  # noqa: F811
    viewer, view = app.window.viewer, app.window.viewer.view
    app.window.layouts[BESIDE].click()
    viewer.open(scans)
    qtbot.waitUntil(lambda: page(viewer) == "1.png")

    def wheel(turn: int, modifier: Qt.KeyboardModifier = Qt.KeyboardModifier.NoModifier) -> None:
        at = QPointF(100, 100)
        place = view.viewport().mapToGlobal(at)
        buttons, phase = Qt.MouseButton.NoButton, Qt.ScrollPhase.NoScrollPhase
        event = QWheelEvent(at, place, QPoint(), QPoint(0, turn), buttons, modifier, phase, False)
        QApplication.sendEvent(view.viewport(), event)

    before = view.zoom
    wheel(120)
    assert view.zoom > before
    wheel(-120)
    assert abs(view.zoom - before) < 0.001
    top = view.verticalScrollBar().value()
    wheel(-120, Qt.KeyboardModifier.ShiftModifier)
    assert abs(view.zoom - before) < 0.001 and view.verticalScrollBar().value() > top

    assert not viewer.back.isVisible() and viewer.forward.isVisible()
    assert viewer.forward.x() > view.width() / 2 and viewer.back.x() < view.width() / 2
    QTest.mouseClick(viewer.forward, Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: page(viewer) == "2.png")
    assert viewer.back.isVisible() and app.window.grid.hasFocus()
