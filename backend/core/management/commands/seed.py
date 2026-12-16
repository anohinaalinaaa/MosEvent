from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta,datetime,date
from core.models import *
class Command(BaseCommand):
    def handle(self,*args,**kwargs):
        ds=[Department.objects.get_or_create(name=n)[0] for n in ['Арбатская','Бауманская','Полежаевская','Молодёжная']]
        for name,role,idx in [('employee','employee',0),('employee2','employee',0),('employee3','employee',1),('employee4','employee',2),('employee5','employee',3),('guest','guest',None),('organizer','organizer',0),('specialist','specialist',0),('manager','manager',0),('manager2','manager',1),('admin','admin',None)]:
            u,new=User.objects.get_or_create(username=name)
            if new: u.set_password('Demo2026!');u.save()
            dep=ds[idx] if idx is not None else None
            Profile.objects.get_or_create(user=u,defaults={'role':role,'department':dep})
            if role=='employee': Membership.objects.get_or_create(user=u,department=dep,valid_from=date(2026,1,1))
        org=User.objects.get(username='organizer')
        now=timezone.now()
        for i,title in enumerate(['Сезонный ассортимент цветов','Мастер-класс по флористике','Стандарты обслуживания']):
            Event.objects.get_or_create(title=title,defaults=dict(format='Вебинар' if i!=1 else 'Мастер-класс',audience='external' if i==1 else 'internal',starts_at=now+timedelta(days=i+1),ends_at=now+timedelta(days=i+1,hours=1),capacity=20,organizer=org))
        e,_=Event.objects.get_or_create(external_id='demo-webinar',defaults=dict(title='Демо-вебинар: стандарты флористики',format='Вебинар',starts_at=datetime.fromisoformat('2026-12-10T09:00:00+00:00'),ends_at=datetime.fromisoformat('2026-12-10T10:00:00+00:00'),capacity=20,organizer=org))
        for name in ['employee','employee2','employee3','employee4']:
            Registration.objects.get_or_create(event=e,user=User.objects.get(username=name),defaults={'created_at':e.starts_at-timedelta(days=1)})
        if not Slot.objects.exists():
            for i in range(5):
                s=now+timedelta(days=1,hours=i);Slot.objects.create(specialist=User.objects.get(username='specialist'),starts_at=s,ends_at=s+timedelta(minutes=30))
