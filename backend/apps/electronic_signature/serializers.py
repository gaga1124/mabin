"""
电子签章模块序列化器
"""

from rest_framework import serializers
from .models import ElectronicFile, DepartmentSignature, FileRecipient, SignatureOperationLog, ElectronicFileVersion, Folder
from apps.rbac.serializers import DepartmentSerializer
from apps.users.serializers import UserBriefSerializer


class FolderSerializer(serializers.ModelSerializer):
    """文件夹序列化器"""
    creator_name = serializers.CharField(source='creator.real_name', read_only=True)
    department_name = serializers.CharField(source='department.name', read_only=True)
    child_count = serializers.SerializerMethodField()
    file_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Folder
        fields = [
            'id', 'name', 'parent', 'department', 'department_name', 
            'creator', 'creator_name', 'child_count', 'file_count', 
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'creator', 'created_at', 'updated_at']

    def get_child_count(self, obj):
        return obj.children.count()

    def get_file_count(self, obj):
        return obj.files.count()

    def validate_parent(self, value):
        if value:
            if value.get_depth() >= 5:
                raise serializers.ValidationError("文件夹层级不能超过5层")
        return value


class ElectronicFileVersionSerializer(serializers.ModelSerializer):
    """电子文件版本序列化器"""
    uploader_name = serializers.CharField(source='uploader.real_name', read_only=True)
    
    class Meta:
        model = ElectronicFileVersion
        fields = ['id', 'version_number', 'file_obj', 'file_name', 'file_size', 'uploader', 'uploader_name', 'comment', 'created_at']
        read_only_fields = ['created_at']


class DepartmentSignatureSerializer(serializers.ModelSerializer):
    """部门签章序列化器"""
    department = DepartmentSerializer(read_only=True)
    department_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = DepartmentSignature
        fields = ['id', 'department', 'department_id', 'name', 'signature_image', 'is_active', 'created_at']
        read_only_fields = ['created_at']


class ElectronicFileListSerializer(serializers.ModelSerializer):
    """电子文件列表序列化器"""
    department = DepartmentSerializer(read_only=True)
    signature = DepartmentSignatureSerializer(read_only=True)
    signer = UserBriefSerializer(read_only=True)
    recipient_count = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    folder_name = serializers.CharField(source='folder.name', read_only=True)
    
    class Meta:
        model = ElectronicFile
        fields = [
            'id', 'title', 'description', 'file_name', 'file_size', 'file_size_display',
            'file_type', 'department', 'signature', 'signer', 'signed_at',
            'status', 'created_at', 'recipient_count', 'unread_count', 'folder', 'folder_name'
        ]
    
    def get_recipient_count(self, obj):
        return obj.recipients.count()
    
    def get_unread_count(self, obj):
        return obj.recipients.filter(is_read=False).count()


class ElectronicFileDetailSerializer(serializers.ModelSerializer):
    """电子文件详情序列化器"""
    department = DepartmentSerializer(read_only=True)
    signature = DepartmentSignatureSerializer(read_only=True)
    signer = UserBriefSerializer(read_only=True)
    recipients = serializers.SerializerMethodField()
    verification_result = serializers.SerializerMethodField()
    versions = ElectronicFileVersionSerializer(many=True, read_only=True)
    folder_info = FolderSerializer(source='folder', read_only=True)
    
    class Meta:
        model = ElectronicFile
        fields = [
            'id', 'title', 'description', 'file', 'file_name', 'file_size', 'file_size_display',
            'file_type', 'content_type', 'department', 'signature', 'signer', 'signed_at',
            'signature_hash', 'status', 'created_at', 'updated_at', 'recipients',
            'verification_result', 'versions', 'folder', 'folder_info'
        ]
    
    def get_recipients(self, obj):
        recipients = FileRecipient.objects.filter(file=obj)
        return [{
            'id': r.id,
            'user': UserBriefSerializer(r.recipient).data,
            'is_read': r.is_read,
            'read_at': r.read_at
        } for r in recipients]
    
    def get_verification_result(self, obj):
        if obj.status == 'signed' or obj.status == 'sent':
            is_valid, message = obj.verify_signature()
            return {
                'is_valid': is_valid,
                'message': message
            }
        return None


class ElectronicFileCreateSerializer(serializers.ModelSerializer):
    """电子文件创建序列化器"""
    department_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = ElectronicFile
        fields = [
            'id', 'title', 'description', 'file', 'department_id', 'folder'
        ]
    
    def validate_file(self, value):
        # 限制文件大小为 50MB
        max_size = 50 * 1024 * 1024
        if value.size > max_size:
            raise serializers.ValidationError('文件大小不能超过 50MB')
            
        # 限制文件格式
        ext = value.name.split('.')[-1].lower()
        allowed_extensions = ['pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt', 'jpg', 'jpeg', 'png', 'gif']
        if ext not in allowed_extensions:
            raise serializers.ValidationError(f'不支持的文件格式: {ext}。支持的格式: {", ".join(allowed_extensions)}')
            
        return value
    
    def create(self, validated_data):
        department_id = validated_data.pop('department_id')
        from apps.rbac.models import Department
        department = Department.objects.get(id=department_id)
        validated_data['department'] = department
        return super().create(validated_data)


class FileRecipientSerializer(serializers.ModelSerializer):
    """文件接收人序列化器"""
    recipient = UserBriefSerializer(read_only=True)
    recipient_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = FileRecipient
        fields = ['id', 'recipient', 'recipient_id', 'is_read', 'read_at', 'created_at']


class SignatureOperationLogSerializer(serializers.ModelSerializer):
    """签章操作日志序列化器"""
    user = UserBriefSerializer(read_only=True)
    department = DepartmentSerializer(read_only=True)
    file = ElectronicFileListSerializer(read_only=True)
    
    class Meta:
        model = SignatureOperationLog
        fields = [
            'id', 'operation', 'file', 'user', 'department',
            'ip_address', 'user_agent', 'details', 'created_at'
        ]
        read_only_fields = ['created_at']


class SignFileSerializer(serializers.Serializer):
    """文件签章序列化器"""
    signature_id = serializers.IntegerField(required=True)


class SendFileSerializer(serializers.Serializer):
    """文件发送序列化器"""
    recipient_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=True
    )
    send_all = serializers.BooleanField(default=False)
    departments = serializers.ListField(
        child=serializers.IntegerField(),
        required=False
    )


class VerifyFileSerializer(serializers.Serializer):
    """文件验签序列化器"""
    file_id = serializers.IntegerField(required=True)
