import os
from datetime import datetime, timezone
from django.conf import settings
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver
from storage_control.models import KeyAliasRegistry, KeyChangeAuditLog

AUDIT_FILE = os.path.join(settings.MEDIA_ROOT, "key_audit.log")

def _write_log(action: str, scope: str, canon: str, old_a: str, new_a: str) -> None:
    KeyChangeAuditLog.objects.create(action=action, scope=scope, canonical_key=canon, old_alias=old_a, new_alias=new_a)
    try:
        os.makedirs(settings.MEDIA_ROOT, exist_ok=True)
        with open(AUDIT_FILE, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now(timezone.utc).isoformat()} | {action} | [{scope}] {canon}: '{old_a}' -> '{new_a}'\n")
    except Exception:
        pass

@receiver(pre_save, sender=KeyAliasRegistry)
def _track_key_before_save(sender, instance, **kwargs):
    if instance.pk:
        prev = KeyAliasRegistry.objects.filter(pk=instance.pk).first()
        instance._prev_alias = prev.alias_key if prev else ""
    else:
        instance._prev_alias = ""

@receiver(post_save, sender=KeyAliasRegistry)
def _track_key_after_save(sender, instance, created, **kwargs):
    act = "CREATE" if created else "UPDATE"
    _write_log(act, instance.scope, instance.canonical_key, getattr(instance, "_prev_alias", ""), instance.alias_key)

@receiver(post_delete, sender=KeyAliasRegistry)
def _track_key_delete(sender, instance, **kwargs):
    _write_log("DELETE", instance.scope, instance.canonical_key, instance.alias_key, "")

def resolve_payload_keys(payload: dict, scope: str = "api") -> dict:
    out = dict(payload)
    for row in KeyAliasRegistry.objects.filter(scope=scope, is_active=True):
        if row.canonical_key in out and row.alias_key not in out:
            out[row.alias_key] = out[row.canonical_key]
        elif row.alias_key in out and row.canonical_key not in out:
            out[row.canonical_key] = out[row.alias_key]
    return out
