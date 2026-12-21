from django.contrib import admin

from .models import AuditEvent, ServiceLog, SnoopEvent


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    list_display = ("at", "action", "summary", "ip")
    list_filter = ("action", "actor_type")
    search_fields = ("summary", "actor_name", "target_name")

    def has_change_permission(self, request, obj=None):
        return False

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False  # the logs are the record of what admins did; purge_logs trims them by age


@admin.register(ServiceLog)
class ServiceLogAdmin(admin.ModelAdmin):
    list_display = ("at", "level", "logger", "message")
    list_filter = ("level",)
    search_fields = ("message", "logger")

    def has_change_permission(self, request, obj=None):
        return False

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False  # the logs are the record of what admins did; purge_logs trims them by age


@admin.register(SnoopEvent)
class SnoopEventAdmin(admin.ModelAdmin):
    list_display = ("at", "viewer_name", "character_name", "owner_name", "section", "ip")
    list_filter = ("section",)
    search_fields = ("viewer_name", "character_name", "owner_name")

    def has_change_permission(self, request, obj=None):
        return False

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False  # the logs are the record of what admins did; purge_logs trims them by age
