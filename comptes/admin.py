from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import JournalAudit, ProfilAgent, Utilisateur


@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):
    ordering = ['telephone']
    list_display = ['telephone', 'nom_complet', 'role', 'district']
    list_filter = ['role', 'district']
    search_fields = ['telephone', 'nom', 'prenom']
    fieldsets = ((None, {'fields': ('telephone', 'password')}),
                 ('Identité', {'fields': ('prenom', 'nom', 'postnom', 'photo', 'role', 'district')}),
                 ('Droits', {'fields': ('is_active', 'is_staff', 'is_superuser')}))
    add_fieldsets = ((None, {'classes': ('wide',), 'fields': ('telephone', 'prenom', 'nom', 'role', 'password1', 'password2')}),)


admin.site.register(ProfilAgent)


@admin.register(JournalAudit)
class JournalAdmin(admin.ModelAdmin):
    list_display = ['cree_le', 'acteur', 'action', 'objet_type', 'objet_id']
    list_filter = ['action']
    readonly_fields = [f.name for f in JournalAudit._meta.fields]

    def has_add_permission(self, request):
        return False
