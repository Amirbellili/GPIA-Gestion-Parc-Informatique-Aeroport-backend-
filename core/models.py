import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Administrateur"
        TECHNICIEN = "TECHNICIEN", "Technicien"
        UTILISATEUR = "UTILISATEUR", "Utilisateur"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.UTILISATEUR)
    fonction = models.CharField(max_length=100, blank=True, default="")
    telephone = models.CharField(max_length=30, blank=True, default="")
    code_securite = models.CharField(
        max_length=50, blank=True, default="",
        help_text="Donnée de vérification pour la réinitialisation du mot de passe "
                   "(code admin, numéro de badge technicien...).",
    )

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.role})"


class Etablissement(models.Model):
    nom = models.CharField(max_length=150)
    description = models.TextField(blank=True, default="")
    localisation = models.CharField(max_length=200, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nom


class Equipement(models.Model):
    class Etat(models.TextChoices):
        NEUF = "NEUF", "Neuf"
        EN_SERVICE = "EN_SERVICE", "En service"
        EN_PANNE = "EN_PANNE", "En panne"
        HORS_SERVICE = "HORS_SERVICE", "Hors service"

    nom = models.CharField(max_length=150)
    numero_serie = models.CharField(max_length=100, unique=True)
    marque = models.CharField(max_length=100, blank=True, default="")
    modele = models.CharField(max_length=100, blank=True, default="")
    date_mise_en_service = models.DateField(null=True, blank=True)
    emplacement = models.CharField(max_length=150, blank=True, default="")
    etat = models.CharField(max_length=20, choices=Etat.choices, default=Etat.NEUF)
    etablissement = models.ForeignKey(
        Etablissement, on_delete=models.SET_NULL, null=True, blank=True, related_name="equipements"
    )
    responsable = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="equipements_responsable"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.nom} ({self.numero_serie})"


class Switch(models.Model):
    class Etat(models.TextChoices):
        ACTIF = "ACTIF", "Actif"
        INACTIF = "INACTIF", "Inactif"
        EN_PANNE = "EN_PANNE", "En panne"

    nom = models.CharField(max_length=150)
    adresse_ip = models.GenericIPAddressField()
    emplacement = models.CharField(max_length=150, blank=True, default="")
    nombre_ports = models.PositiveIntegerField(default=24)
    etat = models.CharField(max_length=20, choices=Etat.choices, default=Etat.ACTIF)
    etablissement = models.ForeignKey(
        Etablissement, on_delete=models.SET_NULL, null=True, blank=True, related_name="switches"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.nom} ({self.adresse_ip})"


class Panne(models.Model):
    class Statut(models.TextChoices):
        EN_ATTENTE = "EN_ATTENTE", "En attente"
        EN_REPARATION = "EN_REPARATION", "En réparation"
        REPAREE = "REPAREE", "Réparée"

    class TypePanne(models.TextChoices):
        MATERIEL = "MATERIEL", "Matériel"
        LOGICIEL = "LOGICIEL", "Logiciel"
        RESEAU = "RESEAU", "Réseau"
        AUTRE = "AUTRE", "Autre"

    equipement = models.ForeignKey(Equipement, on_delete=models.CASCADE, related_name="pannes")
    date_panne = models.DateField()
    date_reparation = models.DateField(null=True, blank=True)
    description = models.TextField(blank=True, default="")
    type_panne = models.CharField(max_length=20, choices=TypePanne.choices, default=TypePanne.AUTRE)
    statut = models.CharField(max_length=20, choices=Statut.choices, default=Statut.EN_ATTENTE)
    declaree_par = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="pannes_declarees"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Panne #{self.id} - {self.equipement.nom}"
