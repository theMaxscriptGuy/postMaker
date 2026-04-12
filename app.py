import sys

from PySide6.QtCore import QObject, QThread, Qt, Signal
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from qt_material import apply_stylesheet

from postAgent import run_post_agent


class AgentWorker(QObject):
    finished = Signal(dict)
    failed = Signal(str)

    def __init__(self, api_key: str, prompt: str) -> None:
        super().__init__()
        self.api_key = api_key
        self.prompt = prompt

    def run(self) -> None:
        try:
            result = run_post_agent(self.api_key, self.prompt)
        except Exception as exc:
            self.failed.emit(str(exc))
            return

        self.finished.emit(result)


class ChatWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("PostMaker Desktop Chat")
        self.resize(960, 720)
        self.worker_thread: QThread | None = None
        self.worker: AgentWorker | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)

        layout = QVBoxLayout()
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        root.setLayout(layout)

        title = QLabel("Post Maker")
        title.setObjectName("windowTitle")
        title.setStyleSheet("font-size: 26px; font-weight: 700;")
        layout.addWidget(title)

        subtitle = QLabel(
            "Enter an OpenAI API key, add a prompt, and start processing. "
            "We can plug in the real behavior next."
        )
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("font-size: 14px;")
        layout.addWidget(subtitle)

        credentials_card = self._build_card()
        credentials_layout = credentials_card.layout()

        key_label = QLabel("OpenAI API Key")
        credentials_layout.addWidget(key_label)

        self.api_key_input = QLineEdit()
        self.api_key_input.setPlaceholderText("sk-...")
        self.api_key_input.setEchoMode(QLineEdit.Password)
        self.api_key_input.setClearButtonEnabled(True)
        credentials_layout.addWidget(self.api_key_input)

        layout.addWidget(credentials_card)

        chat_card = self._build_card()
        chat_layout = chat_card.layout()

        prompt_label = QLabel("Prompt")
        chat_layout.addWidget(prompt_label)

        self.prompt_input = QTextEdit()
        self.prompt_input.setPlaceholderText("Type the prompt you want to process...")
        self.prompt_input.setMinimumHeight(140)
        self.prompt_input.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        chat_layout.addWidget(self.prompt_input)

        transcript_label = QLabel("Output")
        chat_layout.addWidget(transcript_label)

        self.transcript = QTextEdit()
        self.transcript.setReadOnly(True)
        self.transcript.setPlaceholderText("Generated workflow output will appear here.")
        self.transcript.setMinimumHeight(320)
        chat_layout.addWidget(self.transcript)

        action_row = QHBoxLayout()
        action_row.setSpacing(12)

        self.status_label = QLabel("Idle")
        self.status_label.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        action_row.addWidget(self.status_label, 1)

        self.process_button = QPushButton("Start Processing")
        self.process_button.clicked.connect(self._handle_process)
        action_row.addWidget(self.process_button)

        chat_layout.addLayout(action_row)
        layout.addWidget(chat_card)

    def _build_card(self) -> QFrame:
        card = QFrame()
        card.setFrameShape(QFrame.StyledPanel)
        card.setObjectName("card")
        card.setStyleSheet(
            """
            QFrame#card {
                border-radius: 16px;
                padding: 12px;
            }
            """
        )
        layout = QVBoxLayout()
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)
        card.setLayout(layout)
        return card

    def _append_message(self, speaker: str, message: str) -> None:
        self.transcript.append(f"{speaker}: {message}")
        cursor = self.transcript.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.transcript.setTextCursor(cursor)

    def _handle_process(self) -> None:
        api_key = self.api_key_input.text().strip()
        prompt = self.prompt_input.toPlainText().strip()

        if not api_key:
            QMessageBox.warning(self, "Missing API Key", "Please enter your OpenAI API key.")
            return

        if not prompt:
            QMessageBox.warning(self, "Missing Prompt", "Please enter a prompt to process.")
            return

        self.status_label.setText("Processing...")
        self.process_button.setEnabled(False)
        self._append_message("User", prompt)
        self.prompt_input.clear()

        self.worker_thread = QThread()
        self.worker = AgentWorker(api_key, prompt)
        self.worker.moveToThread(self.worker_thread)

        self.worker_thread.started.connect(self.worker.run)
        self.worker.finished.connect(self._handle_agent_result)
        self.worker.failed.connect(self._handle_agent_error)
        self.worker.finished.connect(self.worker_thread.quit)
        self.worker.failed.connect(self.worker_thread.quit)
        self.worker_thread.finished.connect(self._cleanup_worker)

        self.worker_thread.start()

    def _handle_agent_result(self, result: dict) -> None:
        final_response = result.get("final_response", "").strip()
        if final_response:
            self._append_message("Assistant", final_response)
        else:
            self._append_message("Assistant", "The workflow completed but returned an empty response.")

        self.status_label.setText("Complete")
        self.process_button.setEnabled(True)

    def _handle_agent_error(self, error_message: str) -> None:
        self._append_message("System", f"Processing failed: {error_message}")
        self.status_label.setText("Failed")
        self.process_button.setEnabled(True)
        QMessageBox.critical(self, "Processing Failed", error_message)

    def _cleanup_worker(self) -> None:
        if self.worker is not None:
            self.worker.deleteLater()
        if self.worker_thread is not None:
            self.worker_thread.deleteLater()
        self.worker = None
        self.worker_thread = None


def main() -> None:
    app = QApplication(sys.argv)
    apply_stylesheet(app, theme="dark_teal.xml")

    window = ChatWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
