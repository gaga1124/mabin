from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from apps.rbac.permissions import RBACPermission
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.contrib.auth.hashers import check_password, make_password
from django_filters.rest_framework import DjangoFilterBackend
from .models import UserProfile
from .serializers import (
    UserSerializer, UserCreateSerializer, LoginSerializer, UserProfileSerializer,
    TeacherSerializer
)

User = get_user_model()


class UserViewSet(viewsets.ModelViewSet):
    """用户视图集"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, RBACPermission]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['department', 'is_active']
    search_fields = ['username', 'real_name', 'phone', 'email']
    ordering_fields = ['created_at', 'username']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return UserCreateSerializer
        return UserSerializer
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def me(self, request):
        """获取当前用户信息"""
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)
    
    @action(detail=False, methods=['put'], permission_classes=[IsAuthenticated])
    def update_me(self, request):
        """更新当前用户信息"""
        serializer = self.get_serializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'], permission_classes=[AllowAny])
    def login(self, request):
        """用户登录"""
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        
        # 更新最后登录时间
        user.last_login = timezone.now()
        user.save(update_fields=['last_login'])
        
        # 生成JWT token
        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)
        refresh_token = str(refresh)
        
        response = Response({
            'user': UserSerializer(user).data,
            'access': access_token,  # 仍然返回，但前端不应存入localStorage
            'refresh': refresh_token
        })
        
        # 设置HttpOnly Cookie
        from django.conf import settings
        cookie_settings = settings.SIMPLE_JWT
        
        response.set_cookie(
            key=cookie_settings['AUTH_COOKIE'],
            value=access_token,
            expires=timezone.now() + cookie_settings['ACCESS_TOKEN_LIFETIME'],
            secure=not settings.DEBUG,
            httponly=cookie_settings['AUTH_COOKIE_HTTP_ONLY'],
            samesite=cookie_settings['AUTH_COOKIE_SAMESITE'],
            path=cookie_settings['AUTH_COOKIE_PATH'],
        )
        
        response.set_cookie(
            key=cookie_settings['AUTH_COOKIE_REFRESH'],
            value=refresh_token,
            expires=timezone.now() + cookie_settings['REFRESH_TOKEN_LIFETIME'],
            secure=not settings.DEBUG,
            httponly=cookie_settings['AUTH_COOKIE_HTTP_ONLY'],
            samesite=cookie_settings['AUTH_COOKIE_SAMESITE'],
            path=cookie_settings['AUTH_COOKIE_PATH'],
        )
        
        return response
    
    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated])
    def logout(self, request):
        """用户登出"""
        response = Response({'message': '登出成功'})
        from django.conf import settings
        cookie_settings = settings.SIMPLE_JWT
        
        response.delete_cookie(cookie_settings['AUTH_COOKIE'], path=cookie_settings['AUTH_COOKIE_PATH'])
        response.delete_cookie(cookie_settings['AUTH_COOKIE_REFRESH'], path=cookie_settings['AUTH_COOKIE_PATH'])
        return response
    
    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated])
    def change_password(self, request):
        """修改密码"""
        old_password = request.data.get('old_password')
        new_password = request.data.get('new_password')
        
        if not old_password or not new_password:
            return Response({'error': '请提供原密码和新密码'}, status=status.HTTP_400_BAD_REQUEST)
        
        if not check_password(old_password, request.user.password):
            return Response({'error': '原密码错误'}, status=status.HTTP_400_BAD_REQUEST)
        
        if len(new_password) < 6:
            return Response({'error': '新密码长度不能少于6位'}, status=status.HTTP_400_BAD_REQUEST)
        
        request.user.password = make_password(new_password)
        request.user.save()
        
        return Response({'message': '密码修改成功'})


class UserProfileViewSet(viewsets.ModelViewSet):
    """用户档案视图集"""
    queryset = UserProfile.objects.all()
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get', 'put'], permission_classes=[IsAuthenticated])
    def my_profile(self, request):
        """获取或更新当前用户档案"""
        profile, created = UserProfile.objects.get_or_create(user=request.user)
        
        if request.method == 'GET':
            serializer = self.get_serializer(profile)
            return Response(serializer.data)
        
        elif request.method == 'PUT':
            serializer = self.get_serializer(profile, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data)

class TeacherViewSet(viewsets.ModelViewSet):
    """教师管理视图集"""
    queryset = User.objects.filter(user_roles__role__code='teacher')
    serializer_class = TeacherSerializer
    permission_classes = [IsAuthenticated, RBACPermission]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['department', 'is_active', 'profile__job_title']
    search_fields = ['real_name', 'username', 'phone', 'profile__employee_id']
    ordering_fields = ['created_at', 'username', 'profile__employee_id']
    
    def get_queryset(self):
        user = self.request.user
        queryset = User.objects.filter(user_roles__role__code='teacher')
        
        # 超级管理员和管理员可以查看所有教师
        if user.is_superuser or user.has_role('admin'):
            return queryset
            
        # 教师本人只能查看自己的档案详情（如果是 list 操作，通常教师列表是可以公开查阅的，但档案详情应限制）
        if self.action == 'retrieve':
            return queryset.filter(id=user.id)
            
        # 默认情况下，非管理用户只能看到公开信息（可以在序列化器中进一步脱敏）
        return queryset
    
    @action(detail=False, methods=['post'])
    def bulk_create(self, request):
        """批量创建教师"""
        teachers_data = request.data.get('teachers', [])
        if not teachers_data or not isinstance(teachers_data, list):
            return Response({'error': '请提供教师列表数据'}, status=status.HTTP_400_BAD_REQUEST)
        
        created = []
        errors = []
        
        from django.db import transaction
        try:
            with transaction.atomic():
                for idx, data in enumerate(teachers_data):
                    try:
                        employee_id = data.get('employee_id')
                        if not employee_id:
                            raise ValueError(f'第 {idx+1} 条数据工号不能为空')
                        
                        real_name = data.get('real_name')
                        if not real_name:
                            raise ValueError(f'第 {idx+1} 条数据姓名不能为空')
                        
                        department_id = data.get('department')
                        department_name = data.get('department_name', '')
                        
                        if not department_id and department_name:
                            from apps.rbac.models import Department
                            dept = Department.objects.filter(name=department_name).first()
                            if dept:
                                department_id = dept.id
                        
                        job_title = data.get('job_title', '')
                        phone = data.get('phone', '')
                        email = data.get('email', '')
                        id_card = data.get('id_card', '')
                        
                        username = employee_id
                        password = employee_id # 初始密码设为工号
                        
                        user = User.objects.create_user(
                            username=username,
                            password=password,
                            real_name=real_name,
                            phone=phone,
                            email=email,
                            id_card=id_card,
                            department_id=department_id
                        )
                        
                        UserProfile.objects.update_or_create(
                            user=user,
                            defaults={
                                'job_title': job_title,
                                'employee_id': employee_id
                            }
                        )
                        
                        from apps.rbac.models import Role, UserRole
                        role = Role.objects.get(code='teacher')
                        UserRole.objects.get_or_create(user=user, role=role)
                        
                        created.append({'id': user.id, 'username': username, 'real_name': real_name})
                        
                    except Exception as e:
                        # 在事务内部抛出异常以触发回滚
                        raise e
                        
                return Response({
                    'message': f'成功创建 {len(created)} 位教师账号',
                    'created': created,
                    'total': len(teachers_data)
                })
        except Exception as e:
            return Response({
                'error': f'批量导入失败：{str(e)}',
                'details': '所有操作已回滚，请检查数据后重试'
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def bulk_delete(self, request):
        """批量删除教师"""
        ids = request.data.get('ids', [])
        if not ids:
            return Response({'error': '请提供要删除的ID列表'}, status=status.HTTP_400_BAD_REQUEST)
        
        # 确保只删除教师账号，且不包含超级管理员或当前用户
        users_to_delete = User.objects.filter(
            id__in=ids, 
            user_roles__role__code='teacher'
        ).exclude(is_superuser=True).exclude(id=request.user.id)
        
        count = users_to_delete.count()
        users_to_delete.delete()
        
        return Response({'message': f'成功删除 {count} 位教师账号', 'deleted_count': count})
