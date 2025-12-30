from django.contrib import admin

from .models import Application, Tender, TenderDocument


@admin.register(Tender)
class TenderAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'publisher', 'status', 'deadline_at', 'created_at')
    list_filter = ('status',)
    search_fields = ('title', 'reference_no', 'publisher__username', 'publisher__email')


@admin.register(TenderDocument)
class TenderDocumentAdmin(admin.ModelAdmin):
    list_display = ('id', 'tender', 'uploaded_by', 'uploaded_at')


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('id', 'tender', 'applicant', 'submitted_at')
    search_fields = ('tender__title', 'applicant__username', 'applicant__email')

# Register your models here.
