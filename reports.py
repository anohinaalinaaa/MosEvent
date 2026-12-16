from datetime import datetime,time,timedelta
from django.db.models import Q,F
from django.utils import timezone
from core.models import Department,Membership,Registration,Booking,Event,Attendance
from .metrics import coverage,attendance_rate,presence
def make_report(user,start,end):
    role=user.profile.role
    departments=Department.objects.all() if role=='admin' else Department.objects.filter(pk=user.profile.department_id)
    start_dt=timezone.make_aware(datetime.combine(start,time.min))
    end_dt=timezone.make_aware(datetime.combine(end+timedelta(days=1),time.min))
    now=timezone.now()
    completed=Event.objects.filter(ends_at__lte=now,ends_at__gte=start_dt,ends_at__lt=end_dt).exclude(status='cancelled')
    rows=[]; detail=[]; rates=[]
    for dept in departments:
        ids=set(Membership.objects.filter(department=dept,valid_from__lte=start,user__profile__role='employee').filter(Q(valid_to__isnull=True)|Q(valid_to__gt=start)).values_list('user_id',flat=True))
        regs=Registration.objects.filter(event__in=completed,user_id__in=ids,created_at__lte=F('event__starts_at')).exclude(cancelled_at__lte=F('event__starts_at')).select_related('event','user','attendance')
        visited=set(); pending=False
        grouped={}
        for r in regs:
            a=getattr(r,'attendance',None)
            flag=a.attended if a else None
            if r.event.purpose=='education':
                if flag is True:visited.add(r.user_id)
                elif flag is None:pending=True
            grouped.setdefault(r.event_id,{'title':r.event.title,'flags':[]})['flags'].append(flag)
            if r.event.format=='Вебинар':
                dur=(r.event.ends_at-r.event.starts_at).total_seconds()
                detail.append({'department':dept.name,'user':r.user.username,'event':r.event.title,'seconds':a.duration_sec if a else None,'presence':presence(a.duration_sec,dur) if a and a.duration_sec is not None else None,'passed':a.duration_sec/dur>=0.8 if a and a.duration_sec is not None and dur>0 else None})
        bookings=Booking.objects.filter(user_id__in=ids,purpose='education',slot__ends_at__gte=start_dt,slot__ends_at__lt=end_dt,slot__ends_at__lte=now)
        visited.update(bookings.filter(status='completed').values_list('user_id',flat=True))
        pending=pending or bookings.filter(status='booked').exists()
        rows.append({'name':dept.name,'total':len(ids),'attended':len(visited),'coverage':coverage(ids,visited),'preliminary':pending})
        for g in grouped.values():rates.append({'department':dept.name,'event':g['title'],'registered':len(g['flags']),'visited':sum(x is True for x in g['flags']),'attendance':attendance_rate(g['flags'])})
    return {'coverage':rows,'attendance':rates,'presence':detail}
