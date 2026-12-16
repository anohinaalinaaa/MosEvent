from django.db import transaction
from django.utils import timezone
from core.models import Event, Registration, Attendance, Session, SyncJob
from .metrics import normalize, attended

from .adapter import MockWebinarAdapter

def import_statistics(event, adapter=None):
    job=SyncJob.objects.create(event=event,status='running')
    try:
        if event.format!='Вебинар' or event.ends_at>timezone.now() or not event.external_id:
            raise ValueError('Требуется завершённый вебинар с внешним ID')
        payload=(adapter or MockWebinarAdapter()).fetch(event.external_id)
        if payload.get('event_id')!=event.external_id: raise ValueError('Несовпадение ID')
        normalized=normalize(payload,event.starts_at,event.ends_at)
        with transaction.atomic():
            event=Event.objects.select_for_update().get(pk=event.pk)
            regs=list(Registration.objects.filter(event=event,created_at__lte=event.starts_at).exclude(cancelled_at__lte=event.starts_at).select_related('user'))
            known={r.user.username:r for r in regs}
            if set(normalized)-set(known): raise ValueError('Не удалось сопоставить участника')
            for username,reg in known.items():
                row=normalized.get(username,{'seconds':0,'sessions':[]})
                sec=int(row['seconds'])
                a,_=Attendance.objects.update_or_create(registration=reg,defaults={'duration_sec':sec,'attended':attended(sec,(event.ends_at-event.starts_at).total_seconds()),'source':'mock'})
                a.session_set.all().delete()
                Session.objects.bulk_create([Session(attendance=a,external_key=k,joined_at=x,left_at=y) for k,x,y in row['sessions']])
            job.status='success';job.save(update_fields=['status'])
        return job
    except Exception as exc:
        job.status='error';job.error=str(exc)[:500];job.save(update_fields=['status','error'])
        return job
