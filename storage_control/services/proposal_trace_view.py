from pathlib import Path
import asyncio
import re
from storage_control.services.live_pipeline_trace import (
    build_client_pipeline_trace,
    render_pipeline_trace_html,
)
from storage_control.services.zhuk_turtle_triton_bus import run_always_on_engine
from storage_control.site_issue_resolver import _is_stamp_line, _strip_prefix
from storage_control.models import PurchaseRequest

def build_proposal_trace_and_scroll_canvas(pid: int, name: str) -> tuple[str, str]:
    raw_rows = list(
        PurchaseRequest.objects.filter(material_name__startswith=f"[#{int(pid)} ")
        .order_by("id")[:80]
    )
    parsed_rows = []
    stamp_skipped = 0
    for r in raw_rows:
        clean = _strip_prefix(r.material_name)
        if clean and _is_stamp_line(clean):
            stamp_skipped += 1
        elif clean:
            parsed_rows.append({
                "name": clean,
                "qty": float(r.required_qty or 1.0),
                "unit": r.unit or "шт.",
            })

    m_sc = re.search(r"M\s*(1\s*:\s*\d+)", name or "")
    scale = m_sc.group(1).replace(" ", "") if m_sc else "1:20"
    lines = [name] + [f"{x['name']} {x['qty']} {x['unit']}" for x in parsed_rows]
    bus = asyncio.run(run_always_on_engine(pid, name, lines, name, scale))
    trace_html = render_pipeline_trace_html(
        build_client_pipeline_trace(pid, name, parsed_rows, stamp_skipped, bus)
    )

    axes_x = "".join(
        f"<line x1='{60 + i * 52}' y1='26' x2='{60 + i * 52}' y2='255' stroke='#cbd5e1' stroke-dasharray='4,4'/>"
        f"<circle cx='{60 + i * 52}' cy='18' r='9' fill='#fff' stroke='#334155'/>"
        f"<text x='{60 + i * 52}' y='22' text-anchor='middle' font-size='9' fill='#0f172a' font-family='system-ui'>{i + 1}</text>"
        for i in range(17)
    )
    scroll_canvas_html = f"""
    <div style="background:#fff;border:1px solid #cbd5e1;border-radius:14px;padding:14px;margin-bottom:16px;">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
        <b style="font-size:12px;color:#0369a1;">ЧЕРЕПАХА · СКРОЛЛ И ЗУМ ПЛАНА ПО ОСЯМ 1–17 / А–Е (M {scale})</b>
        <div style="display:flex;gap:6px;">
          <button type="button" onclick="setTurtleZoom(0.8)" style="padding:4px 9px;border:1px solid #cbd5e1;border-radius:6px;background:#f8fafc;cursor:pointer;font-size:11px;">80%</button>
          <button type="button" onclick="setTurtleZoom(1.0)" style="padding:4px 9px;border:1px solid #cbd5e1;border-radius:6px;background:#f8fafc;cursor:pointer;font-size:11px;">100%</button>
          <button type="button" onclick="setTurtleZoom(1.5)" style="padding:4px 9px;border:1px solid #cbd5e1;border-radius:6px;background:#f8fafc;cursor:pointer;font-size:11px;">150%</button>
          <button type="button" onclick="setTurtleZoom(2.0)" style="padding:4px 9px;border:1px solid #cbd5e1;border-radius:6px;background:#f8fafc;cursor:pointer;font-size:11px;">200%</button>
        </div>
      </div>
      <div id="turtleViewport" style="width:100%;height:240px;overflow:auto;border:1px solid #e2e8f0;border-radius:10px;background:#f8fafc;cursor:grab;">
        <svg id="turtleSvg" width="960" height="280" viewBox="0 0 960 280" style="transform-origin:0 0;transition:transform 0.12s ease;">
          {axes_x}
          <rect x="60" y="54" width="832" height="176" fill="#e0f2fe55" stroke="#0f172a" stroke-width="2.5"/>
          <line x1="60" y1="118" x2="892" y2="118" stroke="#0284c7" stroke-width="2"/>
          <line x1="60" y1="166" x2="892" y2="166" stroke="#d97706" stroke-width="2"/>
          <text x="72" y="47" font-size="11" font-weight="700" fill="#0f172a" font-family="system-ui">План перемычек / КЖ · Бетон {bus['zhuk']['concrete_grade']}: {bus['triton']['concrete_order_m3']} м³ · Арматура: {bus['triton']['rebar_order_kg']} кг</text>
        </svg>
      </div>
      <script>
        function setTurtleZoom(z) {{
          var svg = document.getElementById("turtleSvg");
          if (svg) svg.style.transform = "scale(" + z + ")";
        }}
        (function() {{
          var vp = document.getElementById("turtleViewport");
          if (!vp) return;
          var down = false, sx = 0, sy = 0, sl = 0, st = 0;
          vp.addEventListener("mousedown", function(e) {{ down = true; sx = e.pageX; sy = e.pageY; sl = vp.scrollLeft; st = vp.scrollTop; vp.style.cursor = "grabbing"; }});
          window.addEventListener("mouseup", function() {{ down = false; vp.style.cursor = "grab"; }});
          vp.addEventListener("mousemove", function(e) {{ if (!down) return; vp.scrollLeft = sl - (e.pageX - sx); vp.scrollTop = st - (e.pageY - sy); }});
        }})();
      </script>
    </div>"""
    return trace_html, scroll_canvas_html
