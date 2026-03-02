from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.core.files.base import ContentFile
from django.db import transaction
import os
import shutil
from .models import ChunkedUpload, Chunk

class ChunkedUploadViewSet(viewsets.ViewSet):
    """分片上传视图集"""
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['post'])
    def initiate(self, request):
        """开始上传任务"""
        file_name = request.data.get('file_name')
        file_size = request.data.get('file_size')
        total_chunks = request.data.get('total_chunks')

        if not all([file_name, file_size, total_chunks]):
            return Response({'error': '缺少必要参数'}, status=400)

        upload = ChunkedUpload.objects.create(
            user=request.user,
            file_name=file_name,
            file_size=file_size,
            total_chunks=total_chunks
        )

        return Response({
            'upload_id': str(upload.upload_id),
            'total_chunks': total_chunks
        })

    @action(detail=True, methods=['post'], url_path='upload-chunk')
    def upload_chunk(self, request, pk=None):
        """上传分片"""
        try:
            upload = ChunkedUpload.objects.get(upload_id=pk, user=request.user)
        except ChunkedUpload.DoesNotExist:
            return Response({'error': '上传任务不存在'}, status=404)

        chunk_index = int(request.data.get('chunk_index'))
        chunk_file = request.FILES.get('chunk')

        if not chunk_file:
            return Response({'error': '请提供分片文件'}, status=400)

        with transaction.atomic():
            chunk, created = Chunk.objects.update_or_create(
                chunked_upload=upload,
                chunk_index=chunk_index,
                defaults={'file': chunk_file}
            )
            
            # 更新已完成分片数
            upload.completed_chunks = upload.chunks.count()
            upload.save()

        return Response({
            'upload_id': pk,
            'chunk_index': chunk_index,
            'completed_chunks': upload.completed_chunks,
            'total_chunks': upload.total_chunks
        })

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """合并分片"""
        try:
            upload = ChunkedUpload.objects.get(upload_id=pk, user=request.user)
        except ChunkedUpload.DoesNotExist:
            return Response({'error': '上传任务不存在'}, status=404)

        if upload.completed_chunks < upload.total_chunks:
            return Response({
                'error': f'分片未全部完成 ({upload.completed_chunks}/{upload.total_chunks})'
            }, status=400)

        # 合并分片
        chunks = upload.chunks.all().order_by('chunk_index')
        from django.core.files.storage import default_storage
        
        # 构建临时合并路径
        temp_file_name = f"merged_{upload.upload_id}_{upload.file_name}"
        temp_file_path = os.path.join(default_storage.location, 'temp_merged', temp_file_name)
        os.makedirs(os.path.dirname(temp_file_path), exist_ok=True)

        try:
            with open(temp_file_path, 'wb') as merged_file:
                for chunk in chunks:
                    with open(chunk.file.path, 'rb') as f:
                        merged_file.write(f.read())
            
            # 创建真正的文件记录（根据业务需求可能不同，此处返回临时路径或处理后的对象）
            # 例如在 electronic_signature 中创建一个 ElectronicFile
            from django.core.files import File
            with open(temp_file_path, 'rb') as f:
                django_file = File(f, name=upload.file_name)
                
                # 记录状态
                upload.status = 'completed'
                upload.save()
                
                # 清理分片记录
                # chunks.delete()
                
                # 这里根据业务逻辑返回，由于 chunked_upload 是通用的，
                # 我们返回一个可以被业务接口使用的标识
                return Response({
                    'message': '分片合并成功',
                    'upload_id': pk,
                    'file_name': upload.file_name,
                    'file_size': upload.file_size,
                    # 此处可返回一个临时的访问令牌或路径，让业务接口来最终处理
                    'temp_file_path': temp_file_path 
                })
        except Exception as e:
            upload.status = 'failed'
            upload.save()
            return Response({'error': f'合并失败: {str(e)}'}, status=500)
        finally:
            # 外部处理完后再清理临时文件，此处暂不删除
            pass
