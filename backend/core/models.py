from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
	ROLE_ADMIN = 'admin'
	ROLE_STUDENT = 'student'
	ROLE_CHOICES = (
		(ROLE_ADMIN, 'Admin'),
		(ROLE_STUDENT, 'Student'),
	)

	user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
	role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_STUDENT)

	def __str__(self):
		return f"{self.user.email or self.user.username} ({self.role})"


class Exam(models.Model):
	STATUS_UPCOMING = 'upcoming'
	STATUS_ACTIVE = 'active'
	STATUS_COMPLETED = 'completed'
	STATUS_CANCELLED = 'cancelled'
	STATUS_CHOICES = (
		(STATUS_UPCOMING, 'Upcoming'),
		(STATUS_ACTIVE, 'Active'),
		(STATUS_COMPLETED, 'Completed'),
		(STATUS_CANCELLED, 'Cancelled'),
	)

	title = models.CharField(max_length=255)
	subject = models.CharField(max_length=255, blank=True, default='General')
	duration = models.IntegerField(default=5400)  # in seconds
	scheduled_at = models.DateTimeField(null=True, blank=True)
	difficulty = models.CharField(max_length=30, blank=True, default='Medium')
	status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_UPCOMING)
	fullscreen = models.BooleanField(default=True)
	webcam = models.BooleanField(default=True)
	anti_cheat = models.BooleanField(default=True)
	created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='created_exams')
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	@property
	def total_questions(self):
		return self.questions.count()

	def __str__(self):
		return self.title


class Question(models.Model):
	TYPE_MCQ = 'mcq'
	TYPE_TEXT = 'text'
	TYPE_CODE = 'code'
	TYPE_CHOICES = (
		(TYPE_MCQ, 'MCQ'),
		(TYPE_TEXT, 'Text'),
		(TYPE_CODE, 'Code'),
	)

	exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='questions')
	type = models.CharField(max_length=20, choices=TYPE_CHOICES, default=TYPE_MCQ)
	text = models.TextField()
	options = models.JSONField(default=list, blank=True)
	correct_answer = models.TextField(blank=True, default='')
	marks = models.IntegerField(default=1)
	order = models.IntegerField(default=0)

	class Meta:
		ordering = ['order', 'id']


class Submission(models.Model):
	STATUS_STARTED = 'started'
	STATUS_SUBMITTED = 'submitted'
	STATUS_CHOICES = (
		(STATUS_STARTED, 'Started'),
		(STATUS_SUBMITTED, 'Submitted'),
	)

	exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='submissions')
	student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='submissions')
	status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_STARTED)
	answers = models.JSONField(default=dict, blank=True)
	score = models.FloatField(default=0)
	total_marks = models.FloatField(default=0)
	suspicious_count = models.IntegerField(default=0)
	started_at = models.DateTimeField(auto_now_add=True)
	submitted_at = models.DateTimeField(null=True, blank=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		unique_together = ('exam', 'student')


class Alert(models.Model):
	ALERT_WARNING = 'warning'
	ALERT_DANGER = 'danger'
	ALERT_INFO = 'info'
	ALERT_CHOICES = (
		(ALERT_WARNING, 'Warning'),
		(ALERT_DANGER, 'Danger'),
		(ALERT_INFO, 'Info'),
	)

	exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='alerts')
	student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='alerts')
	submission = models.ForeignKey(Submission, null=True, blank=True, on_delete=models.CASCADE, related_name='alerts')
	type = models.CharField(max_length=20, choices=ALERT_CHOICES, default=ALERT_WARNING)
	message = models.TextField()
	timestamp = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ['-timestamp']

# Create your models here.
