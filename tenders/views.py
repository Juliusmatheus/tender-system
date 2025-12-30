from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.db.models import Count
from django.utils import timezone

from accounts.decorators import role_required
from ntop.logging import audit_log

from .forms import ApplicationForm, TenderForm
from .models import Application
from .models import Tender
from .models import TenderDocument
from .recommendation import rank_applications, recommend_tenders_for_profile


def home(request):
    # MVP auto-close check (simple, not a background job yet)
    Tender.objects.filter(status=Tender.Status.OPEN, deadline_at__lte=timezone.now()).update(status=Tender.Status.CLOSED)

    tenders = (
        Tender.objects
        .exclude(status=Tender.Status.DRAFT)
        .order_by('deadline_at')
        .select_related('publisher')
    )

    recommended = []
    if request.user.is_authenticated and getattr(request.user, "role", None) == "APPLICANT":
        profile = (getattr(request.user, "services_profile", "") or "").strip()
        if profile:
            # Prefer open tenders, but include all published
            candidates = tenders
            recommended = recommend_tenders_for_profile(profile, candidates, limit=8)

    return render(request, 'tenders/home.html', {'tenders': tenders, 'recommended': recommended})


def tender_detail(request, tender_id: int):
    tender = get_object_or_404(Tender.objects.select_related('publisher'), pk=tender_id)
    already_applied = False
    if request.user.is_authenticated:
        already_applied = Application.objects.filter(tender=tender, applicant=request.user).exists()
    documents = tender.documents.all().order_by('-uploaded_at')
    return render(
        request,
        'tenders/tender_detail.html',
        {'tender': tender, 'already_applied': already_applied, 'documents': documents},
    )


@login_required
@role_required('PUBLISHER')
def publisher_dashboard(request):
    tenders = (
        Tender.objects
        .filter(publisher=request.user)
        .annotate(applications_count=Count('applications'))
        .order_by('-created_at')
    )
    return render(request, 'tenders/publisher_dashboard.html', {'tenders': tenders})


@login_required
@role_required('PUBLISHER')
def tender_create(request):
    if request.method == 'POST':
        form = TenderForm(request.POST)
        if form.is_valid():
            tender = form.save(commit=False)
            tender.publisher = request.user
            tender.save()
            # Optional: upload tender documents (multiple)
            for f in request.FILES.getlist('tender_documents'):
                TenderDocument.objects.create(tender=tender, uploaded_by=request.user, file=f)
            if request.FILES.getlist('tender_documents'):
                audit_log("tender.documents_uploaded", request.user.id, {"tender_id": tender.id, "count": len(request.FILES.getlist('tender_documents'))})
            audit_log("tender.created", request.user.id, {"tender_id": tender.id, "status": tender.status})
            messages.success(request, 'Tender created.')
            return redirect('publisher_dashboard')
        else:
            messages.error(request, "Tender not saved. Please fix the errors and try again.")
    else:
        form = TenderForm()
    return render(request, 'tenders/tender_form.html', {'form': form, 'mode': 'create', 'documents': []})


@login_required
@role_required('PUBLISHER')
def tender_edit(request, tender_id: int):
    tender = get_object_or_404(Tender, pk=tender_id, publisher=request.user)
    if request.method == 'POST':
        form = TenderForm(request.POST, instance=tender)
        if form.is_valid():
            form.save()
            # Optional: upload tender documents (multiple)
            uploaded = request.FILES.getlist('tender_documents')
            for f in uploaded:
                TenderDocument.objects.create(tender=tender, uploaded_by=request.user, file=f)
            if uploaded:
                audit_log("tender.documents_uploaded", request.user.id, {"tender_id": tender.id, "count": len(uploaded)})
            audit_log("tender.updated", request.user.id, {"tender_id": tender.id})
            messages.success(request, 'Tender updated.')
            return redirect('publisher_dashboard')
    else:
        form = TenderForm(instance=tender)
    documents = tender.documents.all().order_by('-uploaded_at')
    return render(request, 'tenders/tender_form.html', {'form': form, 'mode': 'edit', 'tender': tender, 'documents': documents})


@login_required
@role_required('APPLICANT')
def apply_to_tender(request, tender_id: int):
    tender = get_object_or_404(Tender, pk=tender_id)

    # Eligibility check
    tender.close_if_expired()
    if tender.status != Tender.Status.OPEN:
        return HttpResponseForbidden("This tender is not open for applications.")
    if tender.deadline_at <= timezone.now():
        return HttpResponseForbidden("Deadline has passed.")
    if Application.objects.filter(tender=tender, applicant=request.user).exists():
        return HttpResponseForbidden("You already applied to this tender.")

    if request.method == 'POST':
        form = ApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            app = form.save(commit=False)
            app.tender = tender
            app.applicant = request.user
            app.save()

            audit_log("application.submitted", request.user.id, {"tender_id": tender.id, "application_id": app.id})

            send_mail(
                subject=f"NTOP: Application received for {tender.title}",
                message=f"Your application for '{tender.title}' was received at {app.submitted_at}.",
                from_email=None,
                recipient_list=[request.user.email] if request.user.email else [],
                fail_silently=True,
            )
            audit_log("notification.email.sent", request.user.id, {"type": "application_confirmation", "tender_id": tender.id})
            messages.success(request, "Application submitted successfully.")
            return redirect('tender_detail', tender_id=tender.id)
    else:
        form = ApplicationForm()
    return render(request, 'tenders/apply.html', {'tender': tender, 'form': form})


@login_required
@role_required('PUBLISHER')
def tender_applications(request, tender_id: int):
    tender = get_object_or_404(Tender, pk=tender_id, publisher=request.user)
    applications = (
        Application.objects.filter(tender=tender)
        .select_related('applicant')
        .order_by('-ai_score', '-submitted_at')
    )
    return render(request, 'tenders/tender_applications.html', {'tender': tender, 'applications': applications})


@login_required
@role_required('PUBLISHER')
def tender_run_ai_ranking(request, tender_id: int):
    tender = get_object_or_404(Tender, pk=tender_id, publisher=request.user)
    if request.method != 'POST':
        return HttpResponseForbidden("POST required.")

    apps = list(Application.objects.filter(tender=tender).select_related('applicant'))
    rank_applications(tender, apps)
    audit_log("ai.ranking_ran", request.user.id, {"tender_id": tender.id, "applications": len(apps)})
    messages.success(request, "AI ranking updated.")
    return redirect('tender_applications', tender_id=tender.id)


@login_required
@role_required('PUBLISHER')
def application_set_status(request, application_id: int, status: str):
    app = get_object_or_404(Application.objects.select_related('tender'), pk=application_id)
    if app.tender.publisher_id != request.user.id:
        return HttpResponseForbidden("Not allowed.")

    allowed = {
        Application.Status.SHORTLISTED,
        Application.Status.AWARDED,
        Application.Status.REJECTED,
    }
    if status not in allowed:
        return HttpResponseForbidden("Invalid status.")

    if request.method == 'POST':
        app.status = status
        app.reviewed_at = timezone.now()
        app.reviewed_by = request.user
        app.decision_note = request.POST.get('decision_note', '').strip()
        app.save(update_fields=['status', 'reviewed_at', 'reviewed_by', 'decision_note'])
        audit_log("application.status_changed", request.user.id, {"application_id": app.id, "tender_id": app.tender_id, "status": status})

        # If awarding, mark tender as awarded (simple MVP)
        if status == Application.Status.AWARDED:
            app.tender.status = Tender.Status.AWARDED
            app.tender.save(update_fields=['status', 'updated_at'])

        # Notify applicant (dev console)
        send_mail(
            subject=f"NTOP: Application update for {app.tender.title}",
            message=f"Your application status is now: {app.status}. {app.decision_note}".strip(),
            from_email=None,
            recipient_list=[app.applicant.email] if app.applicant.email else [],
            fail_silently=True,
        )
        audit_log("notification.email.sent", request.user.id, {"type": "application_status", "application_id": app.id, "status": status})
        messages.success(request, f"Application marked as {status}.")
        return redirect('tender_applications', tender_id=app.tender_id)

    return render(request, 'tenders/application_decision.html', {'application': app, 'status': status})
