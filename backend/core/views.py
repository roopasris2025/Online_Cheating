from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Alert, Exam, Submission, UserProfile
from .serializers import AlertSerializer, ExamSerializer, SubmissionSerializer, UserSerializer


def issue_tokens(user):
	refresh = RefreshToken.for_user(user)
	return {
		'token': str(refresh.access_token),
		'access': str(refresh.access_token),
		'refresh': str(refresh),
	}


def user_payload(user):
	return UserSerializer(user).data


def is_admin(user):
	# Return False for anonymous or unauthenticated users to avoid
	# passing AnonymousUser into ORM calls (which expect a User id).
	if not getattr(user, 'is_authenticated', False):
		return False

	profile, _ = UserProfile.objects.get_or_create(user=user)
	return profile.role == UserProfile.ROLE_ADMIN


def can_take_exam(exam):
	return exam.status == Exam.STATUS_ACTIVE


class RegisterView(APIView):
	permission_classes = [AllowAny]

	def post(self, request):
		name = (request.data.get('name') or '').strip()
		email = (request.data.get('email') or '').strip().lower()
		password = request.data.get('password') or ''
		role = request.data.get('role') or UserProfile.ROLE_STUDENT

		if not name or not email or not password:
			return Response({'detail': 'Name, email and password are required.'}, status=status.HTTP_400_BAD_REQUEST)
		if role not in [UserProfile.ROLE_ADMIN, UserProfile.ROLE_STUDENT]:
			return Response({'detail': 'Invalid role.'}, status=status.HTTP_400_BAD_REQUEST)
		if User.objects.filter(email__iexact=email).exists():
			return Response({'detail': 'Email already registered.'}, status=status.HTTP_400_BAD_REQUEST)

		user = User.objects.create_user(
			username=email,
			email=email,
			password=password,
			first_name=name,
		)
		profile, _ = UserProfile.objects.get_or_create(user=user)
		profile.role = role
		profile.save()

		return Response({
			'user': user_payload(user),
			**issue_tokens(user),
		}, status=status.HTTP_201_CREATED)


class LoginView(APIView):
	permission_classes = [AllowAny]

	def post(self, request):
		email = (request.data.get('email') or '').strip().lower()
		password = request.data.get('password') or ''
		role = request.data.get('role')

		try:
			user = User.objects.get(email__iexact=email)
		except User.DoesNotExist:
			return Response({'detail': 'Invalid credentials.'}, status=status.HTTP_401_UNAUTHORIZED)

		if not user.check_password(password):
			return Response({'detail': 'Invalid credentials.'}, status=status.HTTP_401_UNAUTHORIZED)

		profile, _ = UserProfile.objects.get_or_create(user=user)
		if role and role != profile.role:
			return Response({'detail': 'Role mismatch.'}, status=status.HTTP_401_UNAUTHORIZED)

		return Response({
			'user': user_payload(user),
			**issue_tokens(user),
		})


class LogoutView(APIView):
	def post(self, request):
		return Response({'detail': 'Logged out successfully.'})


class MeView(APIView):
	def get(self, request):
		return Response(user_payload(request.user))


class RefreshView(APIView):
	def post(self, request):
		return Response(issue_tokens(request.user))


class ExamsListCreateView(APIView):
	def get(self, request):
		exams = Exam.objects.all().order_by('-scheduled_at', '-id')
		return Response(ExamSerializer(exams, many=True).data)

	def post(self, request):
		if not is_admin(request.user):
			return Response({'detail': 'Admin access required.'}, status=status.HTTP_403_FORBIDDEN)

		payload = request.data.copy()
		serializer = ExamSerializer(data=payload)
		serializer.is_valid(raise_exception=True)
		exam = serializer.save(created_by=request.user)
		return Response(ExamSerializer(exam).data, status=status.HTTP_201_CREATED)


class ExamDetailView(APIView):
	def get_object(self, exam_id):
		return Exam.objects.get(id=exam_id)

	def get(self, request, exam_id):
		exam = self.get_object(exam_id)
		return Response(ExamSerializer(exam).data)

	def put(self, request, exam_id):
		if not is_admin(request.user):
			return Response({'detail': 'Admin access required.'}, status=status.HTTP_403_FORBIDDEN)
		exam = self.get_object(exam_id)
		serializer = ExamSerializer(exam, data=request.data, partial=True)
		serializer.is_valid(raise_exception=True)
		serializer.save()
		return Response(serializer.data)

	def delete(self, request, exam_id):
		if not is_admin(request.user):
			return Response({'detail': 'Admin access required.'}, status=status.HTTP_403_FORBIDDEN)
		exam = self.get_object(exam_id)
		exam.delete()
		return Response(status=status.HTTP_204_NO_CONTENT)


class ExamsAvailableView(APIView):
	def get(self, request):
		exams = Exam.objects.filter(status__in=[Exam.STATUS_UPCOMING, Exam.STATUS_ACTIVE]).order_by('scheduled_at', '-id')
		return Response(ExamSerializer(exams, many=True).data)


class ExamsMyView(APIView):
	def get(self, request):
		submissions = Submission.objects.filter(student=request.user).select_related('exam').order_by('-updated_at')
		return Response(SubmissionSerializer(submissions, many=True).data)


class ExamSubmitView(APIView):
	def post(self, request, exam_id):
		exam = Exam.objects.get(id=exam_id)
		if not can_take_exam(exam):
			return Response({'detail': 'Exam is not currently active.'}, status=status.HTTP_400_BAD_REQUEST)

		answers = request.data.get('answers') or {}
		submission, _ = Submission.objects.get_or_create(exam=exam, student=request.user)

		if submission.status == Submission.STATUS_SUBMITTED:
			return Response({'detail': 'Exam has already been submitted.'}, status=status.HTTP_400_BAD_REQUEST)

		submission.answers = answers
		submission.status = Submission.STATUS_SUBMITTED
		submission.submitted_at = timezone.now()

		total_marks = 0
		score = 0
		for question in exam.questions.all():
			total_marks += question.marks
			if question.type == 'mcq':
				selected = answers.get(str(question.id), answers.get(question.id))
				if selected and selected == question.correct_answer:
					score += question.marks

		submission.total_marks = total_marks
		submission.score = score
		submission.save()

		return Response({
			'examId': exam.id,
			'examTitle': exam.title,
			'score': score,
			'total': total_marks,
			'suspicious': submission.suspicious_count,
			'status': 'passed' if total_marks and score >= (0.6 * total_marks) else 'failed',
		})


class ExamProgressView(APIView):
	def post(self, request, exam_id):
		exam = Exam.objects.get(id=exam_id)
		if not can_take_exam(exam):
			return Response({'detail': 'Progress can only be saved while the exam is active.'}, status=status.HTTP_400_BAD_REQUEST)

		submission, _ = Submission.objects.get_or_create(exam=exam, student=request.user)
		incoming = request.data.get('answers') or {}
		merged = {**submission.answers, **incoming}
		submission.answers = merged
		submission.status = Submission.STATUS_STARTED
		submission.save()
		return Response({'detail': 'Progress saved.', 'answers': submission.answers})


class ExamAlertView(APIView):
	def post(self, request, exam_id):
		exam = Exam.objects.get(id=exam_id)
		submission, _ = Submission.objects.get_or_create(exam=exam, student=request.user)
		alert = Alert.objects.create(
			exam=exam,
			student=request.user,
			submission=submission,
			type=request.data.get('type', Alert.ALERT_WARNING),
			message=request.data.get('message', 'Suspicious activity detected'),
		)
		submission.suspicious_count += 1
		submission.save(update_fields=['suspicious_count'])
		return Response(AlertSerializer(alert).data, status=status.HTTP_201_CREATED)


class ExamResultView(APIView):
	def get(self, request, exam_id):
		exam = Exam.objects.get(id=exam_id)
		submission = Submission.objects.filter(
			exam=exam,
			student=request.user,
			status=Submission.STATUS_SUBMITTED,
		).first()
		if not submission:
			return Response({'detail': 'No result found.'}, status=status.HTTP_404_NOT_FOUND)
		alerts = Alert.objects.filter(exam=exam, student=request.user)
		return Response({
			'id': submission.id,
			'examId': exam.id,
			'examTitle': exam.title,
			'score': submission.score,
			'total': submission.total_marks,
			'suspicious': submission.suspicious_count,
			'status': 'passed' if submission.total_marks and submission.score >= (0.6 * submission.total_marks) else 'failed',
			'date': submission.submitted_at,
			'alerts': AlertSerializer(alerts, many=True).data,
		})


class AlertsListView(APIView):
	def get(self, request):
		# Only admins can view all alerts
		if not is_admin(request.user):
			return Response({'detail': 'Admin access required.'}, status=status.HTTP_403_FORBIDDEN)
		
		# Get query parameters for pagination and filtering
		limit = int(request.query_params.get('limit', 100))
		exam_id = request.query_params.get('exam_id')
		student_id = request.query_params.get('student_id')
		
		# Build query
		query = Alert.objects.select_related('exam', 'student').order_by('-timestamp')
		
		if exam_id:
			query = query.filter(exam_id=exam_id)
		if student_id:
			query = query.filter(student_id=student_id)
		
		alerts = query[:limit]
		return Response(AlertSerializer(alerts, many=True).data)


class UsersListView(APIView):
	def get(self, request):
		if not is_admin(request.user):
			return Response({'detail': 'Admin access required.'}, status=status.HTTP_403_FORBIDDEN)
		users = User.objects.all().order_by('id')
		return Response(UserSerializer(users, many=True).data)


class UserDetailView(APIView):
	def get_user(self, user_id):
		return User.objects.get(id=user_id)

	def get(self, request, user_id):
		user = self.get_user(user_id)
		if not is_admin(request.user) and request.user.id != user.id:
			return Response({'detail': 'Forbidden.'}, status=status.HTTP_403_FORBIDDEN)
		return Response(UserSerializer(user).data)

	def put(self, request, user_id):
		user = self.get_user(user_id)
		if not is_admin(request.user) and request.user.id != user.id:
			return Response({'detail': 'Forbidden.'}, status=status.HTTP_403_FORBIDDEN)

		name = request.data.get('name')
		email = request.data.get('email')
		role = request.data.get('role')

		if name is not None:
			user.first_name = name.strip()
		if email is not None:
			user.email = email.strip().lower()
			user.username = user.email
		user.save()

		if role is not None and is_admin(request.user):
			profile, _ = UserProfile.objects.get_or_create(user=user)
			if role in [UserProfile.ROLE_ADMIN, UserProfile.ROLE_STUDENT]:
				profile.role = role
				profile.save()

		return Response(UserSerializer(user).data)

	def delete(self, request, user_id):
		if not is_admin(request.user):
			return Response({'detail': 'Admin access required.'}, status=status.HTTP_403_FORBIDDEN)
		user = self.get_user(user_id)
		user.delete()
		return Response(status=status.HTTP_204_NO_CONTENT)


class UserProfileView(APIView):
	def get(self, request):
		return Response(UserSerializer(request.user).data)

	def put(self, request):
		name = request.data.get('name')
		email = request.data.get('email')
		password = request.data.get('newPassword') or request.data.get('password')

		if name is not None:
			request.user.first_name = name.strip()
		if email is not None:
			request.user.email = email.strip().lower()
			request.user.username = request.user.email
		if password:
			request.user.set_password(password)
		request.user.save()
		return Response(UserSerializer(request.user).data)


class UsersStudentsView(APIView):
	def get(self, request):
		if not is_admin(request.user):
			return Response({'detail': 'Admin access required.'}, status=status.HTTP_403_FORBIDDEN)
		users = User.objects.filter(profile__role=UserProfile.ROLE_STUDENT).order_by('id')
		return Response(UserSerializer(users, many=True).data)


class UsersResultsView(APIView):
	def get(self, request):
		if is_admin(request.user):
			submissions = Submission.objects.select_related('exam', 'student').order_by('-updated_at')
		else:
			submissions = Submission.objects.filter(student=request.user).select_related('exam').order_by('-updated_at')
		return Response(SubmissionSerializer(submissions, many=True).data)
