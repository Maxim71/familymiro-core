from django.db import models

class ObjectStageEvent(models.Model):
    client_id = models.IntegerField(db_index=True)
    stage_action = models.CharField(max_length=40, db_index=True)
    note = models.CharField(max_length=240, blank=True, default="")
    actor = models.CharField(max_length=64, blank=True, default="staff")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        indexes = [models.Index(fields=["client_id", "created_at"])]

class NodePhotoRecord(models.Model):
    client_id = models.IntegerField(db_index=True)
    node_code = models.CharField(max_length=48, blank=True, default="GENERAL", db_index=True)
    filename = models.CharField(max_length=180)
    caption = models.CharField(max_length=200, blank=True, default="")
    uploaded_by = models.CharField(max_length=64, blank=True, default="prorab")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        indexes = [models.Index(fields=["client_id", "node_code"])]

class OcrJob(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "В очереди"),
        ("RUNNING", "В работе"),
        ("DONE", "Готово"),
        ("FAILED", "Ошибка"),
    ]
    client_id = models.IntegerField(db_index=True)
    file_path = models.CharField(max_length=320)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="PENDING", db_index=True)
    pages_processed = models.IntegerField(default=0)
    result_summary = models.TextField(blank=True, default="")
    error_text = models.CharField(max_length=240, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    finished_at = models.DateTimeField(null=True, blank=True)

class EdoEnvelope(models.Model):
    PROVIDER_CHOICES = [
        ("DIADOC", "Контур.Диадок"),
        ("SBIS", "СБИС (Saby)"),
    ]
    client_id = models.IntegerField(db_index=True)
    provider = models.CharField(max_length=16, choices=PROVIDER_CHOICES, default="DIADOC")
    doc_kind = models.CharField(max_length=32, default="AOSR")
    recipient_inn = models.CharField(max_length=16, blank=True, default="")
    status = models.CharField(max_length=24, default="QUEUED_DRY_RUN", db_index=True)
    external_id = models.CharField(max_length=96, blank=True, default="")
    payload_json = models.TextField(blank=True, default="{}")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
