from django.db.models import Q
from core.models import Event
def visible_events(user):
    p=user.profile
    q=Event.objects.all()
    if p.role=='admin': return q
    if p.role=='organizer': return q.filter(organizer=user)
    if p.role=='guest': return q.filter(audience='external',status='published')
    if p.role=='manager': return q.filter(Q(department=p.department)|Q(department__isnull=True)) if p.department_id else q.none()
    return q.filter(Q(audience='external')|Q(department__isnull=True)|Q(department=p.department),status='published')
def managed_events(user):
    return Event.objects.all() if user.profile.role=='admin' else Event.objects.filter(organizer=user) if user.profile.role=='organizer' else Event.objects.none()
