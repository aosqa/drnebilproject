from uuid import UUID

from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe, require_http_methods

from .forms import AppointmentRequestForm
from .models import AppointmentRequest


@require_safe
def home(request):
    return render(request, "portfolio/home.html")


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def book(request):
    form = AppointmentRequestForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        appointment = form.save(commit=False)
        try:
            with transaction.atomic():
                appointment.save()
        except IntegrityError:
            duplicate = AppointmentRequest.objects.filter(
                phone=appointment.phone,
                preferred_date=appointment.preferred_date,
                period=appointment.period,
                status__in=[AppointmentRequest.Status.PENDING, AppointmentRequest.Status.CONFIRMED],
            ).exists()
            if not duplicate:
                raise
            form.add_error(None, "A request already exists for this phone number, date and time window. Call 9000 if you need to change it.")
        else:
            request.session["appointment_receipt"] = str(appointment.reference)
            return redirect("portfolio:received")
    return render(request, "portfolio/book.html", {"form": form})


@never_cache
@require_safe
def received(request):
    reference = request.session.get("appointment_receipt")
    if not reference:
        return redirect("portfolio:book")
    return render(request, "portfolio/received.html", {"reference": UUID(reference)})


@require_safe
def privacy(request):
    return render(request, "portfolio/privacy.html")
