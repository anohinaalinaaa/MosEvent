import os
SECRET_KEY='local-demo-not-for-production'
DEBUG=False
ALLOWED_HOSTS=['*']
ROOT_URLCONF='config.urls'
INSTALLED_APPS=['django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','rest_framework','rest_framework.authtoken','core']
MIDDLEWARE=['django.middleware.security.SecurityMiddleware','django.contrib.sessions.middleware.SessionMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware']
DATABASES={'default':{'ENGINE':'django.db.backends.postgresql','NAME':'mosevent','USER':'mosevent','PASSWORD':'local-demo-only','HOST':os.getenv('DB_HOST','localhost')}}
DEFAULT_AUTO_FIELD='django.db.models.BigAutoField'
USE_TZ=True
REST_FRAMEWORK={'DEFAULT_AUTHENTICATION_CLASSES':['rest_framework.authentication.TokenAuthentication'],'DEFAULT_PERMISSION_CLASSES':['rest_framework.permissions.IsAuthenticated']}
TIME_ZONE='Europe/Moscow'
if os.environ.get('TEST_SQLITE')=='1':
    DATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':':memory:'}}
ALLOWED_HOSTS=['localhost','127.0.0.1','backend','testserver']
SECRET_KEY=os.environ.get('DJANGO_SECRET_KEY','local-demo-not-for-production')
