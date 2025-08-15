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

]
