from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta,date
from rest_framework.test import APIClient
from core.models import *
from core.services.importer import import_statistics
from core.services.reports import make_report
class OperationsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.a=Department.objects.create(name='A');cls.b=Department.objects.create(name='B')
        for name,role,dep in [('emp','employee',cls.a),('emp2','employee',cls.a),('other','employee',cls.b),('mgr','manager',cls.a),('org','organizer',cls.a),('spec','specialist',cls.a),('guest','guest',None),('admin','admin',None)]:
            u=User.objects.create_user(username=name,password='test');Profile.objects.create(user=u,role=role,department=dep)
            if role=='employee':Membership.objects.create(user=u,department=dep,valid_from=date(2020,1,1))
        cls.e=Event.objects.create(title='Test',format='Вебинар',department=cls.a,organizer=User.objects.get(username='org'),starts_at=timezone.now()+timedelta(days=2),ends_at=timezone.now()+timedelta(days=2,hours=1),capacity=1)
        cls.slot=Slot.objects.create(specialist=User.objects.get(username='spec'),starts_at=timezone.now()+timedelta(days=1),ends_at=timezone.now()+timedelta(days=1,minutes=30))
    def client_for(self,name):
        c=APIClient();c.force_authenticate(User.objects.get(username=name));return c
    def test_auth(self):self.assertEqual(APIClient().get('/api/events/').status_code,401)
    def test_guest(self):self.assertEqual(self.client_for('guest').get('/api/events/').json(),[])
    def test_cross_department(self):
        c=self.client_for('other');self.assertEqual(c.get('/api/events/').json(),[]);self.assertEqual(c.post('/api/register/',{'id':self.e.pk}).status_code,404)
    def test_registration_limit_and_cancel(self):
        c=self.client_for('emp');self.assertEqual(c.post('/api/register/',{'id':self.e.pk}).status_code,200);self.assertEqual(c.post('/api/register/',{'id':self.e.pk}).status_code,409)
        self.assertEqual(self.client_for('emp2').post('/api/register/',{'id':self.e.pk}).status_code,409)
        r=Registration.objects.get(event=self.e);self.assertEqual(c.post('/api/cancel/',{'id':r.pk}).status_code,200);self.assertEqual(self.client_for('emp2').post('/api/register/',{'id':self.e.pk}).status_code,200)
    def test_book_limit(self):
        c=self.client_for('emp');self.assertEqual(c.post('/api/book/',{'id':self.slot.pk,'topic':'A'}).status_code,200)
        self.assertEqual(self.client_for('emp2').post('/api/book/',{'id':self.slot.pk,'topic':'B'}).status_code,409)
    def test_cross_department_slot(self):self.assertEqual(self.client_for('other').post('/api/book/',{'id':self.slot.pk,'topic':'A'}).status_code,404)
    def test_report_scope(self):
        r=self.client_for('mgr').get('/api/reports/').json()
        self.assertEqual([x['name'] for x in r['coverage']],['A']);self.assertEqual(self.client_for('emp').get('/api/reports/').status_code,403)
    def test_org_scope(self):self.assertEqual(self.client_for('emp').post('/api/sync/',{'id':self.e.pk}).status_code,403)
    def test_mock_reimport(self):
        now=timezone.now();e=Event.objects.create(title='End',format='Вебинар',organizer=User.objects.get(username='org'),starts_at=now-timedelta(hours=2),ends_at=now-timedelta(hours=1),capacity=20,external_id='x')
        u=User.objects.get(username='emp');r=Registration.objects.create(event=e,user=u,created_at=e.starts_at-timedelta(days=1))
        row={'id':'a','participant':'emp','joined_at':e.starts_at.isoformat(),'left_at':(e.starts_at+timedelta(minutes=45)).isoformat()}
        class Adapter:
            def fetch(self,external_id):return {'event_id':'x','complete':True,'sessions':[row,row]}
        for _ in range(2):self.assertEqual(import_statistics(e,Adapter()).status,'success')
        a=Attendance.objects.get(registration=r);self.assertEqual(a.duration_sec,2700);self.assertEqual(Session.objects.filter(attendance=a).count(),1)
        report=make_report(User.objects.get(username='mgr'),date.today()-timedelta(days=1),date.today()+timedelta(days=1))
        self.assertEqual(report['attendance'][0]['attendance'],100);self.assertEqual(report['presence'][0]['presence'],75);self.assertEqual(report['coverage'][0]['coverage'],50)
