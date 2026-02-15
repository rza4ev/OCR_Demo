import sys
import os
import shutil
import tempfile
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QFileDialog, QTextEdit, QPushButton,
    QVBoxLayout, QWidget, QRadioButton, QButtonGroup, QGroupBox, QLabel, QMessageBox
)
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import Qt
from PIL import Image
from pdf2image import convert_from_path
import pytesseract
from concurrent.futures import ThreadPoolExecutor
import logging
 
# Configure logging
logging.basicConfig(level=logging.INFO)
try:
    # Set the path to the Tesseract OCR executable
    pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
 
    # Default OCR language
    language = "aze"
 
    # Inform the user about the Tesseract configuration
    logging.info("Tesseract is configured with the executable at %s", pytesseract.pytesseract.tesseract_cmd)
except Exception as e:
    logging.error("Failed to configure Tesseract: %s", e)
 
 
def process_image(image_filename, language):
    """Process a single image file with OCR."""
    try:
        return pytesseract.image_to_string(Image.open(image_filename), lang=language)
    except Exception as e:
        logging.error(f"Error processing {image_filename}: {e}")
        return ""
 
def pdf_to_text(pdf_path, language, progress_callback):
    """Convert PDF or image files to text using OCR."""
    temp_dir = tempfile.mkdtemp()  # Create a temporary directory
    image_filenames = []
    text = ""
 
    try:
        # Convert PDF to images or handle image files directly
        file_extension = os.path.splitext(pdf_path)[1].lower()
        if file_extension == '.pdf':
            images = convert_from_path(pdf_path, dpi=500)
            for i, page in enumerate(images, 1):
                image_filename = os.path.join(temp_dir, f"image_{i}.jpg")
                page.save(image_filename, 'JPEG')
                image_filenames.append(image_filename)
        elif file_extension in ['.png', '.jpg', '.jpeg']:
            image_filenames.append(pdf_path)
        else:
            return "Unsupported file format. Only PDF, PNG, and JPEG are supported."
 
        # OCR processing with threading
        with ThreadPoolExecutor() as executor:
            results = list(executor.map(lambda img: process_image(img, language), image_filenames))
            text = "\n--------------------------------------------------x\n".join(results)
 
        # Update progress callback
        for i in range(len(image_filenames)):
            progress_callback(i + 1, len(image_filenames))
 
    finally:
        return text, temp_dir, image_filenames
 
from transliterate import translit
class PDFApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("OCR Text Extractor")
        self.setFixedSize(700, 500)

        self.text_edit = QTextEdit()
        self.open_button = QPushButton("Open PDF/Image")
        self.open_button.clicked.connect(self.open_pdf)

        self.language_group_box = QGroupBox("Language Selection")
        self.language_layout = QVBoxLayout()
        self.eng_radio = QRadioButton("English")
        self.aze_radio = QRadioButton("Azerbaijani")
        self.cyrl_radio = QRadioButton("Cyrillic")
        self.aze_radio.setChecked(True)
        self.language_layout.addWidget(self.eng_radio)
        self.language_layout.addWidget(self.aze_radio)
        self.language_layout.addWidget(self.cyrl_radio)
        self.language_group_box.setLayout(self.language_layout)

        self.language_group = QButtonGroup()
        self.language_group.addButton(self.eng_radio)
        self.language_group.addButton(self.aze_radio)
        self.language_group.addButton(self.cyrl_radio)
        self.language_group.buttonClicked.connect(self.set_language)

        self.save_button = QPushButton("Save as .txt")
        self.save_button.clicked.connect(self.save_text)

        self.delete_button = QPushButton("Delete Temporary Files")
        self.delete_button.clicked.connect(self.delete_temp_files)

        # New button for converting Cyrillic to Azerbaijani Latin
        self.convert_button = QPushButton("Convert Cyrillic to Latin")
        self.convert_button.clicked.connect(self.convert_cyrillic_to_latin)

        layout = QVBoxLayout()
        layout.addWidget(self.text_edit)
        layout.addWidget(self.language_group_box)
        layout.addWidget(self.open_button)
        layout.addWidget(self.save_button)
        layout.addWidget(self.convert_button)  # Add this button
        layout.addWidget(self.delete_button)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        self.temp_dir = None
        self.image_filenames = []

    def set_language(self):
        global language
        if self.eng_radio.isChecked():
            language = "eng"
        elif self.aze_radio.isChecked():
            language = "rus"
        elif self.cyrl_radio.isChecked():
            language = "aze_cyrl"

    def open_pdf(self):
        pdf_path, _ = QFileDialog.getOpenFileName(self, "Open File", "", "PDF/Image Files (*.pdf *.png *.jpg *.jpeg)")
        if pdf_path:
            text, self.temp_dir, self.image_filenames = pdf_to_text(pdf_path, language, self.update_progress)
            self.text_edit.setPlainText(text)

    def update_progress(self, current, total):
        self.statusBar().showMessage(f"Processing {current} of {total}")

    def save_text(self):
        txt_path, _ = QFileDialog.getSaveFileName(self, "Save Text File", "", "Text Files (*.txt)")
        if txt_path:
            with open(txt_path, 'w', encoding='utf-8') as file:
                file.write(self.text_edit.toPlainText())

    def delete_temp_files(self):
        """Delete temporary files and clean up the temporary directory."""
        if self.temp_dir and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir, ignore_errors=True)
            self.image_filenames = []
            self.statusBar().showMessage("Temporary files deleted.")
        else:
            QMessageBox.information(self, "Info", "No temporary files to delete.")

    def convert_cyrillic_to_latin(self):
        """Convert Cyrillic text in the QTextEdit widget to Azerbaijani Latin."""
        current_text = self.text_edit.toPlainText()
        if current_text:
            # Cyrillic to Azerbaijani Latin mapping
            cyrillic_to_latin_map = {
    'А': 'A', 'Б': 'B', 'В': 'V', 'Г': 'Q', 'Д': 'D', 'Е': 'E', 'Ё': 'YO', 'Ж': 'J', 'З': 'Z', 'И': 'İ', 'Й': 'Y',
    'К': 'K', 'Л': 'L', 'М': 'M', 'Н': 'N', 'О': 'O', 'П': 'P', 'Р': 'R', 'С': 'S', 'Т': 'T', 'У': 'U', 'Ф': 'F',
    'Х': 'X', 'Ц': 'Ç', 'Ч': 'Ç', 'Ш': 'Ş', 'Ы': 'I', 'Э': 'E', 'Ю': 'Yu', 'Я': 'Ya',
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'q', 'д': 'd', 'е': 'e', 'ё': 'o', 'ж': 'j', 'з': 'z', 'и': 'i', 'й': 'y',
    'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u', 'ф': 'f',
    'х': 'x', 'ц': 'ç', 'ч': 'ç', 'ш': 'ş', 'щ': 'ş', 'ы': 'ı', 'э': 'e', 'ю': 'yu', 'я': 'ya',"ҹ":"c","j":"y"
            }

            latin_text = ''.join([cyrillic_to_latin_map.get(char, char) for char in current_text])

            self.text_edit.setPlainText(latin_text)
            self.statusBar().showMessage("Text converted to Azerbaijani Latin")
        else:
            QMessageBox.warning(self, "No Text", "There is no text to convert.")


    
 
if __name__ == "__main__":
    app = QApplication(sys.argv) if QApplication.instance() is None else QApplication.instance()
    window = PDFApp()
    window.show()
    if app.exec_(): sys.exit(app.exec_())