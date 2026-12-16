from django.conf import settings
from django.db import migrations, models as m

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name='Department',
            fields=[
                ('id', m.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', m.CharField(max_length=100, unique=True)),
            ],
        ),
        migrations.CreateModel(
            name='Profile',
            fields=[
                ('id', m.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('user', m.OneToOneField(settings.AUTH_USER_MODEL, on_delete=m.CASCADE)),
                ('role', m.CharField(max_length=30)),
                ('department', m.ForeignKey('core.department', null=True, on_delete=m.SET_NULL)),
            ],
        ),
        migrations.CreateModel(
            name='Membership',
            fields=[
                ('id', m.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('user', m.ForeignKey(settings.AUTH_USER_MODEL, on_delete=m.CASCADE)),
                ('department', m.ForeignKey('core.department', on_delete=m.PROTECT)),
                ('valid_from', m.DateField()),
                ('valid_to', m.DateField(null=True, blank=True)),
            ],
        ),
        migrations.CreateModel(
            name='Event',
            fields=[
                ('id', m.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', m.CharField(max_length=200)),
                ('format', m.CharField(max_length=30)),
                ('purpose', m.CharField(max_length=20, default='education')),
                ('audience', m.CharField(max_length=20, default='internal')),
                ('department', m.ForeignKey('core.department', null=True, blank=True, on_delete=m.PROTECT)),
                ('starts_at', m.DateTimeField()),
                ('ends_at', m.DateTimeField()),
                ('capacity', m.PositiveIntegerField()),
                ('organizer', m.ForeignKey(settings.AUTH_USER_MODEL, on_delete=m.PROTECT)),
                ('external_id', m.CharField(max_length=100, blank=True)),
                ('status', m.CharField(max_length=20, default='published')),
            ],
            options={"constraints": [m.CheckConstraint(condition=m.Q(ends_at__gt=m.F('starts_at')), name='event_dates'), m.CheckConstraint(condition=m.Q(capacity__gt=0), name='positive_capacity')]},
        ),
        migrations.CreateModel(
            name='Registration',
            fields=[
                ('id', m.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('event', m.ForeignKey('core.event', on_delete=m.CASCADE)),
                ('user', m.ForeignKey(settings.AUTH_USER_MODEL, on_delete=m.CASCADE)),
                ('status', m.CharField(max_length=20, default='active')),
                ('created_at', m.DateTimeField()),
                ('cancelled_at', m.DateTimeField(null=True, blank=True)),
            ],
            options={"constraints": [m.UniqueConstraint(fields=['event', 'user'], name='unique_registration')]},
        ),
        migrations.CreateModel(
            name='Attendance',
            fields=[
                ('id', m.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('registration', m.OneToOneField('core.registration', on_delete=m.CASCADE)),
                ('attended', m.BooleanField(null=True, default=None)),
                ('duration_sec', m.PositiveIntegerField(null=True, default=None)),
                ('source', m.CharField(max_length=20, default='manual')),
            ],
        ),
        migrations.CreateModel(
            name='Session',
            fields=[
                ('id', m.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('attendance', m.ForeignKey('core.attendance', on_delete=m.CASCADE)),
                ('external_key', m.CharField(max_length=120)),
                ('joined_at', m.DateTimeField()),
                ('left_at', m.DateTimeField()),
            ],
            options={"constraints": [m.UniqueConstraint(fields=['attendance', 'external_key'], name='session_key'), m.CheckConstraint(condition=m.Q(left_at__gt=m.F('joined_at')), name='session_dates')]},
        ),
        migrations.CreateModel(
            name='Slot',
            fields=[
                ('id', m.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('specialist', m.ForeignKey(settings.AUTH_USER_MODEL, on_delete=m.PROTECT)),
                ('starts_at', m.DateTimeField()),
                ('ends_at', m.DateTimeField()),
            ],
            options={"constraints": [m.CheckConstraint(condition=m.Q(ends_at__gt=m.F('starts_at')), name='slot_dates')]},
        ),
        migrations.CreateModel(
            name='Booking',
            fields=[
                ('id', m.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('slot', m.ForeignKey('core.slot', on_delete=m.PROTECT)),
                ('user', m.ForeignKey(settings.AUTH_USER_MODEL, on_delete=m.PROTECT)),
                ('topic', m.CharField(max_length=200)),
                ('purpose', m.CharField(max_length=20, default='education')),
                ('status', m.CharField(max_length=20, default='booked')),
            ],
            options={"constraints": [m.UniqueConstraint(fields=['slot'], condition=m.Q(status='booked'), name='unique_active_slot')]},
        ),
        migrations.CreateModel(
            name='AuditLog',
            fields=[
                ('id', m.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('actor', m.ForeignKey(settings.AUTH_USER_MODEL, on_delete=m.PROTECT)),
                ('entity', m.CharField(max_length=100)),
                ('action', m.CharField(max_length=100)),
                ('created_at', m.DateTimeField(auto_now_add=True)),
            ],
        ),
        migrations.CreateModel(
            name='SyncJob',
            fields=[
                ('id', m.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('event', m.ForeignKey('core.event', on_delete=m.CASCADE)),
                ('status', m.CharField(max_length=20)),
                ('attempts', m.PositiveIntegerField(default=1)),
                ('error', m.TextField(blank=True)),
                ('created_at', m.DateTimeField(auto_now_add=True)),
            ],
        ),
    ]
