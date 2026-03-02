"""
学生管理测试用例
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from .models import Student

User = get_user_model()


class StudentAPITestCase(TestCase):
    """学生API测试"""
    
    def setUp(self):
        """测试前置设置"""
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='teacher',
            password='testpass123',
            real_name='测试教师'
        )
        self.student_user = User.objects.create_user(
            username='student001',
            password='testpass123',
            real_name='测试学生'
        )
        self.student = Student.objects.create(
            user=self.student_user,
            student_id='2021001',
            major='计算机科学',
            class_name='2021级1班',
            grade='2021级',
            political_status='member'
        )
    
    def test_get_student_list(self):
        """测试获取学生列表"""
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/students/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_get_student_detail(self):
        """测试获取学生详情"""
        self.client.force_authenticate(user=self.user)
        response = self.client.get(f'/api/students/{self.student.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['student_id'], '2021001')
    
    def test_get_student_records(self):
        """测试获取学生档案记录"""
        self.client.force_authenticate(user=self.user)
        response = self.client.get(f'/api/students/{self.student.id}/records/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_student_status_change_approval(self):
        """测试学籍变更审批流程"""
        self.client.force_authenticate(user=self.user)
        # 1. 提交敏感学籍变更（休学）
        payload = {
            'student': self.student.id,
            'change_type': 'suspend',
            'from_status': 'active',
            'to_status': 'suspended',
            'reason': '身体原因'
        }
        response = self.client.post('/api/students/status-changes/', payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], 'pending') # 敏感操作应为待审批
        
        record_id = response.data['id']
        
        # 2. 超级管理员审批
        admin_user = User.objects.create_superuser(username='admin', password='adminpass', email='admin@test.com')
        self.client.force_authenticate(user=admin_user)
        
        approve_payload = {'action': 'approve', 'comment': '同意申请'}
        response = self.client.post(f'/api/students/status-changes/{record_id}/approve/', approve_payload)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'approved')
