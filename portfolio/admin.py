from django import forms
from django.contrib import admin

from .models import AppointmentRequest


class AppointmentAdminForm(forms.ModelForm):
    class Meta:
        model = AppointmentRequest
        fields = "__all__"
        help_texts = {
            "confirmed_for": "Enter the date and time agreed with the patient, using Addis Ababa time.",
        }

    def clean(self):
        data = super().clean()
        if data.get("status") == AppointmentRequest.Status.CONFIRMED and not data.get("confirmed_for"):
            self.add_error("confirmed_for", "Enter the agreed appointment date and time.")
        if data.get("status") in (AppointmentRequest.Status.PENDING, AppointmentRequest.Status.CONFIRMED):
            active_duplicate = AppointmentRequest.objects.filter(
                phone=self.instance.phone,
                preferred_date=self.instance.preferred_date,
                period=self.instance.period,
                status__in=[AppointmentRequest.Status.PENDING, AppointmentRequest.Status.CONFIRMED],
            ).exclude(pk=self.instance.pk).exists()
            if active_duplicate:
                self.add_error("status", "An active request already exists for this phone number and time window.")
        return data


@admin.register(AppointmentRequest)
class AppointmentRequestAdmin(admin.ModelAdmin):
    form = AppointmentAdminForm
    list_display = ("full_name", "phone", "preferred_date", "period", "status", "confirmed_for", "created_at")
    list_filter = ("status", "period", "preferred_date")
    search_fields = ("full_name", "phone", "reference")
    readonly_fields = ("reference", "full_name", "phone", "preferred_date", "period", "created_at", "updated_at")
    date_hierarchy = "preferred_date"

    def has_add_permission(self, request):
        return False


admin.site.site_header = "Dr. Nebil Tamene · Appointments"
admin.site.site_title = "Clinic administration"
admin.site.index_title = "Appointment management"
