import pytesseract
import img2pdf
from docx import Document
import os

# هام: قم بمسح علامة # من السطر التالي وضع مسار تثبيت Tesseract لديك إذا ظهر لك خطأ
# pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def extract_text(image_paths, lang='ara+eng'):
    text_result = ""
    for img in image_paths:
        try:
            text = pytesseract.image_to_string(img, lang=lang)
            text_result += text + "\n\n--- فاصل صفحات ---\n\n"
        except Exception as e:
            text_result += f"خطأ في الصورة {img}: {str(e)}\n"
    return text_result

def export_to_pdf(image_paths, output_name="ALFA_Output.pdf"):
    if not image_paths: return False
    valid_images = [img for img in image_paths if os.path.exists(img)]
    with open(output_name, "wb") as f:
        f.write(img2pdf.convert(valid_images))
    return True

def export_to_word(text, output_name="ALFA_Output.docx"):
    if not text: return False
    doc = Document()
    doc.add_heading('ALFA Kit - المستند المستخرج', 0)
    doc.add_paragraph(text)
    doc.save(output_name)
    return True