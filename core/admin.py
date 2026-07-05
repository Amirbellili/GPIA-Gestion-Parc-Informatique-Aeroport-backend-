from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Equipement, Etablissement, Panne, Switch, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Informations GPIA", {"fields": ("role", "fonction", "telephone")}),
    )
    list_display = ["username", "first_name", "last_name", "role", "is_active"]


admin.site.register(Etablissement)
admin.site.register(Equipement)
admin.site.register(Switch)
admin.site.register(Panne)
