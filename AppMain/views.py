import os
from django.shortcuts import render, redirect
from django.http import FileResponse
from PyPDF2 import PdfReader, PdfWriter, PdfMerger
from PIL import Image
import fitz
from django.conf import settings
from django.core.files.storage import FileSystemStorage
import zipfile
from io import BytesIO
from django.http import HttpResponse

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


from django.views.decorators.csrf import csrf_exempt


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


from django.http import HttpResponse, HttpResponseForbidden
from django.contrib.admin.views.decorators import staff_member_required

import os
from django.conf import settings
import shutil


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
