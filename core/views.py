from datetime import datetime

from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, generics, status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .exports import export_to_pdf, export_to_xlsx
from .models import Equipement, Etablissement, Panne, Switch
from .permissions import IsAdmin, IsAdminOrReadOnly, IsAdminOrTechnicienOrReadOnly
from .serializers import (
    EquipementSerializer,
    EtablissementSerializer,
    PanneSerializer,
    RegisterSerializer,
    SwitchSerializer,
    UserSerializer,
)

User = get_user_model()


class MyTokenObtainPairView(TokenObtainPairView):
    """Standard JWT login: returns access + refresh tokens."""
    pass


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    return Response(UserSerializer(request.user).data)


class RegisterView(APIView):
    """Inscription publique. Le visiteur choisit librement son rôle
    (Administrateur, Technicien, Utilisateur) — voir cahier des charges §5.
    Retourne directement des tokens JWT pour connecter l'utilisateur."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "user": UserSerializer(user).data,
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_201_CREATED,
        )

class CheckUserRoleView(APIView):
    """Étape 1 du mot de passe oublié : identifie le rôle pour savoir
    quelle donnée de vérification demander à l'étape suivante."""

    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get("username", "").strip()
        try:
            user = User.objects.get(username__iexact=username)
        except User.DoesNotExist:
            return Response({"detail": "Aucun compte ne correspond à cet identifiant."}, status=404)
        return Response({"role": user.role})


class PasswordResetConfirmView(APIView):
    """Étape 2 du mot de passe oublié : vérifie la donnée propre au rôle
    (code de sécurité pour Admin/Technicien, téléphone pour Utilisateur)
    puis réinitialise le mot de passe."""

    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get("username", "").strip()
        verification = request.data.get("verification", "").strip()
        new_password = request.data.get("new_password", "")
        new_password2 = request.data.get("new_password2", "")

        if len(new_password) < 6:
            return Response({"new_password": "6 caractères minimum."}, status=400)
        if new_password != new_password2:
            return Response({"new_password2": "Les mots de passe ne correspondent pas."}, status=400)

        try:
            user = User.objects.get(username__iexact=username)
        except User.DoesNotExist:
            return Response({"detail": "Aucun compte ne correspond à cet identifiant."}, status=404)

        expected = user.code_securite if user.role in ("ADMIN", "TECHNICIEN") else user.telephone
        if not expected or verification != expected:
            return Response({"verification": "La donnée de vérification ne correspond pas."}, status=400)

        user.set_password(new_password)
        user.save()
        return Response({"detail": "Mot de passe réinitialisé avec succès."})

class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by("last_name", "first_name")
    serializer_class = UserSerializer
    permission_classes = [IsAdmin]
    filter_backends = [filters.SearchFilter]
    search_fields = ["username", "first_name", "last_name", "email", "fonction"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [IsAuthenticated()]
        return super().get_permissions()


class EtablissementViewSet(viewsets.ModelViewSet):
    queryset = Etablissement.objects.all().order_by("nom")
    serializer_class = EtablissementSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [filters.SearchFilter]
    search_fields = ["nom", "description", "localisation"]

    @action(detail=False, methods=["get"])
    def export(self, request):
        fmt = request.query_params.get("filetype", "xlsx")
        queryset = self.filter_queryset(self.get_queryset())
        headers = ["Nom", "Localisation", "Description", "Équipements", "Switches"]
        rows = [
            [et.nom, et.localisation, et.description, et.equipements.count(), et.switches.count()]
            for et in queryset
        ]
        if fmt == "pdf":
            return export_to_pdf("Établissements", headers, rows, "etablissements")
        return export_to_xlsx("Établissements", headers, rows, "etablissements")


class EquipementViewSet(viewsets.ModelViewSet):
    queryset = Equipement.objects.all().order_by("-created_at")
    serializer_class = EquipementSerializer
    permission_classes = [IsAdminOrTechnicienOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["etat", "etablissement", "responsable"]
    search_fields = ["nom", "numero_serie", "marque", "modele", "emplacement"]

    @action(detail=False, methods=["get"])
    def export(self, request):
        fmt = request.query_params.get("filetype", "xlsx")
        queryset = self.filter_queryset(self.get_queryset())
        headers = ["Nom", "N° de série", "Marque", "Modèle", "Mise en service", "Emplacement", "État", "Établissement", "Responsable"]
        rows = [
            [
                eq.nom, eq.numero_serie, eq.marque, eq.modele, eq.date_mise_en_service,
                eq.emplacement, eq.get_etat_display(),
                eq.etablissement.nom if eq.etablissement else "",
                f"{eq.responsable.first_name} {eq.responsable.last_name}".strip() if eq.responsable else "",
            ]
            for eq in queryset
        ]
        if fmt == "pdf":
            return export_to_pdf("Équipements", headers, rows, "equipements")
        return export_to_xlsx("Équipements", headers, rows, "equipements")


class SwitchViewSet(viewsets.ModelViewSet):
    queryset = Switch.objects.all().order_by("-created_at")
    serializer_class = SwitchSerializer
    permission_classes = [IsAdminOrTechnicienOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["etat", "etablissement"]
    search_fields = ["nom", "adresse_ip", "emplacement"]

    @action(detail=False, methods=["get"])
    def export(self, request):
        fmt = request.query_params.get("filetype", "xlsx")
        queryset = self.filter_queryset(self.get_queryset())
        headers = ["Nom", "Adresse IP", "Emplacement", "Ports", "État", "Établissement"]
        rows = [
            [sw.nom, sw.adresse_ip, sw.emplacement, sw.nombre_ports, sw.get_etat_display(),
             sw.etablissement.nom if sw.etablissement else ""]
            for sw in queryset
        ]
        if fmt == "pdf":
            return export_to_pdf("Switches", headers, rows, "switches")
        return export_to_xlsx("Switches", headers, rows, "switches")


class PanneViewSet(viewsets.ModelViewSet):
    queryset = Panne.objects.all().order_by("-date_panne")
    serializer_class = PanneSerializer
    permission_classes = [IsAdminOrTechnicienOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["statut", "type_panne", "equipement"]
    search_fields = ["description", "equipement__nom", "equipement__numero_serie"]

    def perform_create(self, serializer):
        serializer.save(declaree_par=self.request.user)

    @action(detail=False, methods=["get"])
    def export(self, request):
        fmt = request.query_params.get("filetype", "xlsx")
        queryset = self.filter_queryset(self.get_queryset())
        headers = ["Équipement", "N° série", "Type", "Date panne", "Date réparation", "Statut", "Description", "Déclarée par"]
        rows = [
            [
                p.equipement.nom, p.equipement.numero_serie, p.get_type_panne_display(),
                p.date_panne, p.date_reparation, p.get_statut_display(), p.description,
                f"{p.declaree_par.first_name} {p.declaree_par.last_name}".strip() if p.declaree_par else "",
            ]
            for p in queryset
        ]
        if fmt == "pdf":
            return export_to_pdf("Pannes", headers, rows, "pannes")
        return export_to_xlsx("Pannes", headers, rows, "pannes")


class RechercheView(APIView):
    """Recherche multicritère: nom, SN, marque, utilisateur, emplacement, état."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        q = request.query_params.get("q", "").strip()
        if not q:
            return Response({"equipements": [], "switches": [], "etablissements": []})

        equipements = Equipement.objects.filter(
            Q(nom__icontains=q)
            | Q(numero_serie__icontains=q)
            | Q(marque__icontains=q)
            | Q(emplacement__icontains=q)
            | Q(etat__icontains=q)
            | Q(responsable__first_name__icontains=q)
            | Q(responsable__last_name__icontains=q)
            | Q(responsable__username__icontains=q)
        ).distinct()[:50]

        switches = Switch.objects.filter(
            Q(nom__icontains=q) | Q(adresse_ip__icontains=q) | Q(emplacement__icontains=q)
        )[:50]

        etablissements = Etablissement.objects.filter(
            Q(nom__icontains=q) | Q(localisation__icontains=q)
        )[:50]

        return Response({
            "equipements": EquipementSerializer(equipements, many=True).data,
            "switches": SwitchSerializer(switches, many=True).data,
            "etablissements": EtablissementSerializer(etablissements, many=True).data,
        })


class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        total_equipements = Equipement.objects.count()
        actifs = Equipement.objects.filter(etat="EN_SERVICE").count()
        en_panne = Equipement.objects.filter(etat="EN_PANNE").count()
        nb_switches = Switch.objects.count()
        nb_utilisateurs = User.objects.count()
        nb_pannes = Panne.objects.count()

        dernieres_interventions = PanneSerializer(
            Panne.objects.order_by("-created_at")[:5], many=True
        ).data

        repartition_etat = list(
            Equipement.objects.values("etat").annotate(total=Count("id")).order_by("etat")
        )

        return Response({
            "total_equipements": total_equipements,
            "equipements_actifs": actifs,
            "equipements_en_panne": en_panne,
            "nb_switches": nb_switches,
            "nb_utilisateurs": nb_utilisateurs,
            "nb_pannes": nb_pannes,
            "dernieres_interventions": dernieres_interventions,
            "repartition_etat": repartition_etat,
        })


class StatistiquesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        date_debut = request.query_params.get("date_debut")
        date_fin = request.query_params.get("date_fin")

        pannes_qs = Panne.objects.all()
        equipements_qs = Equipement.objects.all()

        if date_debut:
            pannes_qs = pannes_qs.filter(date_panne__gte=date_debut)
            equipements_qs = equipements_qs.filter(date_mise_en_service__gte=date_debut)
        if date_fin:
            pannes_qs = pannes_qs.filter(date_panne__lte=date_fin)
            equipements_qs = equipements_qs.filter(date_mise_en_service__lte=date_fin)

        nb_pannes_periode = pannes_qs.count()
        nb_equipements_installes = equipements_qs.count()

        equipements_plus_en_panne = list(
            pannes_qs.values("equipement__id", "equipement__nom", "equipement__numero_serie")
            .annotate(total=Count("id"))
            .order_by("-total")[:10]
        )

        repartition_etablissement = list(
            Equipement.objects.values("etablissement__nom")
            .annotate(total=Count("id"))
            .order_by("-total")
        )

        total_equipements = Equipement.objects.count()
        hors_service = Equipement.objects.filter(etat="HORS_SERVICE").count()
        taux_disponibilite = 0
        if total_equipements > 0:
            taux_disponibilite = round(100 * (total_equipements - hors_service) / total_equipements, 2)

        pannes_par_statut = list(
            pannes_qs.values("statut").annotate(total=Count("id")).order_by("statut")
        )

        return Response({
            "nb_pannes_periode": nb_pannes_periode,
            "nb_equipements_installes": nb_equipements_installes,
            "equipements_plus_en_panne": equipements_plus_en_panne,
            "repartition_etablissement": repartition_etablissement,
            "taux_disponibilite": taux_disponibilite,
            "pannes_par_statut": pannes_par_statut,
        })