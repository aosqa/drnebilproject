from datetime import timedelta
import re

from django import forms
from django.utils import timezone

from .models import AppointmentRequest

BOOKING_HORIZON_DAYS = 60


class AppointmentRequestForm(forms.ModelForm):
    phone = forms.CharField(
        label="Phone number",
        max_length=30,
        widget=forms.TextInput(attrs={
            "type": "tel", "autocomplete": "tel", "placeholder": "09XX XXX XXX",
        }),
    )
    consent = forms.BooleanField(
        label="I agree to be contacted by phone about this request.",
    )
    website = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = AppointmentRequest
        fields = ["full_name", "phone", "preferred_date", "period"]
        labels = {"full_name": "Full name", "preferred_date": "Preferred date", "period": "Preferred time"}
        widgets = {
            "full_name": forms.TextInput(attrs={"autocomplete": "name", "placeholder": "Your full name"}),
            "preferred_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("label_suffix", "")
        super().__init__(*args, **kwargs)
        today = timezone.localdate()
        self.fields["preferred_date"].widget.attrs.update({
            "min": today.isoformat(),
            "max": (today + timedelta(days=BOOKING_HORIZON_DAYS)).isoformat(),
        })
        self.fields["period"].choices = [("", "Select a time window"), *AppointmentRequest.Period.choices]

    def clean_phone(self):
        phone = re.sub(r"[\s().-]", "", self.cleaned_data["phone"])
        if re.fullmatch(r"0[0-9]{9}", phone):
            return "+251" + phone[1:]
        if re.fullmatch(r"(?:(?:00|\+)?251)[0-9]{9}", phone):
            return "+" + phone[-12:]
        if re.fullmatch(r"\+(?!251)[1-9][0-9]{7,14}", phone):
            return phone
        raise forms.ValidationError("Enter a valid local number or an international number beginning with +.")

    def clean_preferred_date(self):
        date = self.cleaned_data["preferred_date"]
        today = timezone.localdate()
        if not today <= date <= today + timedelta(days=BOOKING_HORIZON_DAYS):
            raise forms.ValidationError(f"Choose a date within the next {BOOKING_HORIZON_DAYS} days.")
        if date.weekday() == 6:
            raise forms.ValidationError("Choose a day from Monday to Saturday.")
        return date

    def clean(self):
        data = super().clean()
        date = data.get("preferred_date")
        if date and date.weekday() == 5 and data.get("period") == AppointmentRequest.Period.AFTERNOON:
            self.add_error("period", "Choose Morning for Saturdays.")
        if data.get("website"):
            raise forms.ValidationError("We couldn’t submit this request. Please try again.")
        return data
