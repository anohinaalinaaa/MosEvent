from django.db import models as m
from django.contrib.auth.models import User
class Department(m.Model):
    name=m.CharField(max_length=100,unique=True)
class Profile(m.Model):
    user=m.OneToOneField(User,on_delete=m.CASCADE)
    role=m.CharField(max_length=30)
    department=m.ForeignKey(Department,null=True,on_delete=m.SET_NULL)
class Membership(m.Model):
    user=m.ForeignKey(User,on_delete=m.CASCADE)
    department=m.ForeignKey(Department,on_delete=m.PROTECT)
    valid_from=m.DateField()
    valid_to=m.DateField(null=True,blank=True)
class Event(m.Model):
    title=m.CharField(max_length=200)
    format=m.CharField(max_length=30)
    purpose=m.CharField(max_length=20,default='education')
    audience=m.CharField(max_length=20,default='internal')
    department=m.ForeignKey(Department,null=True,blank=True,on_delete=m.PROTECT)
    starts_at=m.DateTimeField()
    ends_at=m.DateTimeField()
    capacity=m.PositiveIntegerField()
    organizer=m.ForeignKey(User,on_delete=m.PROTECT)
    external_id=m.CharField(max_length=100,blank=True)
    status=m.CharField(max_length=20,default='published')
    class Meta:
        constraints=[m.CheckConstraint(condition=m.Q(ends_at__gt=m.F('starts_at')),name='event_dates'),m.CheckConstraint(condition=m.Q(capacity__gt=0),name='positive_capacity')]
class Registration(m.Model):
    event=m.ForeignKey(Event,on_delete=m.CASCADE)
    user=m.ForeignKey(User,on_delete=m.CASCADE)
    status=m.CharField(max_length=20,default='active')
    created_at=m.DateTimeField()
    cancelled_at=m.DateTimeField(null=True,blank=True)
    class Meta:
        constraints=[m.UniqueConstraint(fields=['event','user'],name='unique_registration')]
class Attendance(m.Model):
    registration=m.OneToOneField(Registration,on_delete=m.CASCADE)
    attended=m.BooleanField(null=True,default=None)
    duration_sec=m.PositiveIntegerField(null=True,default=None)
    source=m.CharField(max_length=20,default='manual')
class Session(m.Model):
    attendance=m.ForeignKey(Attendance,on_delete=m.CASCADE)
    external_key=m.CharField(max_length=120)
    joined_at=m.DateTimeField()
    left_at=m.DateTimeField()
    class Meta:
        constraints=[m.UniqueConstraint(fields=['attendance','external_key'],name='session_key'),m.CheckConstraint(condition=m.Q(left_at__gt=m.F('joined_at')),name='session_dates')]
class Slot(m.Model):
    specialist=m.ForeignKey(User,on_delete=m.PROTECT)
    starts_at=m.DateTimeField()
    ends_at=m.DateTimeField()
    class Meta:
        constraints=[m.CheckConstraint(condition=m.Q(ends_at__gt=m.F('starts_at')),name='slot_dates')]
class Booking(m.Model):
    slot=m.ForeignKey(Slot,on_delete=m.PROTECT)
    user=m.ForeignKey(User,on_delete=m.PROTECT)
    topic=m.CharField(max_length=200)
    purpose=m.CharField(max_length=20,default='education')
    status=m.CharField(max_length=20,default='booked')
    class Meta:
        constraints=[m.UniqueConstraint(fields=['slot'],condition=m.Q(status='booked'),name='unique_active_slot')]
class AuditLog(m.Model):
    actor=m.ForeignKey(User,on_delete=m.PROTECT)
    entity=m.CharField(max_length=100)
    action=m.CharField(max_length=100)
    created_at=m.DateTimeField(auto_now_add=True)
class SyncJob(m.Model):
    event=m.ForeignKey(Event,on_delete=m.CASCADE)
    status=m.CharField(max_length=20)
    attempts=m.PositiveIntegerField(default=1)
    error=m.TextField(blank=True)
    created_at=m.DateTimeField(auto_now_add=True)
