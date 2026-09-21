from django.urls import path
from . import views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', views.index, name='index'),
    path("images-to-pdf/", views.images_to_pdf, name="images_to_pdf"),
    path("merge-pdfs/", views.merge_pdfs, name="merge_pdfs"),
    path("merge-image-pdf/", views.merge_image_pdf, name="merge_image_pdf"),
    path("reorder-pdf/", views.reorder_pdf_upload, name="reorder_pdf_upload"),  # upload page
    path("reorder-pdf/generate/", views.reorder_pdf_generate, name="reorder_pdf_generate"),  # generate PDF
    path("pdf-to-images/", views.pdf_to_images, name="pdf_to_images"),
    path("resize-image-a4/", views.resize_image_to_a4, name="resize_image_to_a4"),
    path('clear-media/', views.delete_all_files_view, name='clear_media'),
    path("pdf_to_word/", views.pdf_to_word, name="pdf_to_word"),
    path("image-to-word/", views.image_to_word, name="image_to_word"),
    path("split-pdf/", views.split_pdf_upload, name="split_pdf_upload"),
    path("split-pdf/generate/", views.split_pdf_generate, name="split_pdf_generate"),
    path("edit-pdf/", views.edit_pdf_upload, name="edit_pdf_upload"),
    path("edit-pdf/generate/", views.edit_pdf_generate, name="edit_pdf_generate"),
    path("rewrite-pdf/", views.rewrite_pdf_upload, name="rewrite_pdf_upload"),
    path("rewrite-pdf/generate/", views.rewrite_pdf_generate, name="rewrite_pdf_generate"),

]
