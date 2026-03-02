import json
from django.utils.deprecation import MiddlewareMixin
from .models import OperationAuditLog

class AuditLogMiddleware(MiddlewareMixin):
    """
    审计日志中间件：自动记录非 GET 请求的操作日志
    """
    def process_response(self, request, response):
        # 仅记录非 GET 和 HEAD 请求，或者是登录/登出请求
        if request.method in ['GET', 'HEAD'] and not (request.path.endswith('/login/') or request.path.endswith('/logout/')):
            return response

        # 获取用户信息
        user = request.user if request.user.is_authenticated else None
        
        # 排除某些路径
        exclude_paths = ['/api/view-logs/', '/api/audit-logs/']
        if any(request.path.startswith(path) for path in exclude_paths):
            return response

        # 尝试获取操作描述和模块名
        # 这里可以通过视图的 docstring 或者自定义属性获取，先实现基础逻辑
        module = "未知模块"
        action = "other"
        description = f"访问了 {request.path}"

        if "/api/users/" in request.path:
            module = "用户管理"
        elif "/api/rbac/" in request.path:
            module = "权限管理"
        elif "/api/workflow/" in request.path:
            module = "工作流管理"
        elif "/api/electronic-signature/" in request.path:
            module = "电子签章"
        elif "/api/academic/" in request.path:
            module = "教务管理"
        elif "/api/students/" in request.path:
            module = "学生管理"

        method_map = {
            'POST': 'create',
            'PUT': 'update',
            'PATCH': 'update',
            'DELETE': 'delete'
        }
        
        if request.path.endswith('/login/'):
            action = 'login'
            description = "用户登录"
        elif request.path.endswith('/logout/'):
            action = 'logout'
            description = "用户登出"
        else:
            action = method_map.get(request.method, 'other')
            description = f"{request.method} 操作 {request.path}"

        # 获取 IP
        ip = request.META.get('HTTP_X_FORWARDED_FOR', request.META.get('REMOTE_ADDR', '')).split(',')[0].strip()

        # 准备数据记录
        try:
            payload = None
            if request.method in ['POST', 'PUT', 'PATCH']:
                try:
                    payload = json.loads(request.body.decode('utf-8'))
                    # 敏感信息脱敏
                    if 'password' in payload:
                        payload['password'] = '******'
                except:
                    pass

            OperationAuditLog.objects.create(
                user=user,
                module=module,
                action=action,
                description=description,
                path=request.path,
                method=request.method,
                ip_address=ip,
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                status_code=response.status_code,
                payload=payload
            )
        except Exception as e:
            print(f"Audit log error: {e}")

        return response
