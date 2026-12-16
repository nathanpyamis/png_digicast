import logging
from functools import reduce
from operator import add

from django.conf import settings
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.db.models import Case, F, IntegerField, Q, Value, When
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import cache_page
from django.utils.html import strip_tags
from django.views.decorators.http import require_GET

from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView

from .forms import (
    AdvertiseInquiryForm,
    LiveCrewBookingForm,
    LoginForm,
    NewsTipForm,
    ServiceInquiryForm,
    SignUpForm,
)
from .models import (
    PROVINCE_REGION,
    AdBanner,
    Article,
    Category,
    LiveBroadcast,
    LiveUpdate,
    Province,
    Region,
    ServiceInquiry,
    YouTubeVideo,
    provinces_in,
)
from .utils import whatsapp_link
from .templatetags.search_extras import search_terms
from .youtube import maybe_auto_sync

logger = logging.getLogger(__name__)

TECH_BLOG_SLUG = "tech-ict-blog"
SPORTS_CULTURE_SLUG = "sports-culture"
REGION_SLUGS = {value.lower(): value for value in Region.values}
SESSION_SUCCESS_KEY = "digicast_form_success"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _notify_newsroom(subject, body):
    """Email the newsroom inbox; never break the visitor's request if mail fails."""
    recipient = settings.NEWSROOM_NOTIFY_EMAIL
    if not recipient:
        return
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [recipient], fail_silently=False)
    except Exception:  # noqa: BLE001 — mail outages must not lose the submission
        logger.exception("Could not send newsroom notification: %s", subject)


def _inquiry_email_body(inquiry):
    return (
        f"Service: {inquiry.get_service_type_display()}\n"
        f"Name: {inquiry.full_name}\n"
        f"Organisation: {inquiry.organization_or_school or '-'}\n"
        f"Location: {inquiry.get_location_display()}\n"
        f"Phone/WhatsApp: {inquiry.phone_or_whatsapp}\n"
        f"Email: {inquiry.email or '-'}\n"
        f"Source page: {inquiry.source_page}\n\n"
        f"{inquiry.project_details}\n"
    )


def _remember_inquiry_success(request, inquiry):
    """Store just enough for the success banner (Post/Redirect/Get)."""
    message = (
        f"Hello PNG Digicast Media, this is {inquiry.full_name}"
        f"{' from ' + inquiry.organization_or_school if inquiry.organization_or_school else ''}. "
        f"I just sent a {inquiry.get_service_type_display()} request on your website "
        f"(reference #{inquiry.pk}, {inquiry.get_location_display()})."
    )
    request.session[SESSION_SUCCESS_KEY] = {
        "name": inquiry.full_name.split(" ")[0],
        "service": inquiry.get_service_type_display(),
        "reference": inquiry.pk,
        "whatsapp_url": whatsapp_link(settings.SITE_WHATSAPP_NUMBER, message),
    }


def _pop_success(request):
    return request.session.pop(SESSION_SUCCESS_KEY, None)


def _handle_inquiry_form(request, form_class, source_page, success_url, initial=None):
    """Shared POST handling for every ServiceInquiry form on the site."""
    if request.method == "POST":
        form = form_class(request.POST)
        if form.is_valid():
            inquiry = form.save(commit=False)
            inquiry.source_page = source_page
            inquiry.save()
            _notify_newsroom(
                f"[Digicast] New {inquiry.get_service_type_display()} request — {inquiry.full_name}",
                _inquiry_email_body(inquiry),
            )
            _remember_inquiry_success(request, inquiry)
            return None, redirect(f"{success_url}#inquiry-form")
    else:
        initial = dict(initial or {})
        if request.user.is_authenticated:
            initial.setdefault("full_name", request.user.get_full_name() or request.user.get_username())
            initial.setdefault("email", request.user.email)
        form = form_class(initial=initial)
    return form, None


def _running_ad(placement):
    return AdBanner.objects.running(placement).order_by("?").first()


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def home(request):
    published = Article.objects.published().select_related("category")

    lead = published.filter(is_featured_lead=True).first() or published.filter(is_sponsored=False).first()
    used_ids = [lead.pk] if lead else []

    secondary = list(
        published.filter(is_sponsored=False)
        .exclude(pk__in=used_ids)
        .exclude(category__slug=TECH_BLOG_SLUG)[:2]
    )
    used_ids += [a.pk for a in secondary]

    tech_briefs = list(
        published.filter(category__slug=TECH_BLOG_SLUG, is_sponsored=False).exclude(pk__in=used_ids)[:1]
    )
    used_ids += [a.pk for a in tech_briefs]

    other_briefs = list(
        published.filter(is_sponsored=False)
        .exclude(pk__in=used_ids)
        .exclude(category__slug=TECH_BLOG_SLUG)[:1]
    )
    used_ids += [a.pk for a in other_briefs]

    sponsored_brief = published.filter(is_sponsored=True).exclude(pk__in=used_ids).first()

    briefs = tech_briefs + other_briefs + ([sponsored_brief] if sponsored_brief else [])
    used_ids += [a.pk for a in briefs]

    more_stories = published.exclude(pk__in=used_ids)[:6]

    broadcast = (
        LiveBroadcast.objects.filter(is_live_now=True).order_by("-updated_at").first()
        or LiveBroadcast.objects.order_by("-scheduled_time", "-created_at").first()
    )
    latest_updates = broadcast.updates.all()[:3] if broadcast else LiveUpdate.objects.none()

    maybe_auto_sync()
    around_png = (
        published.exclude(pk__in=used_ids)
        .exclude(region="")
        .exclude(province=Province.MOROBE)[:4]
    )

    context = {
        "lead": lead,
        "secondary": secondary,
        "briefs": briefs,
        "more_stories": more_stories,
        "around_png": around_png,
        "latest_videos": YouTubeVideo.objects.published().filter(is_short=False).order_by("-published_at")[:4],
        "sidebar_ad": _running_ad(AdBanner.Placement.SIDEBAR),
        "broadcast": broadcast,
        "latest_updates": latest_updates,
        "tech_blog_category": Category.objects.filter(slug=TECH_BLOG_SLUG).first(),
    }
    return render(request, "newsroom/home.html", context)


def category_list(request, slug):
    category = get_object_or_404(Category, slug=slug)
    articles = Article.objects.published().filter(category=category).select_related("category")
    paginator = Paginator(articles, 10)
    page_obj = paginator.get_page(request.GET.get("page"))
    context = {
        "category": category,
        "page_obj": page_obj,
        "articles": page_obj.object_list,
        "sidebar_ad": _running_ad(AdBanner.Placement.SIDEBAR),
        "popular": Article.objects.published().exclude(category=category).select_related("category")[:5],
    }
    return render(request, "newsroom/category_list.html", context)


def article_detail(request, slug):
    queryset = Article.objects.select_related("category")
    if not request.user.is_staff:
        queryset = queryset.published()
    article = get_object_or_404(queryset, slug=slug)

    related = (
        Article.objects.published()
        .filter(category=article.category)
        .exclude(pk=article.pk)
        .select_related("category")[:4]
    )
    if len(related) < 3:
        related = (
            Article.objects.published().exclude(pk=article.pk).select_related("category")[:4]
        )

    absolute_url = request.build_absolute_uri(article.get_absolute_url())
    share_text = f"{article.title} — {absolute_url}"
    context = {
        "article": article,
        "related": related,
        "in_article_ad": _running_ad(AdBanner.Placement.IN_ARTICLE),
        "sidebar_ad": _running_ad(AdBanner.Placement.SIDEBAR),
        "absolute_url": absolute_url,
        "share_whatsapp": whatsapp_link("", share_text),
        "quote_whatsapp": whatsapp_link(
            settings.SITE_WHATSAPP_NUMBER,
            f"Hello PNG Digicast Media, I read “{article.title}” and would like a quote for ICT / Starlink services.",
        ),
        "is_preview": not article.is_published,
    }
    return render(request, "newsroom/article_detail.html", context)


def live_hub(request):
    broadcast = (
        LiveBroadcast.objects.filter(is_live_now=True).order_by("-updated_at").first()
        or LiveBroadcast.objects.order_by("-scheduled_time", "-created_at").first()
    )
    form, response = _handle_inquiry_form(
        request,
        LiveCrewBookingForm,
        source_page="live_hub",
        success_url=reverse("newsroom:live_hub"),
    )
    if response:
        return response

    context = {
        "broadcast": broadcast,
        "updates": broadcast.updates.all()[:50] if broadcast else [],
        "past_broadcasts": LiveBroadcast.objects.filter(is_live_now=False)
        .exclude(pk=getattr(broadcast, "pk", None))
        .order_by("-scheduled_time", "-created_at")[:4],
        "replays": Article.objects.published()
        .filter(category__slug=SPORTS_CULTURE_SLUG)
        .select_related("category")[:3],
        "form": form,
        "success": _pop_success(request),
    }
    return render(request, "newsroom/live_hub.html", context)


def services(request):
    requested = request.GET.get("service", "").upper()
    initial = {}
    if requested in ServiceInquiry.ServiceType.values:
        initial["service_type"] = requested

    form, response = _handle_inquiry_form(
        request,
        ServiceInquiryForm,
        source_page="services",
        success_url=reverse("newsroom:services"),
        initial=initial,
    )
    if response:
        return response

    context = {
        "form": form,
        "success": _pop_success(request),
        "tech_posts": Article.objects.published()
        .filter(category__slug=TECH_BLOG_SLUG)
        .select_related("category")[:3],
    }
    return render(request, "newsroom/services.html", context)


def advertise(request):
    form, response = _handle_inquiry_form(
        request,
        AdvertiseInquiryForm,
        source_page="advertise",
        success_url=reverse("newsroom:advertise"),
        initial={"package": request.GET.get("package", "")},
    )
    if response:
        return response
    return render(request, "newsroom/advertise.html", {"form": form, "success": _pop_success(request)})


def contact(request):
    if request.method == "POST":
        form = NewsTipForm(request.POST, request.FILES)
        if form.is_valid():
            tip = form.save()
            _notify_newsroom(
                f"[Digicast] News tip: {tip.headline}",
                (
                    f"From: {tip.sender_name or 'Anonymous'}\n"
                    f"Contact: {tip.contact_info or '-'}\n"
                    f"Location: {tip.location or '-'}\n"
                    f"Attachment: {'yes' if tip.attachment else 'no'}\n\n{tip.details}\n"
                ),
            )
            request.session[SESSION_SUCCESS_KEY] = {"tip": True, "anonymous": tip.is_anonymous}
            return redirect(f"{reverse('newsroom:contact')}#tip-form")
    else:
        form = NewsTipForm()
    return render(request, "newsroom/contact.html", {"form": form, "success": _pop_success(request)})


def regional_index(request):
    published = Article.objects.published().select_related("category")
    regions = []
    for value, label in Region.choices:
        stories = list(published.filter(region=value)[:4])
        regions.append(
            {
                "value": value,
                "slug": value.lower(),
                "label": label,
                "lead": stories[0] if stories else None,
                "more": stories[1:],
                "provinces": provinces_in(value),
            }
        )
    context = {
        "regions": regions,
        "national": published.filter(category__slug="png-national")[:5],
        "sidebar_ad": _running_ad(AdBanner.Placement.SIDEBAR),
    }
    return render(request, "newsroom/regional_index.html", context)


def regional_list(request, region_slug):
    region = REGION_SLUGS.get(region_slug)
    if not region:
        raise Http404("Unknown region.")
    province = request.GET.get("province", "").upper()
    if province and PROVINCE_REGION.get(province) != region:
        province = ""

    articles = Article.objects.published().filter(region=region).select_related("category")
    if province:
        articles = articles.filter(province=province)
    page_obj = Paginator(articles, 10).get_page(request.GET.get("page"))

    context = {
        "region_value": region,
        "region_slug": region_slug,
        "region_label": Region(region).label,
        "provinces": provinces_in(region),
        "province": province,
        "province_label": Province(province).label if province else "",
        "page_obj": page_obj,
        "articles": page_obj.object_list,
        "other_regions": [(v.lower(), l) for v, l in Region.choices if v != region],
        "sidebar_ad": _running_ad(AdBanner.Placement.SIDEBAR),
    }
    return render(request, "newsroom/regional_list.html", context)


def videos(request):
    maybe_auto_sync()
    library = YouTubeVideo.objects.published().select_related("category")
    show_shorts = request.GET.get("type") == "shorts"
    library = library.filter(is_short=show_shorts)

    featured = library.filter(is_featured=True).first() or library.first()
    remaining = library.exclude(pk=featured.pk) if featured else library
    page_obj = Paginator(remaining.order_by("-published_at"), 12).get_page(request.GET.get("page"))

    context = {
        "featured": featured,
        "page_obj": page_obj,
        "video_list": page_obj.object_list,
        "show_shorts": show_shorts,
        "has_shorts": YouTubeVideo.objects.published().filter(is_short=True).exists(),
        "channel_url": settings.SITE_YOUTUBE_URL,
    }
    return render(request, "newsroom/videos.html", context)


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------
SEARCH_MAX_LENGTH = 100


def _weighted(field, terms, weight):
    """Score expression: +weight for each search word found in ``field``."""
    return [
        Case(When(**{f"{field}__icontains": term}, then=Value(weight)), default=Value(0), output_field=IntegerField())
        for term in terms
    ]


def _search_articles(terms):
    queryset = Article.objects.published().select_related("category")
    for term in terms:
        provinces = [value for value, label in Province.choices if term.lower() in label.lower()]
        term_q = (
            Q(title__icontains=term)
            | Q(summary__icontains=term)
            | Q(body__icontains=term)
            | Q(kicker__icontains=term)
            | Q(category__name__icontains=term)
            | Q(author_name__icontains=term)
        )
        if provinces:
            term_q |= Q(province__in=provinces)
        queryset = queryset.filter(term_q)  # every word must match somewhere
    score = reduce(
        add,
        _weighted("title", terms, 6) + _weighted("summary", terms, 3) + _weighted("kicker", terms, 2) + _weighted("body", terms, 1),
    )
    return queryset.annotate(search_score=score)


def _search_videos(terms):
    queryset = YouTubeVideo.objects.published().select_related("category")
    for term in terms:
        queryset = queryset.filter(
            Q(title__icontains=term) | Q(description__icontains=term) | Q(category__name__icontains=term)
        )
    score = reduce(add, _weighted("title", terms, 6) + _weighted("description", terms, 2))
    return queryset.annotate(search_score=score)


def _attach_snippet(article, terms, width=220):
    """Use the summary if it mentions a search word, otherwise an excerpt of the body around the first match."""
    summary = article.summary or ""
    if any(t.lower() in summary.lower() for t in terms):
        article.search_snippet = summary
        return
    plain = " ".join(strip_tags(article.body or "").split())
    lowered = plain.lower()
    positions = [lowered.find(t.lower()) for t in terms if lowered.find(t.lower()) >= 0]
    if not positions:
        article.search_snippet = summary
        return
    start = max(0, min(positions) - 80)
    snippet = plain[start : start + width]
    article.search_snippet = ("…" if start else "") + snippet + ("…" if start + width < len(plain) else "")


def search(request):
    query = " ".join(request.GET.get("q", "").split())[:SEARCH_MAX_LENGTH]
    kind = request.GET.get("type", "all")
    if kind not in {"all", "stories", "videos"}:
        kind = "all"
    sort = "newest" if request.GET.get("sort") == "newest" else "relevance"
    terms = search_terms(query)

    context = {
        "search_query": query,
        "kind": kind,
        "sort": sort,
        "terms": terms,
        "story_count": 0,
        "video_count": 0,
        "page_obj": None,
        "results": [],
        "video_results": [],
        "suggested_categories": Category.objects.filter(show_in_nav=True).order_by("display_order")[:8],
        "nav_regions_list": [(v.lower(), l) for v, l in Region.choices],
    }

    if terms:
        articles = _search_articles(terms)
        videos = _search_videos(terms)
        order = ("-published_at",) if sort == "newest" else ("-search_score", "-published_at")
        articles = articles.order_by(*order)
        videos = videos.order_by(*order)
        context["story_count"] = articles.count()
        context["video_count"] = videos.count()

        if kind == "videos":
            page_obj = Paginator(videos, 12).get_page(request.GET.get("page"))
            context.update(page_obj=page_obj, video_results=page_obj.object_list)
        else:
            page_obj = Paginator(articles, 10).get_page(request.GET.get("page"))
            results = list(page_obj.object_list)
            for article in results:
                _attach_snippet(article, terms)
            context.update(page_obj=page_obj, results=results)
            if kind == "all" and page_obj.number == 1:
                context["video_results"] = videos[:4]
    else:
        context["latest"] = Article.objects.published().select_related("category")[:5]

    return render(request, "newsroom/search.html", context)


def about(request):
    context = {
        "sidebar_ad": _running_ad(AdBanner.Placement.SIDEBAR),
        "story_total": Article.objects.published().count(),
        "province_total": Article.objects.published().exclude(province="").order_by().values("province").distinct().count(),
    }
    return render(request, "newsroom/about.html", context)


def ad_click(request, pk):
    """Count a click on an ad, then send the visitor to the advertiser."""
    ad = get_object_or_404(AdBanner, pk=pk)
    if not ad.target_url:
        raise Http404("This ad has no destination.")
    AdBanner.objects.filter(pk=ad.pk).update(clicks_count=F("clicks_count") + 1)
    return redirect(ad.target_url)


@require_GET
@cache_page(60 * 60)
def robots_txt(request):
    sitemap_url = request.build_absolute_uri(reverse("django.contrib.sitemaps.views.sitemap"))
    lines = [
        "User-agent: *",
        "Disallow: /newsroom-admin/",
        "Disallow: /ad/",
        "Disallow: /search/",
        "Allow: /",
        "",
        f"Sitemap: {sitemap_url}",
        "",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")


def page_not_found(request, exception):
    latest = Article.objects.published().select_related("category")[:5]
    return render(request, "404.html", {"latest": latest}, status=404)


# ---------------------------------------------------------------------------
# Accounts
# ---------------------------------------------------------------------------
class DigicastLoginView(LoginView):
    template_name = "registration/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


def signup(request):
    if not settings.ALLOW_PUBLIC_SIGNUP:
        raise Http404("Sign-up is closed.")
    if request.user.is_authenticated:
        return redirect("newsroom:account")
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("newsroom:account")
    else:
        form = SignUpForm()
    return render(request, "registration/signup.html", {"form": form})


@login_required
def account(request):
    inquiries = ServiceInquiry.objects.none()
    if request.user.email:
        inquiries = ServiceInquiry.objects.filter(email__iexact=request.user.email)[:20]
    return render(request, "newsroom/account.html", {"inquiries": inquiries})
