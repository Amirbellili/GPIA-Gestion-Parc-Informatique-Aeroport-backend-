from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Equipement, Etablissement, Panne, Switch

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False)
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "username", "first_name", "last_name", "email",
            "role", "fonction", "telephone", "password", "full_name",
            "is_active", "date_joined",
        ]
        read_only_fields = ["date_joined"]

    def get_full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}".strip() or obj.username

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        user = User(**validated_data)
        user.set_password(password or User.objects.make_random_password())
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    password2 = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = [
            "id", "username", "first_name", "last_name", "email",
            "role", "fonction", "telephone", "code_securite", "password", "password2",
        ]

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("Ce nom d'utilisateur est déjà pris.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs.pop("password2"):
            raise serializers.ValidationError({"password2": "Les mots de passe ne correspondent pas."})

        role = attrs.get("role")
        if role in ("ADMIN", "TECHNICIEN") and not attrs.get("code_securite"):
            label = "Code d'autorisation administrateur" if role == "ADMIN" else "Numéro de badge technicien"
            raise serializers.ValidationError({"code_securite": f"{label} requis pour ce rôle."})
        if role == "UTILISATEUR" and not attrs.get("telephone"):
            raise serializers.ValidationError({"telephone": "Le numéro de téléphone est requis pour ce rôle."})

        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user

class EtablissementSerializer(serializers.ModelSerializer):
    nb_equipements = serializers.SerializerMethodField()
    nb_switches = serializers.SerializerMethodField()

    class Meta:
        model = Etablissement
        fields = ["id", "nom", "description", "localisation", "created_at", "nb_equipements", "nb_switches"]

    def get_nb_equipements(self, obj):
        return obj.equipements.count()

    def get_nb_switches(self, obj):
        return obj.switches.count()


class EquipementSerializer(serializers.ModelSerializer):
    etablissement_nom = serializers.CharField(source="etablissement.nom", read_only=True, default=None)
    responsable_nom = serializers.SerializerMethodField()
    nb_pannes = serializers.SerializerMethodField()

    class Meta:
        model = Equipement
        fields = [
            "id", "nom", "numero_serie", "marque", "modele", "date_mise_en_service",
            "emplacement", "etat", "etablissement", "etablissement_nom",
            "responsable", "responsable_nom", "nb_pannes", "created_at", "updated_at",
        ]

    def get_responsable_nom(self, obj):
        if obj.responsable:
            return f"{obj.responsable.first_name} {obj.responsable.last_name}".strip() or obj.responsable.username
        return None

    def get_nb_pannes(self, obj):
        return obj.pannes.count()


class SwitchSerializer(serializers.ModelSerializer):
    etablissement_nom = serializers.CharField(source="etablissement.nom", read_only=True, default=None)

    class Meta:
        model = Switch
        fields = [
            "id", "nom", "adresse_ip", "emplacement", "nombre_ports",
            "etat", "etablissement", "etablissement_nom", "created_at",
        ]


class PanneSerializer(serializers.ModelSerializer):
    equipement_nom = serializers.CharField(source="equipement.nom", read_only=True)
    equipement_sn = serializers.CharField(source="equipement.numero_serie", read_only=True)
    declaree_par_nom = serializers.SerializerMethodField()

    class Meta:
        model = Panne
        fields = [
            "id", "equipement", "equipement_nom", "equipement_sn", "date_panne",
            "date_reparation", "description", "type_panne", "statut",
            "declaree_par", "declaree_par_nom", "created_at",
        ]

    def get_declaree_par_nom(self, obj):
        if obj.declaree_par:
            return f"{obj.declaree_par.first_name} {obj.declaree_par.last_name}".strip() or obj.declaree_par.username
        return None
