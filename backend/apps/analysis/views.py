from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import models
from django.db.models import Avg, Count, Sum, Q, F
from django.core.cache import cache
from apps.academic.models import Grade, CourseSelection
from apps.career.models import EmploymentStatistics
from apps.research.models import ResearchProject, ResearchAchievement
from apps.students.models import Student
from apps.rbac.permissions import RBACPermission
from django.utils import timezone

class DashboardStatsView(APIView):
    """大屏数据统计接口"""
    permission_classes = [IsAuthenticated, RBACPermission]

    def get(self, request):
        user = request.user
        # 增加权限过滤：非管理员只能看到本学院数据（如果模型支持）
        dept_id = None
        if not (user.is_superuser or user.has_role('admin')):
            dept_id = user.department_id
            if not dept_id:
                return Response({'error': '普通用户需关联部门后查看统计数据'}, status=403)

        cache_key = f"dashboard_stats_{dept_id or 'global'}"
        cached_data = cache.get(cache_key)
        if cached_data:
            return Response(cached_data)

        # 1. 教学质量分析
        grade_qs = Grade.objects.all()
        if dept_id:
            grade_qs = grade_qs.filter(student__department_id=dept_id)
        
        grade_stats = grade_qs.aggregate(
            avg_score=Avg('score'),
            total_count=Count('id'),
            fail_count=Count('id', filter=Q(score__lt=60))
        )
        avg_score = grade_stats['avg_score'] or 0
        total_grades = grade_stats['total_count'] or 1
        fail_rate = (grade_stats['fail_count'] / total_grades) * 100
        
        # 2. 就业率统计
        emp_qs = EmploymentStatistics.objects.all()
        if dept_id:
            emp_qs = emp_qs.filter(student__department_id=dept_id)
            
        emp_stats = emp_qs.aggregate(
            total=Count('id'),
            employed=Count('id', filter=Q(is_employed=True))
        )
        total_graduates = emp_stats['total']
        employed_count = emp_stats['employed']
        employment_rate = (employed_count / max(total_graduates, 1)) * 100
        
        # 3. 科研成果统计
        res_qs = ResearchProject.objects.all()
        ach_qs = ResearchAchievement.objects.all()
        if dept_id:
            res_qs = res_qs.filter(department_id=dept_id)
            ach_qs = ach_qs.filter(project__department_id=dept_id)
            
        total_projects = res_qs.count()
        total_achievements = ach_qs.count()
        total_funds = res_qs.aggregate(Sum('total_budget'))['total_budget__sum'] or 0
        
        data = {
            'academic': {
                'avg_score': round(float(avg_score), 2),
                'fail_rate': round(fail_rate, 2),
                'total_records': total_grades if grade_stats['total_count'] else 0
            },
            'employment': {
                'total_graduates': total_graduates,
                'employed_count': employed_count,
                'employment_rate': round(employment_rate, 2),
            },
            'research': {
                'total_projects': total_projects,
                'total_achievements': total_achievements,
                'total_funds': float(total_funds),
            },
            'timestamp': timezone.now().isoformat()
        }
        
        # 缓存 10 分钟
        cache.set(cache_key, data, 600)
        return Response(data)

class WarningSystemView(APIView):
    """预警功能接口"""
    permission_classes = [IsAuthenticated, RBACPermission]

    def get(self, request):
        user = request.user
        dept_id = user.department_id if not (user.is_superuser or user.has_role('admin')) else None
        
        cache_key = f"warning_system_{dept_id or 'global'}"
        cached_data = cache.get(cache_key)
        if cached_data:
            return Response(cached_data)

        warnings = []
        
        # 1. 挂科率过高预警
        grade_qs = Grade.objects.all()
        if dept_id:
            grade_qs = grade_qs.filter(student__department_id=dept_id)
            
        course_fails = grade_qs.values('course__name').annotate(
            total=Count('id'),
            fails=Count('id', filter=Q(score__lt=60))
        )
        for cf in course_fails:
            if cf['total'] > 5 and (cf['fails'] / cf['total']) > 0.2:
                warnings.append({
                    'type': 'academic',
                    'level': 'high',
                    'message': f"课程 [{cf['course__name']}] 挂科率异常: {round(cf['fails']/cf['total']*100, 2)}%"
                })
        
        # 2. 经费超支预警
        res_qs = ResearchProject.objects.all()
        if dept_id:
            res_qs = res_qs.filter(department_id=dept_id)
            
        over_budget_projects = res_qs.filter(used_budget__gt=F('total_budget'))
        for p in over_budget_projects:
            warnings.append({
                'type': 'research',
                'level': 'medium',
                'message': f"项目 [{p.project_name}] 经费已超支"
            })
            
        cache.set(cache_key, warnings, 600)
        return Response(warnings)

class DecisionSupportView(APIView):
    """决策建议接口"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # 基于历史数据的趋势分析示例
        # 1. 热门专业预测 (基于选课人数)
        hot_majors = CourseSelection.objects.values('student__major').annotate(
            selection_count=Count('id')
        ).order_by('-selection_count')[:5]
        
        return Response({
            'trend_analysis': {
                'hot_majors': hot_majors,
                'suggestion': "建议根据选课趋势调整下一年度专业招生规模计划。"
            }
        })
