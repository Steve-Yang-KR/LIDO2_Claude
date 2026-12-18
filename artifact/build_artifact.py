"""Build a self-contained Claude artifact version of index.html.

The artifact runs the scenario engine in the browser (artifact/local_api.js)
instead of calling the FastAPI backend on Render. Artifact pages cannot reach
Open-Meteo, so open data comes from a saved ERA5-Land snapshot
(artifact/era5_snapshot.json) embedded in the page.

Usage:
  python artifact/build_artifact.py                     # build artifact/dist/index.html
  python artifact/build_artifact.py --refresh-snapshot  # first re-download the latest 31 days
"""

import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "index.html"
LOCAL_API = ROOT / "artifact" / "local_api.js"
SNAPSHOT = ROOT / "artifact" / "era5_snapshot.json"
OUTPUT = ROOT / "artifact" / "dist" / "index.html"
# Optional, never committed: internal Orientation content (e.g. the business plan) for the private Claude page.
PRIVATE_ORIENTATION = ROOT / "artifact" / "private" / "orientation_business.html"

LIDO_LATITUDE, LIDO_LONGITUDE = 46.3827, 11.2881
HOURLY_VARIABLES = (
    "temperature_2m", "relative_humidity_2m", "precipitation", "shortwave_radiation",
    "soil_temperature_0_to_7cm", "soil_moisture_0_to_7cm", "et0_fao_evapotranspiration", "wind_speed_10m",
)


def refresh_snapshot() -> None:
    """Save the latest 31 days of ERA5-Land (ending five days ago), using the backend's exact query."""
    end = date.today() - timedelta(days=5)
    start = end - timedelta(days=30)
    query = urlencode({
        "latitude": LIDO_LATITUDE, "longitude": LIDO_LONGITUDE,
        "start_date": start.isoformat(), "end_date": end.isoformat(),
        "hourly": ",".join(HOURLY_VARIABLES), "timezone": "Europe/Rome", "models": "era5_land",
    })
    request = Request(f"https://archive-api.open-meteo.com/v1/archive?{query}", headers={"Accept": "application/json", "User-Agent": "LiDO2/2.4"})
    with urlopen(request, timeout=60) as response:  # noqa: S310 - fixed HTTPS endpoint
        raw = json.loads(response.read().decode("utf-8"))
    snapshot = {
        "meta": {
            "start": start.isoformat(), "end": end.isoformat(),
            "retrievedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "latitude": LIDO_LATITUDE, "longitude": LIDO_LONGITUDE,
        },
        "response": raw,
    }
    SNAPSHOT.write_text(json.dumps(snapshot, separators=(",", ":")), encoding="utf-8")
    print(f"Saved ERA5-Land snapshot {start} to {end}")

APPLE_MESH = "https://sketchfab.com/models/e5e1208e7e734f88b02c5f45c70f8db1/embed?autostart=1&autospin=0.15&ui_theme=dark&ui_infos=0&ui_hint=0"
VINE_MESH = "https://sketchfab.com/models/a7b3cf45d3e94e9da189da78aa7d8657/embed?autostart=1&autospin=0.12&ui_theme=dark&ui_infos=0&ui_hint=0"

# (old, new, expected count). Each must match exactly, so a change to index.html
# that breaks an assumption fails the build instead of shipping a broken page.
REPLACEMENTS = [
    # Route every API call to the in-browser engine.
    (
        "async function fetchJson(url,options){\n const requestUrl=apiUrl(url),response=await fetch(requestUrl,options);",
        "async function fetchJson(url,options){\n if(!/^https?:\\/\\//.test(url))return localApi(url,options);\n const requestUrl=apiUrl(url),response=await fetch(requestUrl,options);",
        1,
    ),
    # Status labels: there is no Python service in this build.
    ("'Python API connected'", "'In-browser engine ready'", 1),
    ("'Python API unavailable'", "'In-browser engine unavailable'", 1),
    ("'Python engine · '", "'In-browser engine · '", None),
    (
        "<b>Running:</b> live requests are being sent to the deployed Python API.",
        "<b>Running:</b> requests are being sent to the in-browser scenario engine (a JavaScript port of the Python engine).",
        1,
    ),
    # Sketchfab iframes are blocked in an artifact; don't load them, and keep the
    # mesh-only modes on the procedural renderer.
    (APPLE_MESH, "about:blank", 1),
    (VINE_MESH, "about:blank", None),
    (
        "useAppleMesh=isApple&&(mode==='realistic'||mode==='hologram'),useVineyardMesh=!isApple&&mode==='realistic'",
        "useAppleMesh=false,useVineyardMesh=false",
        1,
    ),
    (
        '<option value="realistic">Representative 3D mesh</option>',
        '<option value="realistic" disabled>Representative 3D mesh (not available here)</option>',
        1,
    ),
]

BANNER = (
    '<div id="artifactNotice" style="position:sticky;top:0;z-index:9999;background:#13342b;color:#e6f5c8;'
    'font:13px/1.45 system-ui,sans-serif;padding:8px 16px;text-align:center">'
    "Claude-hosted build · the scenario engine runs in your browser, no Render server. "
    "Open data is a saved ERA5-Land snapshot ({start} to {end}, LiDO grid cell), not a live feed. "
    "Sketchfab 3D meshes are not available here."
    "</div>"
)


# The artifact viewer blocks <a download>; route those saves through the
# `downloads` capability instead (declared on the artifact).
DOWNLOAD_SHIM = r"""
<script>
{
  const blobs = new Map();
  const createObjectURL = URL.createObjectURL.bind(URL);
  URL.createObjectURL = obj => { const url = createObjectURL(obj); if (obj instanceof Blob) blobs.set(url, obj); return url; };
  const dataUrlToBlob = href => {
    const comma = href.indexOf(','), meta = href.slice(5, comma), body = href.slice(comma + 1);
    if (!/;base64/.test(meta)) return new Blob([decodeURIComponent(body)]);
    const bin = atob(body), bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return new Blob([bytes]);
  };
  const nativeClick = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function () {
    if (!this.hasAttribute('download') || !(window.claude && window.claude.use)) return nativeClick.call(this);
    const href = this.href, filename = this.getAttribute('download') || 'lido2-export.txt';
    const data = href.startsWith('data:') ? dataUrlToBlob(href) : blobs.get(href);
    if (!data) return nativeClick.call(this);
    (async () => {
      const downloads = window.claude && window.claude.use ? await window.claude.use('downloads') : null;
      if (!downloads) { console.warn('Downloads are not available in this view.'); return; }
      try { await downloads.save({filename, data}); }
      catch (error) { if (error && error.code !== 'declined') console.warn('Save failed:', error.code || error); }
    })();
  };
}
</script>
"""


def build() -> str:
    html = SOURCE.read_text(encoding="utf-8")
    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    start, end = snapshot["meta"]["start"], snapshot["meta"]["end"]
    week_start = (date.fromisoformat(end) - timedelta(days=6)).isoformat()
    month_start = (date.fromisoformat(end) - timedelta(days=29)).isoformat()
    bounds = f' min="{start}" max="{end}"'
    replacements = REPLACEMENTS + [
        # Default date windows point at the snapshot instead of "today minus N".
        ("openEndEl.value=isoDateOffset(-5);openStartEl.value=isoDateOffset(-11);",
         f"openEndEl.value='{end}';openStartEl.value='{week_start}';", 1),
        ("analyticsEnd.value=isoDateOffset(-5);analyticsStart.value=isoDateOffset(-34);",
         f"analyticsEnd.value='{end}';analyticsStart.value='{month_start}';", 1),
        ('<input type="date" id="openStart">', f'<input type="date" id="openStart"{bounds}>', 1),
        ('<input type="date" id="openEnd">', f'<input type="date" id="openEnd"{bounds}>', 1),
        ('<input type="date" id="analyticsStart">', f'<input type="date" id="analyticsStart"{bounds}>', 1),
        ('<input type="date" id="analyticsEnd">', f'<input type="date" id="analyticsEnd"{bounds}>', 1),
    ]
    for old, new, expected in replacements:
        count = html.count(old)
        if count == 0 or (expected is not None and count != expected):
            raise SystemExit(f"Build assumption failed ({count} matches): {old[:80]!r}")
        html = html.replace(old, new)

    api = LOCAL_API.read_text(encoding="utf-8")
    api = api.replace("if (typeof module !== 'undefined') module.exports", "if (false) module.exports")
    marker = "<script>"
    first_script = html.find(marker)
    if first_script < 0:
        raise SystemExit("No <script> tag found in index.html")
    if PRIVATE_ORIENTATION.exists():
        tab, panel = PRIVATE_ORIENTATION.read_text(encoding="utf-8").split("\n<!--PANEL-->\n", 1)
        tab_anchor = '<button type="button" role="tab" data-or-tab="marketing">Marketing</button>'
        panel_anchor = '  <p class="or-source">'
        if html.count(tab_anchor) != 1 or html.count(panel_anchor) != 1:
            raise SystemExit("Build assumption failed: Orientation anchors for private content")
        html = html.replace(tab_anchor, tab_anchor + tab).replace(panel_anchor, panel + panel_anchor)
    # Optional private fragments dropped into marked slots of the public Orientation.
    for slot, name in (("nursery", "orientation_nursery.html"), ("business-model", "orientation_business_model.html"), ("lead", "orientation_lead.html")):
        fragment = PRIVATE_ORIENTATION.parent / name
        marker = f"<!-- or-private:{slot} -->"
        if fragment.exists() and html.count(marker) == 1:
            html = html.replace(marker, fragment.read_text(encoding="utf-8"))

    snapshot_js = "const ERA5_SNAPSHOT=" + json.dumps(snapshot, separators=(",", ":")).replace("<", "\\u003c") + ";\n"
    html = html[:first_script] + DOWNLOAD_SHIM + "<script>\n" + snapshot_js + api + "\n</script>\n" + html[first_script:]

    body = html.find("<body")
    body_end = html.find(">", body) + 1
    html = html[:body_end] + BANNER.format(start=start, end=end) + html[body_end:]
    return html


if __name__ == "__main__":
    if "--refresh-snapshot" in sys.argv:
        refresh_snapshot()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(build(), encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size:,} bytes)")
