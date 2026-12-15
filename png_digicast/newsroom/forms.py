from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from django import forms

from .models import NewsTip, ServiceInquiry

MAX_TIP_UPLOAD_MB = 8
ALLOWED_TIP_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".pdf", ".doc", ".docx", ".txt"}


class HoneypotMixin(forms.Form):
    """Hidden field that people never fill in but spam bots usually do."""

    website = forms.CharField(
        required=False,
        label="Leave this field empty",
        widget=forms.TextInput(attrs={"autocomplete": "off", "tabindex": "-1"}),
    )

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise forms.ValidationError("Spam check failed.")
        return ""


class ServiceInquiryForm(HoneypotMixin, forms.ModelForm):
    class Meta:
        model = ServiceInquiry
        fields = [
            "full_name",
            "organization_or_school",
            "location",
            "service_type",
            "phone_or_whatsapp",
            "email",
            "project_details",
        ]
        labels = {
            "full_name": "Full name",
            "organization_or_school": "Organisation, business or school",
            "location": "Site location",
            "service_type": "Service needed",
            "phone_or_whatsapp": "Phone / WhatsApp",
            "email": "Email (optional)",
            "project_details": "Project details",
        }
        widgets = {
            "full_name": forms.TextInput(attrs={"autocomplete": "name"}),
            "phone_or_whatsapp": forms.TextInput(
                attrs={"inputmode": "tel", "autocomplete": "tel", "placeholder": "+675 7xxx xxxx"}
            ),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "project_details": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": "Number of users or rooms, roof type, power situation, event date, budget…",
                }
            ),
        }

    def clean_phone_or_whatsapp(self):
        value = self.cleaned_data["phone_or_whatsapp"].strip()
        digits = [c for c in value if c.isdigit()]
        if len(digits) < 7:
            raise forms.ValidationError("Please enter a phone or WhatsApp number we can reach you on.")
        return value


class FixedServiceInquiryForm(ServiceInquiryForm):
    """Inquiry form where the service type is set by the page, not the visitor."""

    fixed_service_type = None

    class Meta(ServiceInquiryForm.Meta):
        fields = [f for f in ServiceInquiryForm.Meta.fields if f != "service_type"]

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.service_type = self.fixed_service_type
        if commit:
            instance.save()
        return instance


class LiveCrewBookingForm(FixedServiceInquiryForm):
    fixed_service_type = ServiceInquiry.ServiceType.LIVE_EVENT_COVERAGE

    event_date = forms.DateField(
        required=False, label="Event date", widget=forms.DateInput(attrs={"type": "date"})
    )

    class Meta(FixedServiceInquiryForm.Meta):
        labels = {
            **ServiceInquiryForm.Meta.labels,
            "location": "Event location",
            "project_details": "Event details",
        }
        widgets = {
            **ServiceInquiryForm.Meta.widgets,
            "project_details": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Type of event, venue, number of cameras, Facebook/YouTube page to stream to…",
                }
            ),
        }

    field_order = [
        "full_name",
        "organization_or_school",
        "event_date",
        "location",
        "phone_or_whatsapp",
        "email",
        "project_details",
    ]

    def save(self, commit=True):
        instance = super().save(commit=False)
        event_date = self.cleaned_data.get("event_date")
        if event_date:
            instance.project_details = f"Event date: {event_date:%A %d %B %Y}\n\n{instance.project_details}"
        if commit:
            instance.save()
        return instance


AD_PACKAGE_CHOICES = [
    ("", "Choose a package"),
    ("Leaderboard Banner", "Leaderboard Banner (728 × 90)"),
    ("Sidebar Banner", "Sidebar Banner (300 × 250)"),
    ("In-Article Banner", "In-Article Banner"),
    ("Sponsored Article", "Sponsored Article"),
    ("Livestream Sponsorship", "Livestream Sponsorship"),
    ("Morobe Business Bundle", "Morobe Business Bundle"),
    ("Not sure yet", "Not sure yet — please advise"),
]


class AdvertiseInquiryForm(FixedServiceInquiryForm):
    fixed_service_type = ServiceInquiry.ServiceType.ADVERTISING

    package = forms.ChoiceField(choices=AD_PACKAGE_CHOICES, label="Package of interest")
    campaign_start = forms.DateField(
        required=False, label="Preferred start date", widget=forms.DateInput(attrs={"type": "date"})
    )

    class Meta(FixedServiceInquiryForm.Meta):
        labels = {
            **ServiceInquiryForm.Meta.labels,
            "organization_or_school": "Business / organisation",
            "location": "Business location",
            "project_details": "Campaign goals",
        }
        widgets = {
            **ServiceInquiryForm.Meta.widgets,
            "project_details": forms.Textarea(
                attrs={"rows": 4, "placeholder": "What are you promoting, who do you want to reach, and your budget?"}
            ),
        }

    field_order = [
        "full_name",
        "organization_or_school",
        "package",
        "campaign_start",
        "location",
        "phone_or_whatsapp",
        "email",
        "project_details",
    ]

    def save(self, commit=True):
        instance = super().save(commit=False)
        lines = [f"Package: {self.cleaned_data['package']}"]
        if self.cleaned_data.get("campaign_start"):
            lines.append(f"Preferred start: {self.cleaned_data['campaign_start']:%d %B %Y}")
        instance.project_details = "\n".join(lines) + "\n\n" + instance.project_details
        if commit:
            instance.save()
        return instance


class NewsTipForm(HoneypotMixin, forms.ModelForm):
    class Meta:
        model = NewsTip
        fields = ["sender_name", "contact_info", "location", "headline", "details", "attachment"]
        labels = {
            "sender_name": "Your name (leave blank to stay anonymous)",
            "contact_info": "Phone, WhatsApp or email (optional)",
            "location": "Where did this happen?",
            "headline": "What is the story?",
            "details": "Details",
            "attachment": f"Photo or document (optional, max {MAX_TIP_UPLOAD_MB} MB)",
        }
        widgets = {
            "location": forms.TextInput(attrs={"placeholder": "e.g. Eriku, Lae / Bulolo station"}),
            "headline": forms.TextInput(attrs={"placeholder": "One line summary"}),
            "details": forms.Textarea(
                attrs={"rows": 6, "placeholder": "Who, what, when, where. Include dates and names if you can."}
            ),
            "attachment": forms.ClearableFileInput(
                attrs={"accept": "image/*,.pdf,.doc,.docx,.txt"}
            ),
        }

    def clean_attachment(self):
        upload = self.cleaned_data.get("attachment")
        if not upload:
            return upload
        if Path(upload.name).suffix.lower() not in ALLOWED_TIP_EXTENSIONS:
            raise forms.ValidationError("Please attach a photo (JPG, PNG, WebP) or a PDF / Word / text document.")
        if upload.size > MAX_TIP_UPLOAD_MB * 1024 * 1024:
            raise forms.ValidationError(f"File is too large. The limit is {MAX_TIP_UPLOAD_MB} MB.")
        return upload

User = get_user_model()


class LoginForm(AuthenticationForm):
    """Log in with either username or email."""

    username = forms.CharField(
        label="Username or email",
        widget=forms.TextInput(attrs={"autocomplete": "username", "autofocus": True}),
    )

    def clean(self):
        identifier = (self.cleaned_data.get("username") or "").strip()
        if "@" in identifier:
            match = User.objects.filter(email__iexact=identifier).first()
            if match:
                self.cleaned_data["username"] = match.get_username()
        return super().clean()


class SignUpForm(HoneypotMixin, UserCreationForm):
    usable_password = None  # keeps Django 5.1.0 from adding an extra field

    email = forms.EmailField(
        label="Email",
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
        help_text="Used to log in and to link your quote requests to your account.",
    )
    first_name = forms.CharField(label="First name", max_length=150)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("first_name", "username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].help_text = "Letters, numbers and @ . + - _ only."
        self.fields["password1"].help_text = "At least 8 characters. Avoid common passwords."
        self.fields["password2"].help_text = ""

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists. Try logging in.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"].strip()
        if commit:
            user.save()
        return user