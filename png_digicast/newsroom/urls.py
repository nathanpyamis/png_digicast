from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

app_name = "newsroom"

urlpatterns = [
    path("", views.home, name="home"),
    path("category/<slug:slug>/", views.category_list, name="category"),
    path("news/<slug:slug>/", views.article_detail, name="article_detail"),
    path("live/", views.live_hub, name="live_hub"),
    path("videos/", views.videos, name="videos"),
    path("regional/", views.regional_index, name="regional"),
    path("regional/<slug:region_slug>/", views.regional_list, name="regional_list"),
    path("services/", views.services, name="services"),
    path("advertise/", views.advertise, name="advertise"),
    path("contact/", views.contact, name="contact"),
    path("search/", views.search, name="search"),
    path("about/", views.about, name="about"),
    path("ad/<int:pk>/click/", views.ad_click, name="ad_click"),
    path("login/", views.DigicastLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("signup/", views.signup, name="signup"),
    path("account/", views.account, name="account"),
]
