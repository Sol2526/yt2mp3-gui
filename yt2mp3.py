import os
import sys
import shutil
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton,
    QFileDialog, QComboBox
)
import yt_dlp
from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtCore import Qt, QThread, pyqtSignal


def get_script_directory():
    return os.path.dirname(os.path.abspath(sys.argv[0]))


class Worker(QThread):
    progress = pyqtSignal(str)

    def __init__(self, url, filename, output_dir, mode, quality, ffmpeg_path):
        super().__init__()
        self.url = url
        self.filename = filename
        self.output_dir = output_dir
        self.mode = mode
        self.quality = quality
        self.ffmpeg_path = ffmpeg_path

    def run(self):
        if not self.url:
            self.progress.emit("Error: No URL provided.")
            return

        base_filename = self.filename or "output"
        if self.output_dir:
            filepath = os.path.join(self.output_dir, base_filename)
        else:
            filepath = base_filename

        ydl_opts = {
            'quiet': True,
            'retries': 10,
            'fragment_retries': 10,
            'socket_timeout': 15,
            'noplaylist': True,
            'ffmpeg_location': self.ffmpeg_path,
        }

        if self.mode == 'Audio':
            ydl_opts.update({
                'format': 'bestaudio/best',
                'outtmpl': filepath,
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }]
            })
        else:
            if not filepath.endswith(".mp4"):
                filepath += ".mp4"
            ydl_opts.update({
                'format': 'bestvideo+bestaudio/best',
                'merge_output_format': 'mp4',
                'outtmpl': filepath
            })

        if self.quality == 'Fast':
            ydl_opts['format'] = 'worst'

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([self.url])

            final_path = filepath + ".mp3" if self.mode == 'Audio' else filepath
            if not os.path.exists(final_path):
                # fallback to find actual filename
                for ext in ['.webm', '.m4a', '.mp3']:
                    if os.path.exists(filepath + ext):
                        final_path = filepath + ext
                        break

            file_size = os.path.getsize(final_path)
            readable_size = f"{file_size / (1024 * 1024):.2f} MB"
            self.progress.emit(
                f"Success: '{os.path.basename(final_path)}' completed. Size: {readable_size}"
            )

        except Exception as e:
            self.progress.emit(f"Error when downloading: {str(e)}")


class Application(QWidget):
    def __init__(self):
        super().__init__()
        font_id = QFontDatabase.addApplicationFont(
            os.path.join(get_script_directory(), 'resources', 'fonts', 'RopaSans-Regular.ttf')
        )
        font_families = QFontDatabase.applicationFontFamilies(font_id)
        self.font = QFont(font_families[0], 20) if font_families else QFont()
        self.initUI()

    def initUI(self):
        main_layout = QVBoxLayout()
        self.setLayout(main_layout)

        self.central_widget = QWidget()
        self.central_widget.setMaximumWidth(600)
        main_layout.addWidget(self.central_widget, alignment=Qt.AlignmentFlag.AlignCenter)

        layout = QVBoxLayout(self.central_widget)

        self.header = QLabel("WELCOME TO AUDIO GENIUS")
        self.header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_font = QFont(self.font)
        header_font.setWeight(QFont.Weight.Bold)
        self.header.setFont(header_font)

        self.sub_header = QLabel("Your quick & risk-free YouTube to MP3 & MP4 converter")
        self.sub_header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sub_header.setFont(self.font)

        self.url_label = QLabel("YouTube URL:")
        self.url_input = QLineEdit()

        self.filename_label = QLabel("Output filename:")
        self.filename_input = QLineEdit()

        self.select_output_dir_button = QPushButton("Select Output Directory")
        self.output_dir_label = QLabel("No directory selected")

        self.quality_label = QLabel("Download Quality:")
        self.quality_combo = QComboBox()
        self.quality_combo.addItems(["Best", "Fast"])

        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: green")

        self.download_audio_button = QPushButton("Download Audio")
        self.download_video_button = QPushButton("Download Video")
        self.clear_button = QPushButton("Clear")

        self.download_audio_button.clicked.connect(self.download_audio)
        self.download_video_button.clicked.connect(self.download_video)
        self.select_output_dir_button.clicked.connect(self.select_output_directory)
        self.clear_button.clicked.connect(self.clear_fields)

        layout.addWidget(self.header)
        layout.addWidget(self.sub_header)
        layout.addWidget(self.url_label)
        layout.addWidget(self.url_input)
        layout.addWidget(self.filename_label)
        layout.addWidget(self.filename_input)
        layout.addWidget(self.select_output_dir_button)
        layout.addWidget(self.output_dir_label)
        layout.addWidget(self.quality_label)
        layout.addWidget(self.quality_combo)
        layout.addWidget(self.download_audio_button)
        layout.addWidget(self.download_video_button)
        layout.addWidget(self.clear_button)
        layout.addWidget(self.status_label)

    def download_audio(self):
        self.start_download("Audio")

    def download_video(self):
        self.start_download("Video")

    def start_download(self, mode):
        url = self.url_input.text()
        filename = self.filename_input.text()
        output_dir = (
            self.output_dir_label.text()
            if self.output_dir_label.text() != "No directory selected"
            else ""
        )
        ffmpeg_path = shutil.which("ffmpeg")
        quality = self.quality_combo.currentText()

        self.worker = Worker(url, filename, output_dir, mode, quality, ffmpeg_path)
        self.worker.progress.connect(self.update_status)
        self.worker.start()

    def select_output_directory(self):
        dir_path = QFileDialog.getExistingDirectory(self, "Select Output Directory")
        if dir_path:
            self.output_dir_label.setText(dir_path)

    def clear_fields(self):
        self.url_input.clear()
        self.filename_input.clear()
        self.status_label.setText("")

    def update_status(self, message):
        if message.startswith("Error"):
            self.status_label.setStyleSheet("color: red")
        else:
            self.status_label.setStyleSheet("color: green")
        self.status_label.setText(message)


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = Application()
    window.setWindowTitle("Audio Genius")
    window.show()
    sys.exit(app.exec())
