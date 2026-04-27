from django.urls import path

from .views import (
    AlertsListView,
    ExamAlertView,
    ExamDetailView,
    ExamProgressView,
    ExamResultView,
    ExamsAvailableView,
    ExamsListCreateView,
    ExamsMyView,
    ExamSubmitView,
    LoginView,
    LogoutView,
    MeView,
    RefreshView,
    RegisterView,
    UserDetailView,
    UserProfileView,
    UsersListView,
    UsersResultsView,
    UsersStudentsView,
)

urlpatterns = [
    path('auth/login', LoginView.as_view()),
    path('auth/register', RegisterView.as_view()),
    path('auth/logout', LogoutView.as_view()),
    path('auth/me', MeView.as_view()),
    path('auth/refresh', RefreshView.as_view()),

    path('exams', ExamsListCreateView.as_view()),
    path('exams/available', ExamsAvailableView.as_view()),
    path('exams/my', ExamsMyView.as_view()),
    path('exams/<int:exam_id>', ExamDetailView.as_view()),
    path('exams/<int:exam_id>/submit', ExamSubmitView.as_view()),
    path('exams/<int:exam_id>/progress', ExamProgressView.as_view()),
    path('exams/<int:exam_id>/alert', ExamAlertView.as_view()),
    path('exams/<int:exam_id>/result', ExamResultView.as_view()),

    path('alerts', AlertsListView.as_view()),

    path('users', UsersListView.as_view()),
    path('users/profile', UserProfileView.as_view()),
    path('users/students', UsersStudentsView.as_view()),
    path('users/results', UsersResultsView.as_view()),
    path('users/<int:user_id>', UserDetailView.as_view()),
]
