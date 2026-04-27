from django.contrib.auth.models import User
from rest_framework import serializers

from .models import Alert, Exam, Question, Submission, UserProfile


class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = [
            'id',
            'type',
            'text',
            'options',
            'marks',
            'order',
            'correct_answer',
        ]
        extra_kwargs = {'correct_answer': {'write_only': True, 'required': False}}


class ExamSerializer(serializers.ModelSerializer):
    scheduledAt = serializers.DateTimeField(source='scheduled_at', required=False, allow_null=True)
    totalQuestions = serializers.IntegerField(source='total_questions', read_only=True)
    questions = QuestionSerializer(many=True, required=False)

    class Meta:
        model = Exam
        fields = [
            'id',
            'title',
            'subject',
            'duration',
            'scheduledAt',
            'status',
            'difficulty',
            'fullscreen',
            'webcam',
            'anti_cheat',
            'totalQuestions',
            'questions',
        ]

    def create(self, validated_data):
        questions_data = validated_data.pop('questions', [])
        exam = Exam.objects.create(**validated_data)
        for index, question_data in enumerate(questions_data):
            question_data.setdefault('order', index + 1)
            Question.objects.create(exam=exam, **question_data)
        return exam

    def update(self, instance, validated_data):
        questions_data = validated_data.pop('questions', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if questions_data is not None:
            instance.questions.all().delete()
            for index, question_data in enumerate(questions_data):
                question_data.setdefault('order', index + 1)
                Question.objects.create(exam=instance, **question_data)

        return instance


class UserSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    role = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'name', 'email', 'role']

    def get_name(self, obj):
        return (obj.get_full_name() or obj.first_name or obj.username).strip()

    def get_role(self, obj):
        profile, _ = UserProfile.objects.get_or_create(user=obj)
        return profile.role


class AlertSerializer(serializers.ModelSerializer):
    examId = serializers.IntegerField(source='exam.id', read_only=True)
    examTitle = serializers.CharField(source='exam.title', read_only=True)
    studentId = serializers.IntegerField(source='student.id', read_only=True)
    studentName = serializers.SerializerMethodField()

    class Meta:
        model = Alert
        fields = ['id', 'type', 'message', 'timestamp', 'examId', 'examTitle', 'studentId', 'studentName']

    def get_studentName(self, obj):
        return (obj.student.get_full_name() or obj.student.first_name or obj.student.username).strip()


class SubmissionSerializer(serializers.ModelSerializer):
    student = serializers.IntegerField(source='student.id', read_only=True)
    studentName = serializers.SerializerMethodField()
    examTitle = serializers.CharField(source='exam.title', read_only=True)
    total = serializers.FloatField(source='total_marks', read_only=True)
    suspicious = serializers.IntegerField(source='suspicious_count', read_only=True)
    date = serializers.DateTimeField(source='submitted_at', read_only=True)
    status = serializers.SerializerMethodField()

    class Meta:
        model = Submission
        fields = [
            'id',
            'exam',
            'student',
            'studentName',
            'examTitle',
            'score',
            'total',
            'suspicious',
            'date',
            'status',
            'answers',
        ]

    def get_status(self, obj):
        return 'passed' if obj.total_marks and obj.score >= (0.6 * obj.total_marks) else 'failed'

    def get_studentName(self, obj):
        return (obj.student.get_full_name() or obj.student.first_name or obj.student.username).strip()
