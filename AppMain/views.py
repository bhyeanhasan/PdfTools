import os
from django.shortcuts import render, redirect
from django.http import FileResponse
from PyPDF2 import PdfReader, PdfWriter, PdfMerger
from PIL import Image
import fitz
from django.core.files.storage import FileSystemStorage
import zipfile
from io import BytesIO
from django.http import HttpResponse, HttpResponseForbidden
from django.contrib.admin.views.decorators import staff_member_required
import os
from django.conf import settings
import shutil
from django.views.decorators.csrf import csrf_exempt
import json

UPLOAD_DIR = os.path.join(settings.MEDIA_ROOT, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


def images_to_pdf_files(image_files, output_pdf):
    pdf_images = [Image.open(img).convert("RGB") for img in image_files]
    if pdf_images:
        pdf_images[0].save(output_pdf, save_all=True, append_images=pdf_images[1:])


def merge_pdfs_files(pdf_files, output_pdf):
    merger = PdfMerger()
    for pdf in pdf_files:
        merger.append(pdf)
    merger.write(output_pdf)
    merger.close()


def merge_image_and_pdf_files(image_files, pdf_files, output_pdf, image_first=True):
    temp_image_pdf = os.path.join(UPLOAD_DIR, "temp_image.pdf")
    images_to_pdf_files(image_files, temp_image_pdf)
    merger = PdfMerger()
    if image_first:
        merger.append(temp_image_pdf)
        for pdf in pdf_files:
            merger.append(pdf)
    else:
        for pdf in pdf_files:
            merger.append(pdf)
        merger.append(temp_image_pdf)
    merger.write(output_pdf)
    merger.close()
    os.remove(temp_image_pdf)


def reorder_pdf_file(input_pdf, output_pdf, new_order):
    reader = PdfReader(input_pdf)
    writer = PdfWriter()
    for i in new_order:
        writer.add_page(reader.pages[i])
    with open(output_pdf, "wb") as f:
        writer.write(f)


def pdf_to_images_file(input_pdf, output_folder, dpi=200):
    os.makedirs(output_folder, exist_ok=True)
    pdf = fitz.open(input_pdf)
    paths = []
    for i, page in enumerate(pdf):
        pix = page.get_pixmap(dpi=dpi)
        output_path = os.path.join(output_folder, f"page_{i + 1}.png")
        pix.save(output_path)
        paths.append(output_path)
    return paths


def resize_image_to_a4_file(image_file, output_file):
    a4_width, a4_height = 2480, 3508
    img = Image.open(image_file)
    img_resized = img.resize((a4_width, a4_height))
    img_resized.save(output_file)




def index(request):
    return render(request, 'upload.html')


@csrf_exempt
def images_to_pdf(request):
    if request.method == "POST" and request.FILES.getlist("images"):
        fs = FileSystemStorage(location=UPLOAD_DIR)
        uploaded = request.FILES.getlist("images")
        saved_files = [fs.save(f.name, f) for f in uploaded]
        file_paths = [os.path.join(UPLOAD_DIR, f) for f in saved_files]

        output_file = os.path.join(UPLOAD_DIR, "images_to_pdf_output.pdf")
        images_to_pdf_files(file_paths, output_file)
        return FileResponse(open(output_file, "rb"), as_attachment=True, filename="images_to_pdf.pdf")
    return render(request, "upload.html", {"action": "images_to_pdf"})


@csrf_exempt
def merge_pdfs(request):
    if request.method == "POST" and request.FILES.getlist("pdfs"):
        fs = FileSystemStorage(location=UPLOAD_DIR)
        uploaded = request.FILES.getlist("pdfs")
        saved_files = [fs.save(f.name, f) for f in uploaded]
        file_paths = [os.path.join(UPLOAD_DIR, f) for f in saved_files]

        output_file = os.path.join(UPLOAD_DIR, "merged_pdfs.pdf")
        merge_pdfs_files(file_paths, output_file)
        return FileResponse(open(output_file, "rb"), as_attachment=True, filename="merged.pdf")
    return render(request, "upload.html", {"action": "merge_pdfs"})


@csrf_exempt
def merge_image_pdf(request):
    if request.method == "POST" and request.FILES.getlist("files"):
        fs = FileSystemStorage(location=UPLOAD_DIR)
        uploaded = request.FILES.getlist("files")
        saved_files = [fs.save(f.name, f) for f in uploaded]
        file_paths = [os.path.join(UPLOAD_DIR, f) for f in saved_files]

        images = [f for f in file_paths if f.lower().endswith((".jpg", ".jpeg", ".png"))]
        pdfs = [f for f in file_paths if f.lower().endswith(".pdf")]

        output_file = os.path.join(UPLOAD_DIR, "merged_image_pdf.pdf")
        merge_image_and_pdf_files(images, pdfs, output_file, image_first=True)
        return FileResponse(open(output_file, "rb"), as_attachment=True, filename="image_pdf_merged.pdf")
    return render(request, "upload.html", {"action": "merge_image_pdf"})


@csrf_exempt
def pdf_to_images(request):
    if request.method == "POST" and request.FILES.get("pdf_or_image"):
        fs = FileSystemStorage(location=UPLOAD_DIR)
        uploaded = request.FILES["pdf_or_image"]
        saved_file = fs.save(uploaded.name, uploaded)
        file_path = os.path.join(UPLOAD_DIR, saved_file)

        output_folder = os.path.join(UPLOAD_DIR, "pdf_images")
        image_paths = pdf_to_images_file(file_path, output_folder)

        zip_buffer = BytesIO()
        with zipfile.ZipFile(zip_buffer, "w") as zip_file:
            for img_path in image_paths:
                zip_file.write(img_path, os.path.basename(img_path))
        zip_buffer.seek(0)

        response = HttpResponse(zip_buffer, content_type="application/zip")
        response['Content-Disposition'] = f'attachment; filename="{uploaded.name}_images.zip"'
        return response
    return render(request, "upload.html", {"action": "pdf_to_images"})


@csrf_exempt
def resize_image_to_a4(request):
    if request.method == "POST" and request.FILES.get("image"):
        fs = FileSystemStorage(location=UPLOAD_DIR)
        uploaded = request.FILES["image"]
        saved_file = fs.save(uploaded.name, uploaded)
        file_path = os.path.join(UPLOAD_DIR, saved_file)

        output_file = os.path.join(UPLOAD_DIR, f"resized_{uploaded.name}")
        resize_image_to_a4_file(file_path, output_file)
        return FileResponse(open(output_file, "rb"), as_attachment=True, filename=os.path.basename(output_file))
    return render(request, "upload.html", {"action": "resize_image_to_a4"})


@csrf_exempt
def reorder_pdf_upload(request):
    if request.method == "POST" and request.FILES.get("pdf_or_image"):
        fs = FileSystemStorage(location=UPLOAD_DIR)
        uploaded = request.FILES["pdf_or_image"]
        saved_file = fs.save(uploaded.name, uploaded)
        file_path = os.path.join(UPLOAD_DIR, saved_file)

        # Create output folder for page images
        output_folder = os.path.join(UPLOAD_DIR, "reorder_pages")
        os.makedirs(output_folder, exist_ok=True)

        # Convert PDF pages to images
        image_paths = pdf_to_images_file(file_path, output_folder)

        # Store original PDF path in session
        request.session['reorder_pdf_path'] = file_path

        # Convert to relative paths for template
        relative_paths = [os.path.relpath(p, settings.MEDIA_ROOT).replace("\\", "/") for p in image_paths]

        return render(request, "reorder_pages.html", {"pages": relative_paths})
    return render(request, "upload.html", {"action": "reorder_pdf"})


@csrf_exempt
def reorder_pdf_generate(request):
    if request.method == "POST":
        original_pdf = request.session.get('reorder_pdf_path')
        order_paths = request.POST.get('order', '').split(',')

        if not original_pdf or not order_paths:
            return redirect('reorder_pdf_upload')

        reader = PdfReader(original_pdf)
        writer = PdfWriter()

        page_map = {os.path.basename(f): i for i, f in
                    enumerate(pdf_to_images_file(original_pdf, os.path.join(UPLOAD_DIR, "reorder_pages")))}

        for path in order_paths:
            filename = os.path.basename(path)
            writer.add_page(reader.pages[page_map[filename]])

        output_file = os.path.join(UPLOAD_DIR, "reordered.pdf")
        with open(output_file, "wb") as f:
            writer.write(f)

        return FileResponse(open(output_file, "rb"), as_attachment=True, filename="reordered.pdf")
    return redirect('index')



def clear_media_folder():
    """
    Deletes all files and folders inside MEDIA_ROOT/uploads.
    """
    uploads_dir = os.path.join(settings.MEDIA_ROOT, "uploads")
    if os.path.exists(uploads_dir):
        # Remove all contents inside the folder
        for filename in os.listdir(uploads_dir):
            file_path = os.path.join(uploads_dir, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)  # remove file or symlink
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)  # remove directory
            except Exception as e:
                print(f"Failed to delete {file_path}. Reason: {e}")


@staff_member_required
def delete_all_files_view(request):
    clear_media_folder()
    return HttpResponse("All files in MEDIA/uploads have been deleted successfully!")


from pdf2docx import Converter

def pdf_to_word_file(input_pdf, output_docx):
    cv = Converter(input_pdf)
    cv.convert(output_docx, start=0, end=None)  # full document
    cv.close()


@csrf_exempt
def pdf_to_word(request):
    if request.method == "POST" and request.FILES.get("pdf_file"):
        fs = FileSystemStorage(location=UPLOAD_DIR)
        uploaded = request.FILES["pdf_file"]
        saved_file = fs.save(uploaded.name, uploaded)
        file_path = os.path.join(UPLOAD_DIR, saved_file)

        output_file = os.path.join(UPLOAD_DIR, f"{os.path.splitext(uploaded.name)[0]}.docx")
        pdf_to_word_file(file_path, output_file)

        return FileResponse(open(output_file, "rb"), as_attachment=True, filename=os.path.basename(output_file))
    return render(request, "upload.html", {"action": "pdf_to_word"})


from docx import Document
import pytesseract
from PIL import Image

def image_to_word_file(image_file, output_file):
    img = Image.open(image_file)
    text = pytesseract.image_to_string(img)  # Extract text via OCR

    doc = Document()
    doc.add_paragraph(text)
    doc.save(output_file)


@csrf_exempt
def image_to_word(request):
    if request.method == "POST" and request.FILES.get("image_file"):
        fs = FileSystemStorage(location=UPLOAD_DIR)
        uploaded = request.FILES["image_file"]
        saved_file = fs.save(uploaded.name, uploaded)
        file_path = os.path.join(UPLOAD_DIR, saved_file)

        output_file = os.path.join(UPLOAD_DIR, f"{os.path.splitext(uploaded.name)[0]}.docx")
        image_to_word_file(file_path, output_file)

        return FileResponse(open(output_file, "rb"), as_attachment=True, filename=os.path.basename(output_file))
    return render(request, "upload.html", {"action": "image_to_word"})


def split_pdf_file(input_pdf, output_dir, range_string=None):
    reader = PdfReader(input_pdf)
    total_pages = len(reader.pages)
    os.makedirs(output_dir, exist_ok=True)
    generated_files = []

    # Parse ranges or default to all pages individually
    ranges = []
    if not range_string:
        # If no range provided, split into individual pages
        for i in range(total_pages):
            ranges.append([i])
    else:
        # Parse "1-3, 5, 7-10"
        parts = [p.strip() for p in range_string.split(',')]
        for part in parts:
            if '-' in part:
                start, end = map(int, part.split('-'))
                # Adjust to 0-indexed, inclusive
                ranges.append(list(range(start - 1, end)))
            else:
                ranges.append([int(part) - 1])

    for i, page_indices in enumerate(ranges):
        writer = PdfWriter()
        valid_pages = False
        for page_idx in page_indices:
            if 0 <= page_idx < total_pages:
                writer.add_page(reader.pages[page_idx])
                valid_pages = True
        
        if valid_pages:
            output_filename = f"split_part_{i+1}.pdf"
            output_path = os.path.join(output_dir, output_filename)
            with open(output_path, "wb") as f:
                writer.write(f)
            generated_files.append(output_path)
            
    return generated_files


@csrf_exempt
def split_pdf_upload(request):
    if request.method == "POST" and request.FILES.get("pdf_file"):
        fs = FileSystemStorage(location=UPLOAD_DIR)
        uploaded = request.FILES["pdf_file"]
        saved_file = fs.save(uploaded.name, uploaded)
        file_path = os.path.join(UPLOAD_DIR, saved_file)

        # Create output folder for page images
        output_folder = os.path.join(UPLOAD_DIR, "split_pdf_pages")
        os.makedirs(output_folder, exist_ok=True)

        # Convert PDF pages to images (reusing existing helper)
        image_paths = pdf_to_images_file(file_path, output_folder)

        # Store original PDF path in session
        request.session['split_pdf_path'] = file_path

        # Convert to relative paths for template
        relative_paths = [os.path.relpath(p, settings.MEDIA_ROOT).replace("\\", "/") for p in image_paths]

        return render(request, "split_pdf_pages.html", {"pages": relative_paths})
    return redirect('index')


@csrf_exempt
def split_pdf_generate(request):
    if request.method == "POST":
        original_pdf = request.session.get('split_pdf_path')
        range_string = request.POST.get("page_ranges", "").strip()
        
        if not original_pdf:
            return redirect('index')
            
        output_folder = os.path.join(UPLOAD_DIR, f"split_{os.path.basename(original_pdf).split('.')[0]}")
        generated_files = split_pdf_file(original_pdf, output_folder, range_string)
        
        if not generated_files:
             return HttpResponse("No valid pages found to split.", status=400)

        if len(generated_files) == 1:
             return FileResponse(open(generated_files[0], "rb"), as_attachment=True, filename=os.path.basename(generated_files[0]))

        zip_buffer = BytesIO()
        with zipfile.ZipFile(zip_buffer, "w") as zip_file:
            for pdf_path in generated_files:
                zip_file.write(pdf_path, os.path.basename(pdf_path))
        zip_buffer.seek(0)

        response = HttpResponse(zip_buffer, content_type="application/zip")
        response['Content-Disposition'] = f'attachment; filename="{os.path.basename(original_pdf)}_split.zip"'
        return response
        
    return redirect('index')


@csrf_exempt
def edit_pdf_upload(request):
    if request.method == "POST" and request.FILES.get("pdf_file"):
        fs = FileSystemStorage(location=UPLOAD_DIR)
        uploaded = request.FILES["pdf_file"]
        saved_file = fs.save(uploaded.name, uploaded)
        file_path = os.path.join(UPLOAD_DIR, saved_file)

        # Create output folder for page images
        output_folder = os.path.join(UPLOAD_DIR, "edit_pdf_pages")
        os.makedirs(output_folder, exist_ok=True)

        # Convert PDF pages to images
        image_paths = pdf_to_images_file(file_path, output_folder)

        # Store original PDF path in session
        request.session['edit_pdf_path'] = file_path

        # Convert to relative paths with dimensions
        pages_data = []
        doc = fitz.open(file_path)
        
        for i, p in enumerate(image_paths):
            page = doc[i]
            # specific scale for 200 dpi
            # PDF points (1/72 inch) -> 200 dpi pixels
            # Scale = 200 / 72
            scale = 200 / 72
            
            words = page.get_text("words")
            # words: (x0, y0, x1, y1, "word", block_no, line_no, word_no)
            
            words_data = []
            for w in words:
                words_data.append({
                    "x": w[0] * scale,
                    "y": w[1] * scale,
                    "w": (w[2] - w[0]) * scale,
                    "h": (w[3] - w[1]) * scale,
                    "text": w[4]
                })

            with Image.open(p) as img:
                width, height = img.size
            
            rel_path = os.path.relpath(p, settings.MEDIA_ROOT).replace("\\", "/")
            pages_data.append({
                "url": rel_path,
                "width": width,
                "height": height,
                "words": words_data
            })

        return render(request, "edit_pdf.html", {"pages": pages_data})
    return redirect('index')


@csrf_exempt
def edit_pdf_generate(request):
    if request.method == "POST":
        original_pdf = request.session.get('edit_pdf_path')
        edits_json = request.POST.get("edits_data")
        
        if not original_pdf or not edits_json:
            return redirect('index')

        try:
            edits = json.loads(edits_json)
        except json.JSONDecodeError:
            return HttpResponse("Invalid data format", status=400)

        doc = fitz.open(original_pdf)
        
        for edit in edits:
            page_idx = edit.get("pageIndex")
            if page_idx is None or page_idx >= len(doc):
                continue
            
            page = doc[page_idx]
            # Mapping scale: Frontend image width vs PDF point width
            # Frontend sends data based on the full resolution image we generated
            # pdf_to_images_file uses dpi=200 by default. 
            # PDF points are 72 dpi.
            # Scale factor = 72 / 200 = 0.36
            
            scale = 72 / 200 
            
            # Apply Redactions
            for redact in edit.get("redactions", []):
                x = redact["x"] * scale
                y = redact["y"] * scale
                w = redact["w"] * scale
                h = redact["h"] * scale
                
                rect = fitz.Rect(x, y, x + w, y + h)
                page.add_redact_annot(rect, fill=(1, 1, 1)) # White fill
                
            page.apply_redactions()
            
            # Apply Text
            for text_obj in edit.get("texts", []):
                x = text_obj["x"] * scale
                y = text_obj["y"] * scale
                content = text_obj["text"]
                font_size = int(text_obj.get("fontSize", 12)) 
                color_hex = text_obj.get("color", "#000000")
                
                # Convert hex to RGB (0-1 range)
                r = int(color_hex[1:3], 16) / 255.0
                g = int(color_hex[3:5], 16) / 255.0
                b = int(color_hex[5:7], 16) / 255.0
                
                # Y in insert_text is baseline. Frontend usually gives top-left.
                # Adjusting strictly might be complex without knowing font metrics. 
                # Adding font_size roughly adjusts to baseline.
                page.insert_text((x, y + font_size), content, fontsize=font_size, color=(r, g, b))

        output_file = os.path.join(UPLOAD_DIR, f"edited_{os.path.basename(original_pdf)}")
        doc.save(output_file)
        doc.close()

        return FileResponse(open(output_file, "rb"), as_attachment=True, filename=os.path.basename(output_file))
        
    return redirect('index')


@csrf_exempt
def rewrite_pdf_upload(request):
    if request.method == "POST" and request.FILES.get("pdf_file"):
        fs = FileSystemStorage(location=UPLOAD_DIR)
        uploaded = request.FILES["pdf_file"]
        saved_file = fs.save(uploaded.name, uploaded)
        file_path = os.path.join(UPLOAD_DIR, saved_file)

        doc = fitz.open(file_path)
        pages_content = []
        for page in doc:
            pages_content.append(page.get_text())

        return render(request, "rewrite_pdf.html", {"pages_content": pages_content})
    return redirect('index')


@csrf_exempt
def rewrite_pdf_generate(request):
    if request.method == "POST":
        pages_text = request.POST.getlist("pages_text")
        
        if not pages_text:
             return redirect('index')

        doc = fitz.open() # New empty PDF
        
        for text in pages_text:
            page = doc.new_page()
            # Simple text insertion
            # We use a rect to defined margins (50, 50, 50, 50 approx)
            rect = fitz.Rect(50, 50, page.rect.width - 50, page.rect.height - 50)
            
            # insert_textbox handles wrapping better than insert_text
            page.insert_textbox(rect, text, fontsize=12, fontname="helv", align=0)

        output_file = os.path.join(UPLOAD_DIR, f"rewritten_output.pdf")
        doc.save(output_file)
        doc.close()

        return FileResponse(open(output_file, "rb"), as_attachment=True, filename="rewritten.pdf")
        
    return redirect('index')

