from datetime import date
import csv
from django.http import HttpResponse
from django.db import transaction,IntegrityError
from django.contrib.auth.models import User
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.db.models import Q
from rest_framework.decorators import api_view
from rest_framework.response import Response
from core.models import *
from core.services.access import visible_events,managed_events
from core.services.importer import import_statistics
from core.services.reports import make_report
def err(message='Нет доступа',status=403):return Response({'error':message},status=status)
def log(u,entity,action):AuditLog.objects.create(actor=u,entity=entity,action=action)
def dt(s):
    x=parse_datetime(s)
    if x is None or timezone.is_naive(x):raise ValueError()
    return x
@api_view(['GET','POST'])
def api(request,action):
    u=request.user
    if not hasattr(u,'profile'):return err()
    role=u.profile.role;d=request.data;events=visible_events(u);managed=managed_events(u)
    try:
        if request.method=='GET':
            if action=='me':return Response({'username':u.username,'role':role,'department':u.profile.department_id})
            if action=='events':
                q=events
                if request.GET.get('format'):q=q.filter(format=request.GET['format'])
                if request.GET.get('start'):q=q.filter(starts_at__date__gte=date.fromisoformat(request.GET['start']))
                if request.GET.get('end'):q=q.filter(starts_at__date__lte=date.fromisoformat(request.GET['end']))
                return Response(list(q.order_by('starts_at').values()))
            if action=='slots' and role=='employee':
                q=Slot.objects.filter(starts_at__gt=timezone.now()).exclude(booking__status='booked')
                q=q.filter(specialist__profile__department=u.profile.department)
                return Response(list(q.values('id','starts_at','ends_at','specialist__username')))
            if action=='schedule' and role=='specialist':
                return Response({'slots':list(Slot.objects.filter(specialist=u).values()),'bookings':list(Booking.objects.filter(slot__specialist=u).values('id','topic','status','slot__starts_at','slot__ends_at','user__username'))})
            if action=='history':
                return Response({'registrations':list(Registration.objects.filter(user=u).values('id','event__title','status','attendance__attended')),'bookings':list(Booking.objects.filter(user=u).values('id','slot__starts_at','topic','status'))})
            if action in ('reports','export') and role in ['manager','admin']:
                start=date.fromisoformat(request.GET.get('start','2026-12-01'));end=date.fromisoformat(request.GET.get('end','2026-12-31'))
                if start>end:raise ValueError()
                result=make_report(u,start,end)
                if action=='reports':return Response(result)
                response=HttpResponse(content_type='text/csv; charset=utf-8');response['Content-Disposition']='attachment; filename=report.csv';response.write('\ufeff');w=csv.writer(response,delimiter=';')
                for key,rows in result.items():
                    w.writerow([key])
                    if rows:
                        w.writerow(rows[0].keys())
                        for row in rows:w.writerow([str(x) if not isinstance(x,str) or not x.startswith(('=','+','-','@')) else "'"+x for x in row.values()])
                return response
            if action=='participants' and role in ['organizer','admin']:
                return Response(list(Registration.objects.filter(event__in=managed).values('id','event__title','user__username','status','attendance__attended')))
            if action=='users' and role=='admin':return Response(list(Profile.objects.values('user__username','role','department__name')))
            if action=='departments' and role=='admin':return Response(list(Department.objects.values()))
            if action=='audit' and role=='admin':return Response({'changes':list(AuditLog.objects.values('actor__username','entity','action','created_at').order_by('-id')[:100]),'sync':list(SyncJob.objects.values().order_by('-id')[:100])})
            return err()
        if action=='sync' and role in ['organizer','admin']:
            e=managed.get(pk=d['id']);job=import_statistics(e);log(u,f'event:{e.id}',f'sync:{job.status}')
            return Response({'status':job.status,'error':job.error},status=200 if job.status=='success' else 422)
        with transaction.atomic():
            if action=='register' and role in ['employee','guest']:
                e=events.select_for_update().get(pk=d['id'])
                if e.status!='published' or e.starts_at<=timezone.now():return err('Регистрация закрыта',409)
                q=Registration.objects.filter(event=e,status='active')
                if q.filter(user=u).exists() or q.count()>=e.capacity:return err('Нет мест или запись уже существует',409)
                r,_=Registration.objects.update_or_create(event=e,user=u,defaults={'status':'active','created_at':timezone.now(),'cancelled_at':None});log(u,f'registration:{r.pk}','register')
            elif action=='cancel' and role in ['employee','guest']:
                r=Registration.objects.select_for_update().get(pk=d['id'],user=u,status='active')
                if r.event.starts_at<=timezone.now():return err('Событие началось',409)
                r.status='cancelled';r.cancelled_at=timezone.now();r.save();log(u,f'registration:{r.pk}','cancel')
            elif action in ['book','reschedule'] and role=='employee':
                s=Slot.objects.select_for_update().get(pk=d['id'] if action=='book' else d['slot'],specialist__profile__department=u.profile.department,starts_at__gt=timezone.now())
                if Booking.objects.filter(slot=s,status='booked').exists():return err('Время занято',409)
                if action=='book':
                    topic=str(d['topic']).strip()
                    if not topic or len(topic)>200:raise ValueError()
                    b=Booking.objects.create(slot=s,user=u,topic=topic)
                else:
                    b=Booking.objects.select_for_update().get(pk=d['id'],user=u,status='booked',slot__starts_at__gt=timezone.now())
                    old=b.slot_id;b.slot=s;b.save();log(u,f'booking:{b.pk}',f'slot:{old}->{s.pk}')
                log(u,f'booking:{b.pk}',action)
            elif action=='cancel-book' and role=='employee':
                b=Booking.objects.get(pk=d['id'],user=u,status='booked',slot__starts_at__gt=timezone.now());b.status='cancelled';b.save();log(u,f'booking:{b.pk}','cancel')
            elif action=='create' and role in ['organizer','admin']:
                start,end,cap=dt(d['starts_at']),dt(d['ends_at']),int(d['capacity'])
                title=str(d['title']).strip()
                if end<=start or start<=timezone.now() or cap<=0 or not title or len(title)>200 or d['audience'] not in ['internal','external'] or d['format'] not in ['Вебинар','Мастер-класс','Совещание']:raise ValueError()
                e=Event.objects.create(title=title,format=d['format'],audience=d['audience'],starts_at=start,ends_at=end,capacity=cap,organizer=u,purpose='education' if d['format']!='Совещание' else 'other',department=u.profile.department if role=='organizer' and d['audience']=='internal' else None,external_id=str(d.get('external_id',''))[:100]);log(u,f'event:{e.pk}','create')
            elif action=='attendance' and role in ['organizer','admin']:
                r=Registration.objects.get(pk=d['id'],event__in=managed,status='active')
                if r.event.format=='Вебинар' or r.event.ends_at>timezone.now() or not isinstance(d['attended'],bool):return err('Ручная отметка только после очного события',409)
                Attendance.objects.update_or_create(registration=r,defaults={'attended':d['attended'],'source':'manual'});log(u,f'registration:{r.pk}','attendance')
            elif action=='create-slot' and role=='specialist':
                User.objects.select_for_update().get(pk=u.pk);start,end=dt(d['starts_at']),dt(d['ends_at'])
                if end<=start or start<=timezone.now() or Slot.objects.filter(specialist=u,starts_at__lt=end,ends_at__gt=start).exists():return err('Некорректный или занятый интервал',409)
                s=Slot.objects.create(specialist=u,starts_at=start,ends_at=end);log(u,f'slot:{s.pk}','create')
            elif action=='complete-book' and role=='specialist':
                b=Booking.objects.get(pk=d['id'],slot__specialist=u,slot__ends_at__lte=timezone.now(),status='booked')
                if d['status'] not in ['completed','missed']:raise ValueError()
                b.status=d['status'];b.save();log(u,f'booking:{b.pk}',b.status)
            else:return err()
        return Response({'ok':True})
    except (KeyError,TypeError,ValueError):return err('Некорректные данные',400)
    except (Event.DoesNotExist,Slot.DoesNotExist,Booking.DoesNotExist,Registration.DoesNotExist):return err('Объект не найден или недоступен',404)
    except IntegrityError:return err('Конфликт записи',409)
