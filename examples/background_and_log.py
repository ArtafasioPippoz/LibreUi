"""Work on another thread that can be stopped, told in the status bar and in the log."""
from __future__ import annotations

import _start
from PySide6.QtWidgets import QLabel, QMainWindow

STEPS = 30


def work(cancel) -> int:
    """On the other thread: no widget is touched here. True cancellation is asking *cancel* now and then."""
    done = 0
    for _ in range(STEPS):
        if cancel.wait(0.1):
            break
        done += 1
    return done


class Window(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        from libreui.logger import applogger
        from libreui.widgets.capsule import pill_button
        from libreui.widgets.nav_bar import NavPanel

        self.setWindowTitle("Background and log")
        self.resize(420, 320)
        self.task = None
        page = NavPanel(self)
        page.setContentsMargins(12, 12, 12, 12)
        self.start_button = pill_button(page, "Start", "Three seconds of work", self.start)
        self.stop_button = pill_button(page, "Stop", "Stop at the next step", self.stop)
        self.stop_button.setEnabled(False)
        page.add_widget(self.start_button)
        page.add_widget(self.stop_button)
        self.result = QLabel("Nothing done yet", page)
        page.add_frame("Result", self.result)
        page.add_widget(pill_button(page, "Fail", "Work that ends in an error", lambda: self._run(self._broken)))
        page.add_widget(pill_button(page, "Log viewer", "What was written in the log", self.show_log))
        self.setCentralWidget(page)
        applogger.set_status_bar(self.statusBar())

    def start(self) -> None:
        self._run(work)

    def stop(self) -> None:
        if self.task is not None:
            self.task.cancel()

    def _run(self, function) -> None:
        from libreui.logger import applogger
        from libreui.utils.background import run_in_background

        if self.task is not None and self.task.running:
            return
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        applogger.info("Working...")
        self.task = run_in_background(function, self._done, self._failed)

    @staticmethod
    def _broken(_cancel) -> None:
        raise ValueError("the example's own error")

    def _done(self, steps: int) -> None:
        from libreui.logger import applogger

        self._idle(f"{steps} steps of {STEPS}")
        applogger.info("Finished")

    def _failed(self, error: BaseException) -> None:
        from libreui.logger import applogger

        self._idle(f"Failed: {error}")
        applogger.error("The work failed: %s", error)

    def _idle(self, text: str) -> None:
        self.result.setText(text)
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)

    def show_log(self) -> None:
        from libreui.dialogs.log_viewer import LogViewerDialog

        LogViewerDialog(self).exec()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt's name
        from libreui.logger import applogger

        self.stop()
        applogger.set_status_bar(None)
        super().closeEvent(event)


if __name__ == "__main__":
    raise SystemExit(_start.run("libreui-background", Window))
