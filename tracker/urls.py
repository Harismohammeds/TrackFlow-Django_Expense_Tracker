from django.contrib.auth import views as auth
from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('register/', views.register, name='register'),
    path('login/', auth.LoginView.as_view(redirect_authenticated_user=True), name='login'),
    path('logout/', auth.LogoutView.as_view(), name='logout'),
    path('expenses/', views.expense_list, name='expenses'),
    path('expenses/add/', views.expense_save, name='expense_add'),
    path('expenses/<int:pk>/edit/', views.expense_save, name='expense_edit'),
    path('expenses/<int:pk>/delete/', views.expense_delete, name='expense_delete'),
    path('income/', views.income, name='income'),
    path('income/<int:pk>/delete/', views.income_delete, name='income_delete'),
    path('export/csv/', views.export_csv, name='export_csv'),
    path('categories/', views.categories, name='categories'),
    path('categories/<int:pk>/delete/', views.category_delete, name='category_delete'),
]
