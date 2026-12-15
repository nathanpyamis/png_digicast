from django.conf import settings
from django.contrib import admin, messages
from django.db import models
from django.forms import Textarea
from django.utils import timezone
from django.shortcuts import redirect
from django.urls import path, reverse
from django.utils.html import format_html

from .models import AdBanner, Article, Category, LiveBroadcast, LiveUpdate, NewsTip, ServiceInquiry, YouTubeVideo
from .utils import whatsapp_link
from .youtube import YouTubeSyncError, sync_channel_videos


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "display_order", "show_in_nav", "article_count")
    list_editable = ("display_order", "show_in_nav")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)

    @admin.display(description="Articles")
    def article_count(self, obj):
        return obj.articles.count()


# ---------------------------------------------------------------------------
# Articles
# ---------------------------------------------------------------------------
@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "category",
        "is_published",
        "is_breaking",
        "is_featured_lead",
        "is_sponsored",
        "published_at",
        "thumbnail",
    )
    list_display_links = ("title",)
    list_editable = ("is_published", "is_breaking", "is_featured_lead")
    list_filter = ("is_published", "is_breaking", "is_featured_lead", "is_sponsored", "category", "region", "province")
    search_fields = ("title", "summary", "body", "kicker", "author_name", "sponsor_name")
    prepopulated_fields = {"slug": ("title",)}
    date_hierarchy = "published_at"
    list_per_page = 25
    save_on_top = True
    autocomplete_fields = ("category",)
    readonly_fields = ("image_preview", "created_at", "updated_at")
    actions = ("publish_now", "unpublish", "make_lead_story")
    formfield_overrides = {
        models.TextField: {"widget": Textarea(attrs={"rows": 4, "style": "width: 100%;"})},
    }
    fieldsets = (
        ("Headline", {"fields": ("title", "slug", "kicker", "category", "author_name")}),
        ("Location", {"fields": (("province", "region"),)}),
        ("Story", {"fields": ("summary", "body")}),
        ("Photo", {"fields": ("featured_image", "image_preview", "image_caption")}),
        (
            "Placement & status",
            {
                "fields": (
                    ("is_published", "published_at"),
                    ("is_breaking", "is_featured_lead"),
                    ("is_sponsored", "sponsor_name"),
                    "read_time_minutes",
                )
            },
        ),
        ("Record", {"classes": ("collapse",), "fields": ("created_at", "updated_at")}),
    )

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        field = super().formfield_for_dbfield(db_field, request, **kwargs)
        if db_field.name == "body":
            field.widget = Textarea(attrs={"rows": 20, "style": "width: 100%; font-family: monospace;"})
        return field

    @admin.display(description="Photo")
    def thumbnail(self, obj):
        if obj.featured_image:
            return format_html('<img src="{}" style="height:40px;width:auto;border-radius:2px;" alt="">', obj.featured_image.url)
        return "—"

    @admin.display(description="Current photo")
    def image_preview(self, obj):
        if obj.featured_image:
            return format_html(
                '<img src="{}" style="max-width:360px;height:auto;" alt=""><br><small>{} × {} WebP</small>',
                obj.featured_image.url,
                obj.image_width or "?",
                obj.image_height or "?",
            )
        return "No photo uploaded."

    @admin.action(description="Publish selected stories now")
    def publish_now(self, request, queryset):
        updated = queryset.update(is_published=True, published_at=timezone.now())
        self.message_user(request, f"{updated} stor{'y' if updated == 1 else 'ies'} published.", messages.SUCCESS)

    @admin.action(description="Unpublish selected stories")
    def unpublish(self, request, queryset):
        updated = queryset.update(is_published=False)
        self.message_user(request, f"{updated} unpublished.", messages.WARNING)

    @admin.action(description="Make this the homepage lead story")
    def make_lead_story(self, request, queryset):
        if queryset.count() != 1:
            self.message_user(request, "Select exactly one story to be the lead.", messages.ERROR)
            return
        Article.objects.filter(is_featured_lead=True).update(is_featured_lead=False)
        queryset.update(is_featured_lead=True, is_published=True)
        self.message_user(request, "Lead story updated.", messages.SUCCESS)


# ---------------------------------------------------------------------------
# Live broadcasts with inline updates
# ---------------------------------------------------------------------------
class LiveUpdateInline(admin.StackedInline):
    model = LiveUpdate
    extra = 1
    fields = ("timestamp_label", "headline", "content", "created_at")
    ordering = ("-created_at",)
    formfield_overrides = {
        models.TextField: {"widget": Textarea(attrs={"rows": 3, "style": "width: 100%;"})},
    }


@admin.register(LiveBroadcast)
class LiveBroadcastAdmin(admin.ModelAdmin):
    list_display = ("title", "is_live_now", "scheduled_time", "sponsor_name", "update_count", "updated_at")
    list_editable = ("is_live_now",)
    list_filter = ("is_live_now",)
    search_fields = ("title", "description", "sponsor_name")
    inlines = [LiveUpdateInline]
    save_on_top = True
    actions = ("go_live_exclusive", "end_broadcast")
    fieldsets = (
        (None, {"fields": ("title", "is_live_now", "scheduled_time", "description")}),
        ("Player", {"fields": ("youtube_or_facebook_embed_url", "use_channel_live", "embed_preview")}),
        ("Sponsor", {"fields": ("sponsor_name", "sponsor_link")}),
    )
    readonly_fields = ("embed_preview",)

    @admin.display(description="Updates")
    def update_count(self, obj):
        return obj.updates.count()

    @admin.display(description="Embed URL used on the site")
    def embed_preview(self, obj):
        return obj.embed_src or "— (paste a YouTube or Facebook link, or tick the channel live stream box)"

    @admin.action(description="Go LIVE with this broadcast (ends all others)")
    def go_live_exclusive(self, request, queryset):
        if queryset.count() != 1:
            self.message_user(request, "Select exactly one broadcast to go live.", messages.ERROR)
            return
        LiveBroadcast.objects.exclude(pk=queryset.first().pk).update(is_live_now=False)
        queryset.update(is_live_now=True, updated_at=timezone.now())
        self.message_user(request, "You are LIVE. The red badge now shows across the site.", messages.SUCCESS)

    @admin.action(description="End broadcast (turn off LIVE badge)")
    def end_broadcast(self, request, queryset):
        queryset.update(is_live_now=False)
        self.message_user(request, "Broadcast ended.", messages.INFO)


@admin.register(LiveUpdate)
class LiveUpdateAdmin(admin.ModelAdmin):
    list_display = ("headline", "broadcast", "timestamp_label", "created_at")
    list_filter = ("broadcast",)
    search_fields = ("headline", "content")
    autocomplete_fields = ("broadcast",)


# ---------------------------------------------------------------------------
# Advertising
# ---------------------------------------------------------------------------
@admin.register(AdBanner)
class AdBannerAdmin(admin.ModelAdmin):
    list_display = ("client_name", "placement", "is_active", "start_date", "end_date", "clicks_count", "is_running")
    list_editable = ("is_active",)
    list_filter = ("placement", "is_active")
    search_fields = ("client_name", "fallback_headline")
    readonly_fields = ("clicks_count", "banner_preview")
    fieldsets = (
        (None, {"fields": ("client_name", "placement", "is_active", ("start_date", "end_date"))}),
        ("Creative", {"fields": ("banner_image", "banner_preview", "fallback_headline", "fallback_subtext", "target_url")}),
        ("Performance", {"fields": ("clicks_count",)}),
    )

    @admin.display(boolean=True, description="Running today")
    def is_running(self, obj):
        return AdBanner.objects.running().filter(pk=obj.pk).exists()

    @admin.display(description="Preview")
    def banner_preview(self, obj):
        if obj.banner_image:
            return format_html('<img src="{}" style="max-width:360px;height:auto;" alt="">', obj.banner_image.url)
        return "Text fallback will be shown."


# ---------------------------------------------------------------------------
# Leads & tips
# ---------------------------------------------------------------------------
@admin.register(ServiceInquiry)
class ServiceInquiryAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "organization_or_school",
        "service_type",
        "location",
        "phone_or_whatsapp",
        "status",
        "submitted_at",
        "whatsapp_button",
    )
    list_editable = ("status",)
    list_filter = ("status", "service_type", "location", "source_page")
    search_fields = ("full_name", "organization_or_school", "phone_or_whatsapp", "email", "project_details")
    date_hierarchy = "submitted_at"
    readonly_fields = ("submitted_at", "source_page", "whatsapp_button")
    fieldsets = (
        ("Client", {"fields": ("full_name", "organization_or_school", "location", "phone_or_whatsapp", "email", "whatsapp_button")}),
        ("Request", {"fields": ("service_type", "project_details", "source_page", "submitted_at")}),
        ("Follow-up", {"fields": ("status", "internal_notes")}),
    )
    actions = ("mark_contacted", "mark_quoted", "mark_closed")

    @admin.display(description="Reply")
    def whatsapp_button(self, obj):
        if not obj.phone_or_whatsapp:
            return "—"
        message = (
            f"Hello {obj.full_name.split(' ')[0]}, this is {settings.SITE_NAME} following up on your "
            f"{obj.get_service_type_display()} request (ref #{obj.pk})."
        )
        number = "".join(c for c in obj.phone_or_whatsapp if c.isdigit())
        if len(number) == 8:  # PNG mobile entered without the country code
            number = "675" + number
        return format_html(
            '<a href="{}" target="_blank" rel="noopener" style="font-weight:600;color:#128C7E;">WhatsApp ↗</a>',
            whatsapp_link(number, message),
        )

    @admin.action(description="Mark as contacted")
    def mark_contacted(self, request, queryset):
        queryset.update(status=ServiceInquiry.Status.CONTACTED)

    @admin.action(description="Mark as quoted")
    def mark_quoted(self, request, queryset):
        queryset.update(status=ServiceInquiry.Status.QUOTED)

    @admin.action(description="Mark as closed")
    def mark_closed(self, request, queryset):
        queryset.update(status=ServiceInquiry.Status.CLOSED)


@admin.register(NewsTip)
class NewsTipAdmin(admin.ModelAdmin):
    list_display = ("headline", "sender_display", "location", "has_attachment", "is_reviewed", "submitted_at")
    list_editable = ("is_reviewed",)
    list_filter = ("is_reviewed",)
    search_fields = ("headline", "details", "sender_name", "location", "contact_info")
    date_hierarchy = "submitted_at"
    readonly_fields = ("submitted_at", "attachment_link")
    fields = ("headline", "details", "sender_name", "contact_info", "location", "attachment", "attachment_link", "is_reviewed", "submitted_at")

    @admin.display(description="From")
    def sender_display(self, obj):
        return obj.sender_name or "Anonymous"

    @admin.display(boolean=True, description="File")
    def has_attachment(self, obj):
        return bool(obj.attachment)

    @admin.display(description="Open attachment")
    def attachment_link(self, obj):
        if obj.attachment:
            return format_html('<a href="{}" target="_blank" rel="noopener">{}</a>', obj.attachment.url, obj.attachment.name)
        return "—"


# ---------------------------------------------------------------------------
# YouTube video library
# ---------------------------------------------------------------------------
@admin.register(YouTubeVideo)
class YouTubeVideoAdmin(admin.ModelAdmin):
    change_list_template = "admin/newsroom/youtubevideo/change_list.html"
    list_display = ("thumb", "title", "category", "is_published", "is_featured", "is_short", "published_at", "source")
    list_display_links = ("thumb", "title")
    list_editable = ("is_published", "is_featured")
    list_filter = ("is_published", "is_featured", "is_short", "source", "category")
    search_fields = ("title", "description", "video_id")
    date_hierarchy = "published_at"
    autocomplete_fields = ("category",)
    readonly_fields = ("video_id", "thumb_large", "source")
    fieldsets = (
        (None, {"fields": ("youtube_url", "thumb_large", "video_id", "title", "description")}),
        ("Display", {"fields": ("category", ("is_published", "is_featured", "is_short"), "published_at", "source")}),
    )

    @admin.display(description="Video")
    def thumb(self, obj):
        if not obj.video_id:
            return "-"
        return format_html('<img src="{}" alt="" style="width:96px;height:54px;object-fit:cover;border-radius:2px;">', obj.thumbnail_url)

    @admin.display(description="Thumbnail")
    def thumb_large(self, obj):
        if not obj.video_id:
            return "Shown after you paste a link and save."
        return format_html('<a href="{}" target="_blank" rel="noopener"><img src="{}" alt="" style="max-width:320px;"></a>', obj.watch_url, obj.thumbnail_url)

    def get_urls(self):
        custom = [
            path("sync/", self.admin_site.admin_view(self.sync_view), name="newsroom_youtubevideo_sync"),
        ]
        return custom + super().get_urls()

    def sync_view(self, request):
        if request.method != "POST":
            return redirect(reverse("admin:newsroom_youtubevideo_changelist"))
        try:
            created, updated = sync_channel_videos(full_history=request.POST.get("full") == "1")
        except YouTubeSyncError as exc:
            self.message_user(request, str(exc), messages.ERROR)
        else:
            self.message_user(request, f"YouTube sync complete: {created} new, {updated} updated.", messages.SUCCESS)
        return redirect(reverse("admin:newsroom_youtubevideo_changelist"))
