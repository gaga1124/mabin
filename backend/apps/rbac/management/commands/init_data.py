from django.core.management.base import BaseCommand
from django.db import transaction
from apps.rbac.models import Role, Permission, Department
from apps.repair.models import RepairCategory
from django.contrib.auth import get_user_model
import logging

logger = logging.getLogger(__name__)
User = get_user_model()

class Command(BaseCommand):
    help = '初始化系统基础数据（角色、权限、部门、分类等）'

    def handle(self, *args, **options):
        try:
            with transaction.atomic():
                self.create_roles()
                self.create_departments()
                self.create_permissions()
                self.create_repair_categories()
                
            self.stdout.write(self.style.SUCCESS('所有系统基础数据初始化完成！'))
        except Exception as e:
            logger.error(f"数据初始化失败: {str(e)}")
            self.stderr.write(self.style.ERROR(f"数据初始化失败: {str(e)}"))

    def create_roles(self):
        """创建系统预设角色"""
        roles = [
            {'name': '超级管理员', 'code': 'super_admin', 'role_type': 'super_admin', 'is_system': True},
            {'name': '院领导', 'code': 'leader', 'role_type': 'leader', 'is_system': True},
            {'name': '行政秘书', 'code': 'secretary', 'role_type': 'secretary', 'is_system': True},
            {'name': '后勤处', 'code': 'logistics', 'role_type': 'logistics', 'is_system': True},
            {'name': '财务处', 'code': 'finance', 'role_type': 'leader', 'is_system': True},
            {'name': '财务处负责人', 'code': 'finance_director', 'role_type': 'leader', 'is_system': True},
            {'name': '科研管理员', 'code': 'research_admin', 'role_type': 'leader', 'is_system': True},
            {'name': '资源管理员', 'code': 'resource_admin', 'role_type': 'leader', 'is_system': True},
            {'name': '辅导员', 'code': 'counselor', 'role_type': 'counselor', 'is_system': True},
            {'name': '任课教师', 'code': 'teacher', 'role_type': 'teacher', 'is_system': True},
            {'name': '学生', 'code': 'student', 'role_type': 'student', 'is_system': True},
        ]
        
        for role_data in roles:
            role, created = Role.objects.get_or_create(
                code=role_data['code'],
                defaults=role_data
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"创建角色: {role.name}"))

    def create_departments(self):
        """创建示例部门"""
        departments = [
            {'name': '学院办公室', 'code': 'office'},
            {'name': '教学管理部', 'code': 'teaching'},
            {'name': '学生工作部', 'code': 'student_affairs'},
            {'name': '科研管理部', 'code': 'research'},
        ]
        
        for dept_data in departments:
            dept, created = Department.objects.get_or_create(
                code=dept_data['code'],
                defaults=dept_data
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"创建部门: {dept.name}"))

    def create_permissions(self):
        """创建基础权限"""
        permissions = [
            # 学生管理权限
            {'name': '查看学生', 'code': 'student:view', 'permission_type': 'menu'},
            {'name': '编辑学生', 'code': 'student:edit', 'permission_type': 'button'},
            {'name': '删除学生', 'code': 'student:delete', 'permission_type': 'button'},
            
            # 流程管理权限
            {'name': '查看流程', 'code': 'workflow:view', 'permission_type': 'menu'},
            {'name': '创建流程', 'code': 'workflow:create', 'permission_type': 'button'},
            {'name': '审批流程', 'code': 'workflow:approve', 'permission_type': 'button'},
            
            # 资源管理权限
            {'name': '查看资源', 'code': 'resource:view', 'permission_type': 'menu'},
            {'name': '预约资源', 'code': 'resource:book', 'permission_type': 'button'},
            {'name': '审批预约', 'code': 'resource:approve', 'permission_type': 'button'},
            
            # 审批管理权限
            {'name': '查看审批', 'code': 'approval:view', 'permission_type': 'menu'},
            {'name': '创建审批', 'code': 'approval:create', 'permission_type': 'button'},
            {'name': '审批申请', 'code': 'approval:approve', 'permission_type': 'button'},
        ]
        
        for perm_data in permissions:
            perm, created = Permission.objects.get_or_create(
                code=perm_data['code'],
                defaults=perm_data
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"创建权限: {perm.name}"))

    def create_repair_categories(self):
        """创建报修分类"""
        categories = [
            {'name': '水电维修', 'icon': 'Lightning', 'order': 1},
            {'name': '网络故障', 'icon': 'Connection', 'order': 2},
            {'name': '设备故障', 'icon': 'Monitor', 'order': 3},
            {'name': '门窗维修', 'icon': 'Door', 'order': 4},
            {'name': '空调维修', 'icon': 'Sunny', 'order': 5},
            {'name': '其他', 'icon': 'More', 'order': 6},
        ]
        
        for cat_data in categories:
            category, created = RepairCategory.objects.get_or_create(
                name=cat_data['name'],
                defaults=cat_data
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"创建报修分类: {category.name}"))
