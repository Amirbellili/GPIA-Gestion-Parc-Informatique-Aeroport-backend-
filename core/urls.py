from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    CheckUserRoleView,
    DashboardView,
    EquipementViewSet,
    EtablissementViewSet,
    MyTokenObtainPairView,
    PanneViewSet,
    PasswordResetConfirmView,
    RechercheView,
    RegisterView,
    StatistiquesView,
    SwitchViewSet,
    UserViewSet,
    me,
)

router = DefaultRouter()
router.register(r"utilisateurs", UserViewSet, basename="utilisateur")
router.register(r"etablissements", EtablissementViewSet, basename="etablissement")
router.register(r"equipements", EquipementViewSet, basename="equipement")
router.register(r"switches", SwitchViewSet, basename="switch")
router.register(r"pannes", PanneViewSet, basename="panne")

urlpatterns = [
    path("register", RegisterView.as_view(), name="register"),
    path("password-reset/check", CheckUserRoleView.as_view(), name="password_reset_check"),
    path("password-reset/confirm", PasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("login", MyTokenObtainPairView.as_view(), name="login"),
    path("login/refresh", TokenRefreshView.as_view(), name="login_refresh"),
    path("me", me, name="me"),
    path("dashboard", DashboardView.as_view(), name="dashboard"),
    path("statistiques", StatistiquesView.as_view(), name="statistiques"),
    path("recherche", RechercheView.as_view(), name="recherche"),
    path("", include(router.urls)),
]