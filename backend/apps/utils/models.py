from django.db import models
from django.conf import settings
import os
import uuid

class ChunkedUpload(models.Model):
    """大文件分片上传临时存储"""
    upload_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='chunked_uploads'
    )
    file_name = models.CharField(max_length=255)
    file_size = models.BigIntegerField()
    total_chunks = models.IntegerField()
    completed_chunks = models.IntegerField(default=0)
    status = models.CharField(
        max_length=20,
        choices=[('uploading', '上传中'), ('completed', '已完成'), ('failed', '已失败')],
        default='uploading'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'utils_chunked_uploads'
        verbose_name = '分片上传'
        verbose_name_plural = '分片上传'

    def __str__(self):
        return f"{self.file_name} ({self.upload_id})"

class Chunk(models.Model):
    """分片数据"""
    chunked_upload = models.ForeignKey(
        ChunkedUpload,
        on_delete=models.CASCADE,
        related_name='chunks'
    )
    chunk_index = models.IntegerField()
    file = models.FileField(upload_to='chunked_uploads/%Y/%m/%d/')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'utils_chunks'
        verbose_name = '文件分片'
        verbose_name_plural = '文件分片'
        unique_together = ('chunked_upload', 'chunk_index')
