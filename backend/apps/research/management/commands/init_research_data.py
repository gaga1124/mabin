from django.core.management.base import BaseCommand
from django.db import transaction
from apps.research.models import ResearchProject, ResearchAchievement, ResearchTeam, TeamTask, TeamMeeting
from django.contrib.auth import get_user_model
from datetime import date, timedelta
import logging

logger = logging.getLogger(__name__)
User = get_user_model()

class Command(BaseCommand):
    help = '初始化科研模块测试数据'

    def handle(self, *args, **options):
        try:
            with transaction.atomic():
                self.create_research_data()
            self.stdout.write(self.style.SUCCESS('科研模块测试数据初始化完成！'))
        except Exception as e:
            logger.error(f"科研数据初始化失败: {str(e)}")
            self.stderr.write(self.style.ERROR(f"科研数据初始化失败: {str(e)}"))

    def create_research_data(self):
        # 获取用户
        admin = User.objects.filter(is_superuser=True).first()
        teacher = User.objects.filter(user_roles__role__code='teacher').first()
        student = User.objects.filter(user_roles__role__code='student').first()
        
        if not admin or not teacher:
            self.stdout.write(self.style.WARNING("缺少必要的用户（admin 或 teacher），请先运行 init_data 脚本。"))
            return

        # 1. 创建科研项目
        p1, created = ResearchProject.objects.get_or_create(
            project_code='NSFC-2024-001',
            defaults={
                'project_name': '基于深度学习的高校智慧校园管理系统研究',
                'project_type': 'national',
                'principal': teacher,
                'description': '本项目旨在利用深度学习技术优化高校行政管理流程，提升办公效率。',
                'start_date': date(2024, 1, 1),
                'end_date': date(2026, 12, 31),
                'status': 'approved',
                'total_budget': 500000.00,
                'used_budget': 50000.00,
                'budget_details': [
                    {'category': '设备费', 'amount': 200000, 'used': 30000},
                    {'category': '材料费', 'amount': 100000, 'used': 10000},
                    {'category': '劳务费', 'amount': 100000, 'used': 10000},
                    {'category': '差旅费', 'amount': 100000, 'used': 0}
                ]
            }
        )
        if created:
            if student:
                p1.members.add(student)
            self.stdout.write(self.style.SUCCESS(f"创建项目: {p1.project_name}"))

        p2, created = ResearchProject.objects.get_or_create(
            project_code='PROV-2024-023',
            defaults={
                'project_name': '大数据背景下学生就业去向精准预测模型',
                'project_type': 'provincial',
                'principal': teacher,
                'description': '分析历史就业数据，建立多维度预测模型，为学生提供精准就业指导。',
                'start_date': date(2024, 3, 1),
                'end_date': date(2025, 2, 28),
                'status': 'midterm',
                'total_budget': 150000.00,
                'used_budget': 80000.00,
                'budget_details': [
                    {'category': '数据采集费', 'amount': 50000, 'used': 45000},
                    {'category': '劳务费', 'amount': 100000, 'used': 35000}
                ]
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f"创建项目: {p2.project_name}"))

        # 2. 创建科研成果
        a1, created = ResearchAchievement.objects.get_or_create(
            title='A Survey of Intelligent Campus Management Systems',
            defaults={
                'project': p1,
                'achievement_type': 'paper',
                'first_author': teacher,
                'journal': 'IEEE Transactions on Education',
                'publish_date': date(2024, 5, 20),
                'volume': 'Vol. 67, No. 3',
                'is_verified': True,
                'reward_amount': 5000.00
            }
        )
        if created:
            if student:
                a1.authors.add(teacher, student)
            else:
                a1.authors.add(teacher)
            self.stdout.write(self.style.SUCCESS(f"创建成果: {a1.title}"))

        # 3. 创建科研团队
        t1, created = ResearchTeam.objects.get_or_create(
            name='智慧校园研发组',
            defaults={
                'leader': teacher,
                'description': '专注于高校信息化、智慧化建设的研究团队。'
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f"创建团队: {t1.name}"))
