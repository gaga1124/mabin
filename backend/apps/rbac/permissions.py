from rest_framework import permissions
from .models import UserRole, RolePermission, Permission

class RBACPermission(permissions.BasePermission):
    """
    基于角色的权限控制 (RBAC)
    检查当前用户所属角色的权限列表中是否包含当前请求的 API 路径和方法
    """
    def has_permission(self, request, view):
        # 超级管理员拥有所有权限
        if request.user and request.user.is_superuser:
            return True
        
        # 获取当前请求的路径和方法
        path = request.path
        method = request.method.upper()
        
        # 获取用户拥有的所有 API 类型权限
        user_permissions = Permission.objects.filter(
            role_permissions__role__user_roles__user=request.user,
            permission_type='api',
            is_active=True
        ).distinct()
        
        # 简单匹配：检查是否有任何权限记录的路径和方法与当前请求匹配
        # 这里可以使用更复杂的正则匹配，但先实现基础逻辑
        for perm in user_permissions:
            if perm.path and path.startswith(perm.path):
                if not perm.method or perm.method.upper() == method:
                    return True
        
        # 如果没有明确定义的 API 权限，则回退到基础检查
        # 对于某些通用的接口（如获取自己信息），可以默认允许
        if path.startswith('/api/users/me/') or path.startswith('/api/users/logout/'):
            return True

        return False
