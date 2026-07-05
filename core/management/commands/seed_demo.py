import random
from datetime import date, timedelta

from django.core.management.base import BaseCommand

from core.models import Equipement, Etablissement, Panne, Switch, User


class Command(BaseCommand):
    help = "Crée des données de démonstration pour GPIA."

    def handle(self, *args, **options):
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser(
                username="admin", email="admin@gpia-aeroport.tn", password="admin123",
                first_name="Sami", last_name="Bel Haj", role="ADMIN", fonction="Responsable SI",
            )
            self.stdout.write(self.style.SUCCESS("Superuser 'admin' / 'admin123' créé."))

        tech, _ = User.objects.get_or_create(
            username="technicien1", defaults=dict(
                email="tech1@gpia-aeroport.tn", first_name="Karim", last_name="Ayadi",
                role="TECHNICIEN", fonction="Technicien réseau",
            ),
        )
        tech.set_password("technicien123")
        tech.save()

        user1, _ = User.objects.get_or_create(
            username="utilisateur1", defaults=dict(
                email="user1@gpia-aeroport.tn", first_name="Amal", last_name="Trabelsi",
                role="UTILISATEUR", fonction="Agent d'escale",
            ),
        )
        user1.set_password("utilisateur123")
        user1.save()

        noms_etabs = [
            ("Terminal 1", "Terminal des vols internationaux", "Zone A"),
            ("Terminal 2", "Terminal des vols domestiques", "Zone B"),
            ("Tour de contrôle", "Contrôle de la circulation aérienne", "Zone C"),
            ("Administration", "Bureaux administratifs", "Bâtiment principal"),
            ("Zone fret", "Traitement du fret aérien", "Zone D"),
        ]
        etabs = []
        for nom, desc, loc in noms_etabs:
            etab, _ = Etablissement.objects.get_or_create(nom=nom, defaults=dict(description=desc, localisation=loc))
            etabs.append(etab)

        marques = ["Dell", "HP", "Lenovo", "Cisco", "Apple"]
        etats = ["NEUF", "EN_SERVICE", "EN_PANNE", "HORS_SERVICE"]
        equipements = []
        if Equipement.objects.count() == 0:
            for i in range(1, 41):
                eq = Equipement.objects.create(
                    nom=f"Poste-{i:03d}",
                    numero_serie=f"SN-{1000+i}",
                    marque=random.choice(marques),
                    modele=f"Modèle-{random.randint(1,9)}",
                    date_mise_en_service=date.today() - timedelta(days=random.randint(30, 900)),
                    emplacement=f"Bureau {random.randint(1,30)}",
                    etat=random.choice(etats),
                    etablissement=random.choice(etabs),
                    responsable=random.choice([user1, tech, None]),
                )
                equipements.append(eq)
            self.stdout.write(self.style.SUCCESS(f"{len(equipements)} équipements créés."))
        else:
            equipements = list(Equipement.objects.all())

        if Switch.objects.count() == 0:
            for i in range(1, 11):
                Switch.objects.create(
                    nom=f"SW-{i:02d}",
                    adresse_ip=f"192.168.{i}.1",
                    emplacement=f"Baie technique {i}",
                    nombre_ports=random.choice([24, 48]),
                    etat=random.choice(["ACTIF", "INACTIF", "EN_PANNE"]),
                    etablissement=random.choice(etabs),
                )
            self.stdout.write(self.style.SUCCESS("10 switches créés."))

        if Panne.objects.count() == 0:
            types_panne = ["MATERIEL", "LOGICIEL", "RESEAU", "AUTRE"]
            statuts = ["EN_ATTENTE", "EN_REPARATION", "REPAREE"]
            for eq in random.sample(equipements, min(20, len(equipements))):
                d_panne = date.today() - timedelta(days=random.randint(1, 180))
                statut = random.choice(statuts)
                Panne.objects.create(
                    equipement=eq,
                    date_panne=d_panne,
                    date_reparation=d_panne + timedelta(days=random.randint(1, 10)) if statut == "REPAREE" else None,
                    description="Panne détectée lors d'une inspection de routine.",
                    type_panne=random.choice(types_panne),
                    statut=statut,
                    declaree_par=random.choice([tech, user1]),
                )
            self.stdout.write(self.style.SUCCESS("20 pannes créées."))

        self.stdout.write(self.style.SUCCESS("Seed terminé."))
