from django.urls import path

from . import views


urlpatterns = [
    path('', views.home, name='home'),
    path('tenders/<int:tender_id>/', views.tender_detail, name='tender_detail'),
    path('tenders/<int:tender_id>/apply/', views.apply_to_tender, name='apply_to_tender'),

    # Publisher
    path('publisher/', views.publisher_dashboard, name='publisher_dashboard'),
    path('publisher/tenders/new/', views.tender_create, name='tender_create'),
    path('publisher/tenders/<int:tender_id>/edit/', views.tender_edit, name='tender_edit'),
    path('publisher/tenders/<int:tender_id>/applications/', views.tender_applications, name='tender_applications'),
    path('publisher/tenders/<int:tender_id>/applications/ai-rank/', views.tender_run_ai_ranking, name='tender_run_ai_ranking'),
    path('publisher/applications/<int:application_id>/<str:status>/', views.application_set_status, name='application_set_status'),
]


