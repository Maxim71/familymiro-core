import time
from django.core.management.base import BaseCommand
from storage_control.services.wagon_dispatcher import run_next_queued_job


class Command(BaseCommand):
    help = "Отдельный фоновый воркер сквозного прогона вагонов 1–9"

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("Wagon engine worker started"))
        while True:
            job = run_next_queued_job()
            if job:
                self.stdout.write(
                    f"[{job['job_id']}] doc_id={job['doc_id']} "
                    f"source={job['source']} status={job['status']}"
                )
            else:
                from storage_control.services.integration_outbox import dispatch_outbox_batch
                dispatch_outbox_batch(limit=10)
                from storage_control.services.live_bus_sync import sync_changed_docs_live
                sync_changed_docs_live()
                time.sleep(0.5)
