from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import FileUploadView, ChunkedUploadViewSet

router = DefaultRouter()
router.register(r'chunked-upload', ChunkedUploadViewSet, basename='chunked-upload')

urlpatterns = [
    path('upload/', FileUploadView.as_view(), name='file-upload'),
    path('', include(router.urls)),
]
