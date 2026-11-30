from django import forms
from .models import Device, Measurement

class MeasurementForm(forms.ModelForm):
    class Meta:
        model = Measurement
        fields = ["device", "temperature", "measured_at"]
        labels = {"device": "Пристрій", "temperature": "Температура, °C", "measured_at": "Дата та час"}
        widgets = {"measured_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M")}

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["device"].queryset = Device.objects.filter(owner=user).order_by("serial")
