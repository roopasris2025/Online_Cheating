from django.contrib import admin

from .models import Alert, Exam, Question, Submission, UserProfile

admin.site.register(UserProfile)
admin.site.register(Exam)
admin.site.register(Question)
admin.site.register(Submission)
admin.site.register(Alert)
