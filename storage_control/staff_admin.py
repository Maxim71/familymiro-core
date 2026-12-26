from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group
from django.contrib.sessions.models import Session
from django.utils import timezone

ENGINE_GROUP = "engine_coupling_team"
User = get_user_model()


def _ensure_engine_group():
    grp, _ = Group.objects.get_or_create(name=ENGINE_GROUP)
    return grp


@admin.action(description="Выдать доступ: Двигатель Бронепоезда и Сцепка")
def grant_engine_coupling_access(modeladmin, request, queryset):
    grp = _ensure_engine_group()
    for user in queryset:
        user.is_staff = True
        user.is_active = True
        user.save(update_fields=["is_staff", "is_active"])
        user.groups.add(grp)


@admin.action(description="Отозвать доступ в штаб и завершить сессии")
def revoke_engine_coupling_access(modeladmin, request, queryset):
    grp = _ensure_engine_group()
    target_ids = {str(uid) for uid in queryset.values_list("id", flat=True)}
    for user in queryset:
        if user.is_superuser:
            continue
        user.is_staff = False
        user.save(update_fields=["is_staff"])
        user.groups.remove(grp)
    for sess in Session.objects.filter(expire_date__gte=timezone.now()):
        if str(sess.get_decoded().get("_auth_user_id")) in target_ids:
            sess.delete()


try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass


@admin.register(User)
class BronepoezdStaffAdmin(BaseUserAdmin):
    list_display = ("username", "email", "is_staff", "is_active", "engine_role", "last_login")
    list_filter = ("is_staff", "is_active", "groups")
    actions = [grant_engine_coupling_access, revoke_engine_coupling_access]

    @admin.display(description="Контур")
    def engine_role(self, obj):
        if obj.is_superuser:
            return "Суперадмин"
        if obj.groups.filter(name=ENGINE_GROUP).exists():
            return "Двигатель и Сцепка"
        return "Штаб" if obj.is_staff else "Без доступа"
