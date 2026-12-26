from storage_control.services.yozhik_eternity_keeper import list_eternity_messages, yozhik_move_to_eternity
from django.shortcuts import redirect, render
from storage_control.models import KeyChangeAuditLog, PortalComposerProfile

def search_eternity_vault(query: str = "", include_active: bool = False) -> list[dict]:
    q = (query or "").strip().lower()
    results = []
    for prof in PortalComposerProfile.objects.order_by("-id")[:200]:
        logs = list(
            KeyChangeAuditLog.objects.filter(scope=f"eternity_vault_{prof.id}").order_by("-id")
        )
        state_log = next(
            (lg for lg in logs if lg.action in ("VAULT_ARCHIVED", "VAULT_RESTORED")),
            None,
        )
        archived = bool(state_log and state_log.action == "VAULT_ARCHIVED")
        if not archived and not include_active:
            continue

        files = [
            lg.new_alias
            for lg in logs
            if lg.action == "VAULT_RESTORED" and lg.new_alias
        ]
        intake_logs = list(
            KeyChangeAuditLog.objects.filter(
                action="EXTERNAL_CLIENT_9_WAGONS_DONE",
                canonical_key=f"CLIENT-{prof.id}",
            ).order_by("-id")[:3]
        )
        files.extend(lg.old_alias for lg in intake_logs if lg.old_alias)

        comments = [
            lg.new_alias
            for lg in logs
            if lg.action in ("VAULT_ARCHIVED", "VAULT_REANALYZED") and lg.new_alias
        ]
        comments.extend(
            lg.old_alias
            for lg in logs
            if lg.action == "VAULT_REANALYZED" and lg.old_alias
        )

        haystack = " ".join([prof.customer_name or "", *files, *comments]).lower()
        if q and q not in haystack:
            continue

        results.append({
            "id": prof.id,
            "name": prof.customer_name,
            "archived": archived,
            "files": list(dict.fromkeys(files))[:4],
            "comments": list(dict.fromkeys(comments))[:4],
        })
    return results

def eternity_portal_view(request):
    from storage_control.services.eternity_vault import archive_object, restore_and_reanalyze

    if request.method == "POST":
        cid = int(request.POST.get("client_id") or 0)
        act = (request.POST.get("vault_action") or "").strip()
        if cid > 0 and act == "restore":
            prof = PortalComposerProfile.objects.filter(id=cid).first()
            restore_and_reanalyze(
                cid,
                prof.customer_name if prof else f"Объект #{cid}",
                uploaded_file=request.FILES.get("vault_pdf"),
                note=request.POST.get("comment") or "",
            )
            return redirect(f"/manager-project/?client_id={cid}")
        if cid > 0 and act == "yozhik_keep":
            yozhik_move_to_eternity(cid, request.POST.get("kind") or "видеопослание", request.POST.get("comment") or "", request.FILES.get("vault_pdf"))
            return redirect("/eternity/?all=1")
        if cid > 0 and act == "archive":
            archive_object(cid, request.POST.get("comment") or "Убрано в вечность")
            return redirect("/eternity/")

    q = (request.GET.get("q") or "").strip()
    show_all = request.GET.get("all") == "1"
    rows = search_eternity_vault(query=q, include_active=show_all)
    return render(
        request,
        "eternity_portal.html",
        {"q": q, "show_all": show_all, "rows": rows},
    )
