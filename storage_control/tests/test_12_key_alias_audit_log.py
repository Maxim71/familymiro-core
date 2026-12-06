from django.test import TestCase
from storage_control.models import KeyAliasRegistry, KeyChangeAuditLog
from storage_control.services.key_alias_resolver import resolve_payload_keys

class KeyAliasAuditLogTests(TestCase):
    def test_interchangeable_keys_and_audit_log_on_change(self):
        rec = KeyAliasRegistry.objects.create(scope="api", canonical_key="items", alias_key="cards")
        res = resolve_payload_keys({"items": [1, 2]}, scope="api")
        self.assertEqual(res["cards"], [1, 2])
        rec.alias_key = "positions"
        rec.save()
        logs = list(KeyChangeAuditLog.objects.filter(canonical_key="items").order_by("id"))
        self.assertEqual(len(logs), 2)
        self.assertEqual(logs[0].action, "CREATE")
        self.assertEqual((logs[1].action, logs[1].old_alias, logs[1].new_alias), ("UPDATE", "cards", "positions"))
