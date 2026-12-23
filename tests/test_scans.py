import hashlib
import threading
import time
from collections.abc import Callable, Generator
from pathlib import Path

import pytest
from PySide6.QtGui import QColor, QImage

from voix import scans
from voix.scans import Place, Scan, ScanReader, natural

# Three pages of 2, 3 and 4 pixels wide, because Qt cannot write a TIFF with several pages.
WIDTHS = (2, 3, 4)


def tiff_with_pages(path: Path) -> None:
    data = bytearray(b"II*\0\0\0\0\0")
    link = 4
    for width in WIDTHS:
        pixels = len(data)
        data += bytes(width) + bytes(width % 2)
        data[link : link + 4] = len(data).to_bytes(4, "little")
        tags = ((256, width), (257, 1), (258, 8), (259, 1), (262, 1), (273, pixels), (277, 1), (278, 1), (279, width))
        data += len(tags).to_bytes(2, "little")
        for tag, value in tags:
            data += tag.to_bytes(2, "little") + b"\4\0\1\0\0\0" + value.to_bytes(4, "little")
        link = len(data)
        data += bytes(4)
    path.write_bytes(data)


def picture(path: Path, width: int = 5, height: int = 4) -> Path:
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(QColor("white"))
    assert image.save(str(path))
    return path


class Desk:
    def __init__(self) -> None:
        self.reader = ScanReader(lambda action: action())
        self.scan = Scan(Place(Path()))
        self._arrived = threading.Event()

    def _show(self, scan: Scan) -> None:
        self.scan = scan
        self._arrived.set()

    def ask(self, action: Callable[[Callable[[Scan], None]], None]) -> Scan:
        self._arrived.clear()
        action(self._show)
        assert self._arrived.wait(5)
        return self.scan

    def open(self, path: Path, page: int = 0) -> Scan:
        return self.ask(lambda show: self.reader.open(path, page, show))

    def move(self, by: int) -> Scan:
        return self.ask(lambda show: self.reader.move(self.scan, by, show))


@pytest.fixture
def desk() -> Generator[Desk]:
    desk = Desk()
    yield desk
    desk.reader.close()


def test_natural_order() -> None:
    names = ["лист 10.jpg", "Лист 2.jpg", "2.png", "10.png", "лист.jpg", "1а.png"]
    assert [p.name for p in sorted(map(Path, names), key=natural)] == [
        "1а.png", "2.png", "10.png", "лист.jpg", "Лист 2.jpg", "лист 10.jpg",
    ]  # fmt: skip


def test_pages_files_and_ends(desk: Desk, tmp_path: Path) -> None:
    folder = tmp_path / "Метрическая книга 1847"
    folder.mkdir()
    for name in ("скан 1.png", "скан 10.bmp"):
        picture(folder / name)
    tiff_with_pages(folder / "скан 2.tif")
    (folder / "опись.txt").write_text("не скан", "utf-8")
    before = {p: hashlib.sha256(p.read_bytes()).digest() for p in folder.iterdir()}

    scan = desk.open(folder)
    assert (scan.place.path.name, len(scan.files), scan.first, scan.last) == ("скан 1.png", 3, True, False)
    seen = [(s.place.path.name, s.place.page, s.sizes[0].width()) for s in (desk.move(1) for _ in range(5))]
    assert seen == [("скан 2.tif", 0, 2), ("скан 2.tif", 1, 3), ("скан 2.tif", 2, 4)] + [("скан 10.bmp", 0, 5)] * 2
    assert desk.scan.last
    back = desk.move(-1)
    assert (back.place.page, back.pages) == (2, 3)
    assert desk.move(-9).first
    assert desk.open(folder / "скан 2.tif", 1).sizes[0].width() == 3
    assert {p: hashlib.sha256(p.read_bytes()).digest() for p in folder.iterdir()} == before


def test_a_bad_file_is_explained_and_can_be_passed(desk: Desk, tmp_path: Path) -> None:
    picture(tmp_path / "1.png")
    (tmp_path / "2.jpg").write_bytes(b"not an image")
    whole = picture(tmp_path / "3.png", 400, 400).read_bytes()
    (tmp_path / "3.png").write_bytes(whole[: len(whole) // 2])
    picture(tmp_path / "4.png")
    desk.open(tmp_path / "1.png")
    assert "damaged" in desk.move(1).problem
    assert "damaged" in desk.move(1).problem
    assert not desk.move(1).problem
    (tmp_path / "4.png").unlink()
    assert "not found" in desk.open(tmp_path / "4.png").problem
    assert "not found" in desk.open(tmp_path / "gone" / "4.png").problem
    empty = tmp_path / "empty"
    empty.mkdir()
    assert "no supported images" in desk.open(empty).problem


def test_large_pages_are_reduced_or_refused_and_not_read_ahead(
    desk: Desk, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    picture(tmp_path / "1.png")
    picture(tmp_path / "2.jpg", 4000, 3000)
    monkeypatch.setattr(scans, "LARGEST_AHEAD", 40)
    desk.open(tmp_path)
    full = desk.move(1)
    assert full.sizes[0].width() == 4000 and not full.reduced and full.sizes[-1].width() <= 1500
    monkeypatch.setattr(scans, "LARGEST", 41)
    reduced = desk.open(tmp_path / "2.jpg")
    assert reduced.reduced and 1000 < reduced.sizes[0].width() < 4000


def test_only_the_last_page_asked_for_arrives(tmp_path: Path) -> None:
    for number in range(30):
        picture(tmp_path / f"{number}.png")
    waiting: list[Callable[[], None]] = []
    shown: list[Scan] = []
    reader, files = ScanReader(waiting.append), scans.scans_in(tmp_path)
    for by in range(1, 21):
        reader.move(Scan(Place(files[0]), files), by, shown.append)
    end = time.monotonic() + 5
    while not shown and time.monotonic() < end:
        while waiting:
            waiting.pop(0)()
        time.sleep(0.005)
    reader.close()
    for action in waiting:
        action()
    assert [scan.place.path.name for scan in shown] == ["20.png"]
