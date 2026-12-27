"""Reading local scans in the background. Files are only read, never changed."""

import re
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QImage, QImageReader

from voix.language import tr

EXTENSIONS = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp")
FORMATS = {"jpeg", "jpg", "png", "tiff", "tif", "bmp", "webp"}
LARGEST = 1024  # MB for one page in memory. Qt's own limit of 256 refuses large archive scans.
LARGEST_AHEAD = 200  # MB. Recognition needs over 1 GB, so only modest pages are read ahead.


class ScanError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class Place:
    path: Path
    page: int = 0  # Within the file. Only TIFF files have more than one.


@dataclass(frozen=True, slots=True)
class Scan:
    """One page, or the reason why it cannot be shown."""

    place: Place
    files: tuple[Path, ...] = ()
    pages: int = 1
    sizes: tuple[QImage, ...] = field(default=(), repr=False)  # Full, half, quarter: small text stays readable.
    reduced: bool = False
    problem: str = ""

    @property
    def number(self) -> int:
        return self.files.index(self.place.path) if self.place.path in self.files else 0

    @property
    def first(self) -> bool:
        return self.number == 0 and self.place.page == 0

    @property
    def last(self) -> bool:
        return self.number >= len(self.files) - 1 and self.place.page >= self.pages - 1


def natural(path: Path) -> tuple[list[str | int], str]:
    """Sorts 2 before 10. Text and numbers alternate, so they are never compared with each other."""
    parts = re.split(r"([0-9]+)", path.stem.casefold())
    return [int(part) if index % 2 else part for index, part in enumerate(parts)], path.suffix


def scans_in(folder: Path) -> tuple[Path, ...]:
    return tuple(sorted((p for p in folder.iterdir() if p.suffix.lower() in EXTENSIONS and p.is_file()), key=natural))


def _open(path: Path) -> QImageReader:
    if not path.exists():
        raise ScanError(tr("The file was not found."))
    reader = QImageReader(str(path))
    reader.setDecideFormatFromContent(True)  # Archives sometimes name a PNG ".jpg".
    reader.setAutoTransform(True)
    if not reader.canRead() or bytes(reader.format().data()).decode() not in FORMATS:
        raise ScanError(tr("The file is damaged or not a supported image."))
    return reader


def _pages(path: Path) -> int:
    return max(1, _open(path).imageCount()) if path.suffix.lower() in (".tif", ".tiff") else 1


def _megabytes(reader: QImageReader) -> float:
    size, depth = reader.size(), QImage.toPixelFormat(reader.imageFormat()).bitsPerPixel()
    return size.width() * size.height() * (depth or 32) / 8e6


def _read(place: Place, limit: float) -> tuple[tuple[QImage, ...], bool] | None:
    """The page in several sizes and whether it was reduced. None if it is over the limit when reading ahead."""
    reader = _open(place.path)
    if place.page and not reader.jumpToImage(place.page):
        raise ScanError(tr("The page is damaged."))
    needs = _megabytes(reader)
    if needs > limit:
        if limit < LARGEST:
            return None
        reader.setScaledSize(reader.size() * (LARGEST / needs / 4) ** 0.5)
    image = reader.read()
    if image.isNull():
        reason = tr("The page is too large to open: %s") if needs > limit else tr("The page is damaged: %s")
        raise ScanError(reason % reader.errorString())
    sizes = [image]
    while max(sizes[-1].width(), sizes[-1].height()) > 1500:
        half = QSize(max(1, sizes[-1].width() // 2), max(1, sizes[-1].height() // 2))
        mode = Qt.TransformationMode.SmoothTransformation
        sizes.append(sizes[-1].scaled(half, Qt.AspectRatioMode.IgnoreAspectRatio, mode))
    return tuple(sizes), needs > limit


@dataclass(frozen=True, slots=True)
class _Request:
    start: Place  # A file or folder to open, or the page to move from.
    files: tuple[Path, ...]
    move: int
    answer: Callable[[Scan], None]


class ScanReader:
    """Reads the page asked for last on its own thread, then the one after it."""

    def __init__(self, post: Callable[[Callable[[], None]], None]) -> None:
        QImageReader.setAllocationLimit(LARGEST)
        self._post = post
        self._wake = threading.Condition()
        self._request: _Request | None = None
        self._newest: _Request | None = None  # Answers to older requests are dropped.
        self._closed = False
        self._ahead: Scan | None = None
        self._thread = threading.Thread(target=self._run, name="scans", daemon=True)
        self._thread.start()

    def open(self, path: Path, page: int, answer: Callable[[Scan], None]) -> None:
        """Open a file with its neighbors, or the first scan in a folder."""
        self._ask(_Request(Place(path, page), (), 0, answer))

    def move(self, scan: Scan, by: int, answer: Callable[[Scan], None]) -> None:
        self._ask(_Request(scan.place, scan.files, by, answer))

    def close(self) -> None:
        with self._wake:
            self._closed, self._newest = True, None
            self._wake.notify()
        self._thread.join(timeout=5)

    def _ask(self, request: _Request) -> None:
        with self._wake:
            self._request = self._newest = request
            self._wake.notify()

    def _run(self) -> None:
        while True:
            with self._wake:
                self._wake.wait_for(lambda: self._request or self._closed)
                request, self._request = self._request, None
            if self._closed or not request:
                return
            scan = self._find(request)
            self._post(lambda request=request, scan=scan: self._deliver(request, scan))
            if not self._request:
                self._read_ahead(scan)
            del scan  # Large; do not keep it while waiting.

    def _deliver(self, request: _Request, scan: Scan) -> None:
        if request is self._newest:
            request.answer(scan)

    def _find(self, request: _Request) -> Scan:
        place, files = request.start, request.files
        try:
            if not files:
                if place.path.is_dir():
                    files = scans_in(place.path)
                    if not files:
                        raise ScanError(tr("There are no supported images in this folder."))
                    place = Place(files[0])
                elif place.path.exists():
                    files = scans_in(place.path.parent)
            place = self._walk(place, files, request.move)
            ahead, self._ahead = self._ahead, None
            if ahead and ahead.place == place and ahead.files == files:
                return ahead
            return self._load(place, files, LARGEST) or Scan(place, files)
        except (OSError, ScanError) as error:
            return Scan(place, files, problem=str(error))

    def _load(self, place: Place, files: tuple[Path, ...], limit: float) -> Scan | None:
        pages = 1
        try:
            pages = _pages(place.path)
            place = Place(place.path, min(place.page, pages - 1))
            found = _read(place, limit)
            return Scan(place, files, pages, *found) if found else None
        except (OSError, ScanError) as error:
            return Scan(place, files, pages, problem=str(error))

    def _walk(self, place: Place, files: tuple[Path, ...], move: int) -> Place:
        """Go through the pages of a file, then to the next file. Stops at both ends."""

        def pages(path: Path) -> int:
            try:
                return _pages(path)
            except (OSError, ScanError):
                return 1  # Shown as a page with a problem.

        number, page = files.index(place.path) if place.path in files else 0, place.page
        for _ in range(abs(move)):
            if move > 0 and page + 1 < pages(files[number]):
                page += 1
            elif move > 0 and number + 1 < len(files):
                number, page = number + 1, 0
            elif move < 0 and page:
                page -= 1
            elif move < 0 and number:
                number -= 1
                page = pages(files[number]) - 1
        return Place(files[number], page) if move and files else place

    def _read_ahead(self, scan: Scan) -> None:
        if not scan.files or scan.last:
            return
        try:
            self._ahead = self._load(self._walk(scan.place, scan.files, 1), scan.files, LARGEST_AHEAD)
        except OSError:
            self._ahead = None
