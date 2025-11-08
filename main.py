import sys
import threading
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QPushButton,
    QFileDialog, QProgressBar, QTextEdit, QHBoxLayout, QListWidget,
    QListWidgetItem, QStackedWidget, QMessageBox, QSizePolicy, QLineEdit
)
from PyQt5.QtGui import QIcon, QFont
from PyQt5.QtCore import Qt, pyqtSignal
from organizer import organize_files
from email_notifier import send_summary_mail
from duplicate_detector import find_duplicates

# Matplotlib for chart embedding
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure


class MatplotlibCanvas(FigureCanvas):
    def __init__(self, parent=None, width=4, height=3, dpi=100):
        fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = fig.add_subplot(111)
        super().__init__(fig)
        self.setParent(parent)
        fig.tight_layout()


class FileOrganizerApp(QWidget):
    # signals
    progress_signal = pyqtSignal(int, str)
    log_signal = pyqtSignal(list)
    status_signal = pyqtSignal(str)
    analytics_signal = pyqtSignal(dict)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("File Organizer")
        self.setWindowIcon(QIcon("assets/logo.png"))
        self.resize(1000, 600)
        self.setStyleSheet("""
            QWidget {
                background-color: #121212;
                color: white;
                font-family: 'Segoe UI';
            }
            QPushButton {
                background-color: #0078D4;
                border-radius: 8px;
                padding: 8px 14px;
                color: white;
            }
            QPushButton:hover {
                background-color: #2196F3;
            }
            QProgressBar {
                border: 1px solid #333;
                border-radius: 5px;
                text-align: center;
                color: white;
                background-color: #2c2c2c;
            }
            QProgressBar::chunk {
                background-color: #00C853;
                width: 10px;
            }
            QLabel#headline {
                font-size: 18px;
                font-weight: 600;
            }
        """)

        # connect signals
        self.progress_signal.connect(self.update_progress)
        self.log_signal.connect(self.show_logs)
        self.status_signal.connect(self.status_set_text)
        self.analytics_signal.connect(self.show_analytics_page)

        # layout
        layout = QHBoxLayout(self)

        # Sidebar
        self.sidebar = QListWidget()
        for name, icon in [("Home", "assets/home.png"),
                           ("Logs", "assets/logs.png"),
                           ("Analytics", "assets/analysis.png"),
                           ("Settings", "assets/settings.png")]:
            item = QListWidgetItem(QIcon(icon), name)
            item.setTextAlignment(Qt.AlignCenter)
            self.sidebar.addItem(item)
        self.sidebar.setFixedWidth(160)
        self.sidebar.currentRowChanged.connect(self.display_page)
        layout.addWidget(self.sidebar)

        # Stack pages
        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        # --- Home page ---
        home_page = QWidget()
        h_layout = QVBoxLayout(home_page)
        h_layout.setAlignment(Qt.AlignTop)

        headline = QLabel("📁 Choose a Folder to Organize")
        headline.setObjectName("headline")
        headline.setFont(QFont("Segoe UI", 16))
        h_layout.addWidget(headline, alignment=Qt.AlignCenter)

        self.select_btn = QPushButton("Browse Folder")
        self.select_btn.clicked.connect(self.browse_folder)
        h_layout.addWidget(self.select_btn, alignment=Qt.AlignCenter)

        self.path_label = QLabel("")
        h_layout.addWidget(self.path_label, alignment=Qt.AlignCenter)

        self.start_btn = QPushButton("🚀 Start Organizing")
        self.start_btn.clicked.connect(self.start_organize)
        h_layout.addWidget(self.start_btn, alignment=Qt.AlignCenter)

        self.progress = QProgressBar()
        self.progress.setValue(0)
        self.progress.setFixedHeight(22)
        h_layout.addWidget(self.progress)

        self.status = QLabel("")
        h_layout.addWidget(self.status, alignment=Qt.AlignCenter)

        self.duplicate_btn = QPushButton("🧩 Find Duplicate Files")
        self.duplicate_btn.clicked.connect(self.find_duplicate_files)
        h_layout.addWidget(self.duplicate_btn, alignment=Qt.AlignCenter)

        # quick analytics summary
        self.quick_stats = QLabel("")
        self.quick_stats.setWordWrap(True)
        h_layout.addWidget(self.quick_stats, alignment=Qt.AlignCenter)

        self.stack.addWidget(home_page)

        # --- Logs page ---
        log_page = QWidget()
        log_layout = QVBoxLayout(log_page)
        log_layout.setAlignment(Qt.AlignTop)

        log_head = QLabel("📜 Recent Logs")
        log_head.setFont(QFont("Segoe UI", 14))
        log_layout.addWidget(log_head)

        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        log_layout.addWidget(self.log_box)

        self.stack.addWidget(log_page)

        # --- Analytics page ---
        analytics_page = QWidget()
        an_layout = QVBoxLayout(analytics_page)
        an_layout.setAlignment(Qt.AlignTop)

        an_head = QLabel("📊 Analytics")
        an_head.setFont(QFont("Segoe UI", 14))
        an_layout.addWidget(an_head)

        self.analytics_summary = QLabel("No analytics yet.")
        self.analytics_summary.setWordWrap(True)
        an_layout.addWidget(self.analytics_summary)

        self.canvas = MatplotlibCanvas(self, width=5, height=4, dpi=100)
        self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        an_layout.addWidget(self.canvas)

        self.stack.addWidget(analytics_page)

        # --- Settings page (new version) ---
        settings_page = QWidget()
        set_layout = QVBoxLayout(settings_page)

        title = QLabel("⚙️ Email Settings")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        set_layout.addWidget(title)
        set_layout.addSpacing(10)

        smtp_label = QLabel("SMTP Server:")
        self.smtp_input = QLineEdit()
        self.smtp_input.setPlaceholderText("e.g. smtp.gmail.com")
        set_layout.addWidget(smtp_label)
        set_layout.addWidget(self.smtp_input)

        email_label = QLabel("Sender Email:")
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("e.g. yourmail@gmail.com")
        set_layout.addWidget(email_label)
        set_layout.addWidget(self.email_input)

        password_label = QLabel("App Password:")
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        set_layout.addWidget(password_label)
        set_layout.addWidget(self.password_input)

        save_btn = QPushButton("Save Settings")
        set_layout.addWidget(save_btn)

        def save_settings():
            smtp = self.smtp_input.text()
            email = self.email_input.text()
            password = self.password_input.text()

            if not (smtp and email and password):
                QMessageBox.warning(self, "Missing Info", "Please fill all fields before saving.")
                return

            with open(".env", "w") as f:
                f.write(f"SMTP_SERVER={smtp}\n")
                f.write(f"SENDER_EMAIL={email}\n")
                f.write(f"EMAIL_PASSWORD={password}\n")

            QMessageBox.information(self, "Saved", "Email settings saved successfully!")

        save_btn.clicked.connect(save_settings)

        self.stack.addWidget(settings_page)

        # Default sidebar selection
        self.sidebar.setCurrentRow(0)
        self.folder_path = None
        self.logs = []

    # ---------- Page Display ----------
    def display_page(self, index):
        self.stack.setCurrentIndex(index)

    # ---------- Folder Functions ----------
    def browse_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Folder")
        if folder:
            self.folder_path = folder
            self.path_label.setText(f"Selected: {folder}")

    def start_organize(self):
        if not self.folder_path:
            QMessageBox.warning(self, "Warning", "Please select a folder first!")
            return

        self.status.setText("Organizing files...")
        self.progress.setValue(0)
        self.quick_stats.setText("")

        def run():
            logs, analytics = organize_files(self.folder_path, self.emit_progress)
            self.log_signal.emit(logs)
            self.analytics_signal.emit(analytics)
            self.status_signal.emit("✅ Completed!")

            try:
                send_summary_mail("sowmyakoppula22@gmail.com", analytics)
                self.status_signal.emit("📧 Email report sent successfully!")
            except Exception as e:
                self.status_signal.emit(f"⚠️ Email failed: {e}")

        thread = threading.Thread(target=run)
        thread.start()

    def find_duplicate_files(self):
        if not self.folder_path:
            QMessageBox.warning(self, "Warning", "Please select a folder first!")
            return

        self.status.setText("🔍 Scanning for duplicate files...")
        self.progress.setValue(0)

        def run():
            try:
                duplicates = find_duplicates(self.folder_path)

                if not duplicates:
                    self.status_signal.emit("✅ No duplicate files found!")
                    return

                report = "⚠️ Duplicate Files Found:\n\n"
                for i, (hash_val, files) in enumerate(duplicates.items(), start=1):
                    report += f"\nSet {i}:\n" + "\n".join(f"  - {f}" for f in files)

                self.log_signal.emit([report])
                self.status_signal.emit("⚠️ Duplicate files detected — see Logs tab for details.")
                self.sidebar.setCurrentRow(1)

            except Exception as e:
                self.status_signal.emit(f"❌ Error finding duplicates: {e}")

        thread = threading.Thread(target=run)
        thread.start()

    # ---------- Progress + UI Updates ----------
    def emit_progress(self, percent, text):
        self.progress_signal.emit(percent, text)

    def update_progress(self, percent, text):
        self.progress.setValue(percent)
        self.status.setText(text)

    def show_logs(self, logs):
        self.log_box.append("\n".join(logs))

    def status_set_text(self, text):
        self.status.setText(text)

    def show_analytics_page(self, analytics: dict):
        total_files = analytics.get("total_files", 0)
        total_size_mb = analytics.get("total_size_bytes", 0) / (1024 * 1024)
        time_taken = analytics.get("time_taken_sec", 0.0)
        categories = analytics.get("categories", {})

        summary = (
            f"📌 Total files organized: {total_files}\n"
            f"💾 Total size: {total_size_mb:.2f} MB\n"
            f"⏱ Time taken: {time_taken:.2f} sec\n"
        )
        if categories:
            cat_list = ", ".join(f"{k} ({v})" for k, v in categories.items())
            summary += f"📂 Categories: {cat_list}"
        else:
            summary += "📂 Categories: None"

        self.analytics_summary.setText(summary)
        self.quick_stats.setText(summary)
        self.draw_pie_chart(categories)
        self.sidebar.setCurrentRow(2)

    def draw_pie_chart(self, categories: dict):
        ax = self.canvas.axes
        ax.clear()

        if not categories:
            ax.text(0.5, 0.5, "No data", ha='center', va='center')
            self.canvas.draw()
            return

        labels = list(categories.keys())
        sizes = list(categories.values())
        ax.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=140)
        ax.axis('equal')
        self.canvas.draw()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = FileOrganizerApp()
    win.show()
    sys.exit(app.exec_())
