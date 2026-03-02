from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import User, UserProfile


class UserProfileSerializer(serializers.ModelSerializer):
    """用户档案序列化器"""
    class Meta:
        model = UserProfile
        fields = ['job_title', 'employee_id', 'bio', 'extra_data']


class UserBriefSerializer(serializers.ModelSerializer):
    """用户简要信息序列化器"""
    class Meta:
        model = User
        fields = ['id', 'username', 'real_name', 'avatar']


class TeacherSerializer(serializers.ModelSerializer):
    """教师序列化器"""
    profile = UserProfileSerializer(read_only=True)
    department_name = serializers.CharField(source='department.name', read_only=True)
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'real_name', 'gender', 'phone', 'email',
            'avatar', 'department', 'department_name', 'is_active',
            'created_at', 'profile'
        ]
        read_only_fields = ['id', 'created_at']

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        request = self.context.get('request')
        user = request.user if request else None
        
        # 如果不是管理员且不是本人，隐藏敏感信息
        if user and not (user.is_superuser or user.has_role('admin') or user.id == instance.id):
            sensitive_fields = ['phone', 'email', 'id_card', 'username']
            for field in sensitive_fields:
                if field in ret:
                    # 部分隐藏手机号和邮箱
                    if field == 'phone' and ret[field]:
                        ret[field] = ret[field][:3] + '****' + ret[field][7:]
                    elif field == 'email' and ret[field]:
                        parts = ret[field].split('@')
                        ret[field] = parts[0][:2] + '****@' + parts[1]
                    else:
                        ret[field] = '********'
            
            # 隐藏详细档案
            if 'profile' in ret:
                ret['profile'] = {
                    'job_title': ret['profile'].get('job_title'),
                    'employee_id': '********'
                }
        return ret


class UserSerializer(serializers.ModelSerializer):
    """用户序列化器"""
    profile = UserProfileSerializer(read_only=True)
    department_name = serializers.CharField(source='department.name', read_only=True)
    role = serializers.SerializerMethodField()
    role_type = serializers.SerializerMethodField()
    role_list = serializers.SerializerMethodField()
    positions = serializers.SerializerMethodField()
    main_department = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'real_name', 'gender', 'phone', 'id_card', 'email',
            'avatar', 'department', 'department_name', 'is_active',
            'is_staff', 'is_superuser', 'created_at', 'profile', 'role', 'role_type', 'role_list', 'positions', 'main_department'
        ]
        read_only_fields = ['id', 'is_staff', 'is_superuser', 'created_at']

    def get_role(self, obj):
        if getattr(obj, 'is_superuser', False):
            return 'admin'
        try:
            from apps.rbac.models import UserRole
            role_codes = set(UserRole.objects.filter(user=obj).values_list('role__code', flat=True))
            if 'admin' in role_codes:
                return 'admin'
            if 'teacher' in role_codes:
                return 'teacher'
            if 'staff' in role_codes:
                return 'staff'
            if 'student' in role_codes:
                return 'student'
        except Exception:
            pass
        return 'student'
    
    def get_role_list(self, obj):
        try:
            from apps.rbac.models import UserRole
            roles = UserRole.objects.filter(user=obj).select_related('role')
            return [{'id': ur.role.id, 'name': ur.role.name, 'code': ur.role.code, 'role_type': ur.role.role_type} for ur in roles]
        except Exception:
            return []

    def get_role_type(self, obj):
        try:
            from apps.rbac.models import UserRole
            ur = UserRole.objects.filter(user=obj).select_related('role').first()
            if ur:
                return ur.role.role_type
        except Exception:
            pass
        return 'student'

    def get_positions(self, obj):
        try:
            from apps.rbac.models import UserPosition
            positions = UserPosition.objects.filter(user=obj).select_related('department')
            return [{
                'id': p.id,
                'department_id': p.department.id,
                'department_name': p.department.name,
                'position_code': p.position_code,
                'position_name': p.get_position_code_display(),
                'is_main': p.is_main
            } for p in positions]
        except Exception:
            return []
    
    def get_main_department(self, obj):
        try:
            from apps.rbac.models import UserPosition
            main_pos = UserPosition.objects.filter(user=obj, is_main=True).select_related('department').first()
            if main_pos:
                return {'id': main_pos.department.id, 'name': main_pos.department.name}
        except Exception:
            pass
        return None


class UserCreateSerializer(serializers.ModelSerializer):
    """用户创建序列化器"""
    password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    employee_id = serializers.CharField(write_only=True, label='工号')
    role_code = serializers.ChoiceField(
        choices=[('teacher', '教师'), ('student', '学生'), ('staff', '职工')],
        write_only=True,
        required=True
    )
    
    class Meta:
        model = User
        fields = [
            'username', 'password', 'real_name', 'gender', 'phone', 'id_card', 'email',
            'department', 'employee_id', 'role_code'
        ]
        extra_kwargs = {
            'username': {'required': True},
            'real_name': {'required': True},
            'department': {'required': True}
        }

    def create(self, validated_data):
        employee_id = validated_data.pop('employee_id')
        role_code = validated_data.pop('role_code')
        
        if not validated_data.get('password'):
            validated_data['password'] = '123456'  # 默认密码
        
        user = User.objects.create_user(**validated_data)
        
        # 创建用户档案
        UserProfile.objects.create(user=user, employee_id=employee_id)
        
        # 分配角色
        try:
            from apps.rbac.models import Role, UserRole
            role = Role.objects.filter(code=role_code).first()
            if role:
                UserRole.objects.create(user=user, role=role)
        except Exception:
            pass
        
        return user


class UserUpdateSerializer(serializers.ModelSerializer):
    """用户更新序列化器"""
    class Meta:
        model = User
        fields = ['real_name', 'gender', 'phone', 'email', 'avatar', 'department']


class LoginSerializer(serializers.Serializer):
    """登录序列化器"""
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True, write_only=True)
    
    def validate(self, data):
        username = data.get('username')
        password = data.get('password')
        
        user = User.objects.filter(username=username).first()
        
        if user:
            from django.utils import timezone
            # 检查是否被锁定
            if user.is_locked:
                if user.locked_until and user.locked_until > timezone.now():
                    remain_time = (user.locked_until - timezone.now()).seconds // 60
                    raise serializers.ValidationError(f'账号已被锁定，请在 {remain_time} 分钟后重试')
                else:
                    # 自动解锁
                    user.is_locked = False
                    user.failed_login_attempts = 0
                    user.locked_until = None
                    user.save()

        user = authenticate(username=username, password=password)
        
        if not user:
            # 记录失败尝试
            target_user = User.objects.filter(username=username).first()
            if target_user:
                target_user.failed_login_attempts += 1
                if target_user.failed_login_attempts >= 5:
                    target_user.is_locked = True
                    target_user.locked_until = timezone.now() + timezone.timedelta(minutes=30)
                target_user.save()
                
                if target_user.is_locked:
                    raise serializers.ValidationError('登录失败次数过多，账号已锁定30分钟')
            
            raise serializers.ValidationError('用户名或密码错误')
            
        if not user.is_active:
            raise serializers.ValidationError('账号已被禁用')
            
        # 登录成功，重置失败尝试
        user.failed_login_attempts = 0
        user.is_locked = False
        user.locked_until = None
        user.save()
        
        return {'user': user}
