import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app import app, parse_sketchfab_oembed


class ApiValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app)

    def test_health_endpoint_reports_ready(self) -> None:
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        self.assertTrue(response.json()["index_available"])

    def test_homepage_exposes_data_trust_center(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Data Trust Center", response.text)
        self.assertIn("trustMetadata", response.text)
        self.assertIn("renderDataTrust", response.text)

    def test_homepage_exposes_sensor_comparison_workspace(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Open Data vs Sensor Comparison", response.text)
        self.assertIn("parseSensorCsv", response.text)
        self.assertIn("Synthetic demo", response.text)

    def test_homepage_exposes_spatial_field_twin(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Apple Orchard & Vineyard Field Twin", response.text)
        self.assertIn("renderSpatialField", response.text)
        self.assertIn("Conceptual layout", response.text)

    def test_homepage_exposes_pilot_manager(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Experiment & Pilot Manager", response.text)
        self.assertIn("PILOT_STORAGE_KEY", response.text)
        self.assertIn("Export JSON", response.text)

    def test_homepage_exposes_monthly_field_yield_analytics(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Apple & Vineyard Field and Yield Analytics", response.text)
        self.assertIn("yieldTrend", response.text)
        self.assertIn("Model forecast", response.text)

    @patch("app.get_environmental_data")
    def test_open_data_endpoint_accepts_coordinates(self, mocked) -> None:
        mocked.return_value = {"series": [], "location": {"latitude": 46.4, "longitude": 11.3}}
        response = self.client.get("/api/open-data/environment?days=7&latitude=46.4&longitude=11.3")
        self.assertEqual(response.status_code, 200)
        kwargs = mocked.call_args.kwargs
        self.assertEqual(kwargs["latitude"], 46.4)
        self.assertEqual(kwargs["longitude"], 11.3)

    def test_scientific_chart_controls_are_served(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("scientificTooltip", response.text)
        self.assertIn("chartScale", response.text)
        self.assertIn("Export CSV", response.text)
        self.assertIn('data-export-svg="appleEnvChart"', response.text)
        self.assertIn("Crop-specific range", response.text)

    def test_open_data_replay_controls_are_served(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("OPEN-DATA REPLAY", response.text)
        self.assertIn("Not a live LiDO sensor feed", response.text)
        self.assertIn('id="replayPlay"', response.text)
        self.assertIn('id="replayPause"', response.text)
        self.assertIn('id="replaySpeed"', response.text)
        self.assertIn("renderReplayFrame", response.text)

    def test_smooth_replay_animation_is_served(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("interpolateReplayDay", response.text)
        self.assertIn("requestAnimationFrame", response.text)
        self.assertIn("SMOOTH REPLAY", response.text)
        self.assertIn("domainDays=days", response.text)

    def test_crop_specific_phenology_models_are_served(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("CROP_GROWTH_MODELS", response.text)
        self.assertIn("cropPhenology", response.text)
        self.assertIn("Fruit enlargement", response.text)
        self.assertIn("Véraison", response.text)
        self.assertIn("baseTemperature:4", response.text)
        self.assertIn("baseTemperature:10", response.text)
        self.assertIn("Quality index", response.text)

    def test_interactive_3d_crop_twin_is_served(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn('data-view="crop3d"', response.text)
        self.assertIn('id="cropTwinCanvas"', response.text)
        self.assertIn("renderCropTwin", response.text)
        self.assertIn("drawAppleTwin", response.text)
        self.assertIn("drawVineTwin", response.text)
        self.assertIn("NOT A LIVE LiDO SENSOR TWIN", response.text)
        self.assertIn('id="cropTwinHorizon"', response.text)

    def test_representative_hologram_tree_modes_are_served(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("REPRESENTATIVE APPLE-TREE MODEL", response.text)
        self.assertIn('id="cropTwinMode"', response.text)
        self.assertIn('id="cropTwinDetail"', response.text)
        self.assertIn("drawAppleDetail", response.text)
        self.assertIn("Hologram", response.text)
        self.assertIn("Point cloud", response.text)
        self.assertIn("NOT A LiDO FIELD SCAN", response.text)

    def test_detailed_mesh_hologram_renderer_is_served(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn('id="cropMeshFrame"', response.text)
        self.assertIn("e5e1208e7e734f88b02c5f45c70f8db1", response.text)
        self.assertIn("67.6k-triangle CC BY mesh", response.text)
        self.assertIn("Apple Tree by rhcreations", response.text)
        self.assertIn("syncCropMeshMode", response.text)
        self.assertIn("procedural fallback", response.text)

    def test_mesh_viewer_is_not_blocked_by_load_event(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(".twin3d-stage.mesh-mode .crop-mesh-frame", response.text)
        self.assertNotIn(".mesh-ready.mesh-mode", response.text)
        self.assertIn('loading="eager"', response.text)
        self.assertIn("MESH VIEWER ACTIVE", response.text)


    def test_apple_training_system_twin_is_served(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn('id="appleTwinCultivar"', response.text)
        self.assertIn('id="appleTwinRootstock"', response.text)
        self.assertIn('id="appleTwinTraining"', response.text)
        self.assertIn('id="appleTwinAge"', response.text)
        self.assertIn("drawTrainingAppleTwin", response.text)
        self.assertIn("Tall Spindle", response.text)
        self.assertIn("Biaxis / Fruiting Wall", response.text)
        self.assertIn("PARAMETRIC TRAINING SYSTEM", response.text)

    def test_scientifically_refined_apple_architecture_is_served(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("rowSpacing", response.text)
        self.assertIn("fruitLoad", response.text)
        self.assertIn("exactly 2 leaders", response.text)
        self.assertIn("No crop", response.text)
        self.assertIn("Managed full crop", response.text)
        self.assertIn("rootSpread", response.text)
        self.assertIn("flat two-leader wall", response.text)

    def test_apple_factors_are_connected_to_parametric_mode(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn('id="factorLinkNotice"', response.text)
        self.assertIn('id="appleFactorImpact"', response.text)
        self.assertIn("ensureParametricTwin", response.text)
        self.assertIn("Fixed representative mesh", response.text)
        self.assertIn("Display automatically switched", response.text)
        self.assertIn("Live factor connection", response.text)
        self.assertIn("Current selection:", response.text)

    def test_viticulture_meeting_mode_is_the_default(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Laimburg viticulture discussion mode", response.text)
        self.assertIn('<option value="vineyard" selected>Vineyard</option>', response.text)
        self.assertIn('id="vineyardTwinCultivar"', response.text)
        self.assertIn('id="vineyardTwinBlock"', response.text)
        self.assertIn('id="vineyardTwinStage"', response.text)
        self.assertIn("Chardonnay · representative", response.text)
        self.assertIn("LAIMBURG / LiDO DATA — NOT CONNECTED", response.text)
        self.assertIn("VINEYARD PARAMETRIC TWIN", response.text)
        self.assertIn("syncCropControlVisibility", response.text)
        self.assertIn("VINEYARD_CULTIVARS", response.text)
        self.assertIn("VINEYARD_STAGES", response.text)

    def test_responsive_vineyard_hologram_is_served(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Responsive Hologram Twin", response.text)
        self.assertIn("drawVineHologramDetail", response.text)
        self.assertIn("VINEYARD HOLOGRAM LIVE", response.text)
        self.assertIn("Responsive Vineyard Hologram", response.text)
        self.assertIn("cropTwinCrop.value==='apple'&&cropTwinMode.value==='hologram'", response.text)
        self.assertIn("particles=cropTwinDetail.value", response.text)

    def test_vineyard_hologram_intelligence_layers_are_served(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn('id="vineyardIntelligence"', response.text)
        self.assertIn('id="vineIntelligenceCanvas"', response.text)
        self.assertIn('id="vineGrowthCanvas"', response.text)
        self.assertIn("Vineyard Hologram Intelligence Layers", response.text)
        self.assertIn("renderVineyardIntelligence", response.text)
        self.assertIn("vineLayerState", response.text)
        self.assertIn('data-vine-layer="soil"', response.text)
        self.assertIn('data-vine-layer="clusters"', response.text)
        self.assertIn("WAITING FOR LAIMBURG DATA", response.text)
        self.assertIn("DATA NOT CONNECTED · REPRESENTATIVE MODEL", response.text)

    def test_sidebar_is_independently_scrollable(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("overflow-y:auto", response.text)
        self.assertIn("overscroll-behavior:contain", response.text)
        self.assertIn("scrollbar-gutter:stable", response.text)
        self.assertIn(".sidebar::-webkit-scrollbar-thumb", response.text)
        self.assertIn("overflow-y:visible", response.text)

    def test_detailed_spatial_vineyard_hologram_is_served(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("drawDetailedVine", response.text)
        self.assertIn("vineLeaf", response.text)
        self.assertIn("vineCluster", response.text)
        self.assertIn("sizeTwinCanvas(vineIntelligenceCanvas,430)", response.text)
        self.assertIn("rgba(89,63,38,.46)", response.text)
        self.assertIn("scanY=(twinClock*.04)%ch", response.text)
        self.assertIn("bezierCurveTo", response.text)

    def test_vineyard_sketchfab_model_connection_is_served(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn('id="vineyardMeshFrame"', response.text)
        self.assertIn("a7b3cf45d3e94e9da189da78aa7d8657/embed", response.text)
        self.assertIn('data-resolved="true"', response.text)
        self.assertIn("Vineyard by Buncic on Sketchfab", response.text)
        self.assertIn("reloadVineyardSketchfabModel", response.text)
        self.assertNotIn("resolveVineyardSketchfabModel", response.text)
        self.assertNotIn("fetch('/api/models/vineyard-sketchfab'", response.text)
        self.assertIn("active-mesh-frame", response.text)
        self.assertIn("VINEYARD 3D MODEL ACTIVE", response.text)
        self.assertIn("creator and licence shown by Sketchfab", response.text)
        self.assertIn("vineyard-mesh-failed", response.text)
        self.assertIn('id="retryVineyardModel"', response.text)

    def test_sketchfab_oembed_parser_accepts_protocol_relative_embed(self) -> None:
        payload = {
            "html": '<iframe src="//sketchfab.com/models/example/embed?foo=bar"></iframe>',
            "title": "Vineyard",
            "author_name": "Example",
        }

        resolved = parse_sketchfab_oembed(payload)

        self.assertTrue(resolved["embed_url"].startswith("https://sketchfab.com/"))
        self.assertIn("/embed", resolved["embed_url"])
        self.assertIn("autostart=1", resolved["embed_url"])
        self.assertEqual(resolved["title"], "Vineyard")

    def test_sketchfab_oembed_parser_rejects_untrusted_host(self) -> None:
        with self.assertRaises(ValueError):
            parse_sketchfab_oembed({"html": '<iframe src="https://example.com/models/x/embed"></iframe>'})

    @patch("app.resolve_vineyard_sketchfab_embed", new_callable=AsyncMock)
    def test_vineyard_model_resolver_endpoint(self, mocked_resolver) -> None:
        mocked_resolver.return_value = {
            "embed_url": "https://sketchfab.com/models/example/embed?autostart=1",
            "source_url": "https://skfb.ly/pwWWD",
            "title": "Vineyard",
            "author_name": "Example",
            "provider_name": "Sketchfab",
        }

        response = self.client.get("/api/models/vineyard-sketchfab")

        self.assertEqual(response.status_code, 200)
        self.assertIn("/embed", response.json()["embed_url"])
        self.assertEqual(response.json()["source_url"], "https://skfb.ly/pwWWD")

    def test_default_scenario_endpoint(self) -> None:
        response = self.client.post("/api/scenarios/evaluate", json={})
        payload = response.json()

        self.assertEqual(response.status_code, 200)
        self.assertGreater(payload["quality"], 80)
        self.assertGreater(payload["yieldIndex"], 80)
        self.assertGreaterEqual(payload["confidence"], 0.7)
        self.assertEqual(payload["engineVersion"], "python-rules-v1")

    def test_camel_case_payload_is_accepted(self) -> None:
        response = self.client.post(
            "/api/scenarios/evaluate",
            json={"cropLoad": 120, "waterCost": 90, "harvestDelay": 12},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("yieldIndex", response.json())

    def test_out_of_range_payload_is_rejected(self) -> None:
        response = self.client.post(
            "/api/scenarios/evaluate",
            json={"temperature": 30},
        )

        self.assertEqual(response.status_code, 422)

    @patch("app.get_environmental_data")
    def test_open_data_endpoint_exposes_proxy_labels(self, mocked) -> None:
        mocked.return_value = {
            "source": "Open-Meteo / ERA5-Land",
            "dataType": "Reanalysis / model estimate",
            "validationStatus": "Proxy data — not validated against LiDO sensors",
            "series": [],
        }
        response = self.client.get("/api/open-data/environment?days=7")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["dataType"], "Reanalysis / model estimate")

    def test_open_data_date_range_requires_both_dates(self) -> None:
        response = self.client.get("/api/open-data/environment?start_date=2026-07-01")
        self.assertEqual(response.status_code, 422)

    def test_github_pages_uses_render_api_origin(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("location.hostname.endsWith('.github.io')", response.text)
        self.assertIn("https://lido2-api.onrender.com", response.text)
        self.assertIn("function apiUrl(path)", response.text)

    def test_render_api_allows_github_pages_origin(self) -> None:
        response = self.client.options(
            "/api/open-data/environment",
            headers={
                "Origin": "https://steve-yang-kr.github.io",
                "Access-Control-Request-Method": "GET",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers.get("access-control-allow-origin"),
            "https://steve-yang-kr.github.io",
        )


    def test_phac_soil_scenario_lab_is_served(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn('data-view="phac"', response.text)
        self.assertIn('id="phac"', response.text)
        self.assertIn("Punchbowl Haven Soil Scenario Lab", response.text)
        self.assertIn("Hyeon-ri 1004", response.text)
        self.assertIn("PHAC_SOIL", response.text)
        self.assertIn("current:5.4", response.text)
        self.assertIn("current:501", response.text)
        self.assertIn("current:2.6", response.text)
        self.assertIn("current:1.1", response.text)
        self.assertIn("1068*rate/100", response.text)
        self.assertIn("PROJECTED · NOT MEASURED", response.text)
        self.assertIn("Dolomitic lime is modelled only against pH", response.text)


    def test_phac_soil_lab_has_dedicated_scenario_kpi_comparison(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("PHAC soil impact on orchard KPIs", response.text)
        self.assertIn("phacBaseQuality", response.text)
        self.assertIn("phacBaseYield", response.text)
        self.assertIn("phacBaseWater", response.text)
        self.assertIn("phacBaseWaste", response.text)
        self.assertIn("phacBaseValue", response.text)
        self.assertIn("phacBaseConfidence", response.text)
        self.assertIn("phacImpactQuality", response.text)
        self.assertIn("phacImpactYield", response.text)
        self.assertIn("phacImpactWater", response.text)
        self.assertIn("phacImpactWaste", response.text)
        self.assertIn("phacImpactValue", response.text)
        self.assertIn("phacImpactConfidence", response.text)
        self.assertIn("Scenario baseline", response.text)
        self.assertIn("Soil Δ", response.text)
        self.assertIn("Treatment Δ", response.text)
        self.assertIn("PHAC_MEASURED_VALUES", response.text)
        self.assertIn("PHAC_NEUTRAL_SOIL", response.text)
        self.assertIn("soilDelta=neutral?null:measured", response.text)
        self.assertIn("treatmentDelta=projected?current", response.text)
        self.assertIn("PROJECTED AFTER LIME", response.text)

    def test_phac_soil_lab_has_scenario_controls_only_mode(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn('data-phac-mode="neutral"', response.text)
        self.assertIn("Scenario controls only", response.text)
        self.assertIn("SCENARIO CONTROLS ONLY", response.text)
        self.assertIn("SOIL DATA NOT APPLIED", response.text)
        self.assertIn("neutral?scenarioBaseline", response.text)
        self.assertIn("neutral?PHAC_SCENARIO_BASE_VALUES", response.text)
        self.assertIn("soilDelta=neutral?null:measured", response.text)
        self.assertIn("No Punchbowl soil-test or lime-treatment values", response.text)

    def test_scenario_lab_presets_replace_instead_of_stacking(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("function resetScenarioState()", response.text)
        self.assertIn("const p=b.dataset.preset;resetScenarioState();", response.text)

    def test_browser_previews_include_soil_chemistry(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("function scenarioSoilPenalty(s)", response.text)
        self.assertIn("const soilChemistry=scenarioSoilPenalty(state);", response.text)
        self.assertIn("const soilChemistry=scenarioSoilPenalty(s);", response.text)
        self.assertEqual(response.text.count("-soilChemistry*.65-ops"), 3)

    def test_webgl_crop_twin_is_default_with_pinned_library(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn('<option value="webgl" selected>3D model (WebGL)</option>', response.text)
        self.assertIn('id="cropTwinGL"', response.text)
        self.assertIn("https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js", response.text)
        self.assertIn("sha384-CI3ELBVUz9XQO+97x6nwMDPosPR5XvsxW2ua7N1Xeygeh1IxtgqtCkGfQY9WWdHu", response.text)
        self.assertIn("WEBGL 3D · GENERATED MODEL", response.text)
        self.assertIn("function fallback(reason)", response.text)

    def test_timeline_animation_accumulates_fractional_steps(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("position=Math.min(100,position+.22);cropTwinTime.value=position", response.text)

    def test_orientation_menu_is_served(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn('<button data-view="orientation">🎓 Orientation</button>', response.text)
        self.assertIn('<section id="orientation" class="view">', response.text)
        self.assertIn("orientation:['Orientation',", response.text)
        for tab in ("start", "company", "farm", "season", "twin", "work", "plan", "marketing"):
            self.assertIn(f'data-or-panel="{tab}"', response.text)
        self.assertIn("lido2-orientation-checks", response.text)
        # The internal business plan is only added to the private Claude build (artifact/private, not committed).
        self.assertNotIn('data-or-panel="business"', response.text)
        self.assertNotIn("Internal planning assumptions.", response.text)
        # Field twin: corrected active design, module anchors, private slots left empty in the public page.
        self.assertIn("1,183", response.text)
        for anchor in ("ft-blocks", "ft-design", "ft-plants", "ft-ops", "ft-drone", "ft-gate", "ft-demo", "ft-secretary", "ft-platform"):
            self.assertIn(f'id="{anchor}"', response.text)
        self.assertIn("<!-- or-private:nursery -->", response.text)
        # 3D terraced block map (with 2D fallback) and the private orientation-lead slot.
        self.assertIn('id="orMap3d"', response.text)
        self.assertIn('id="orMap2d" hidden', response.text)
        self.assertIn("<!-- or-private:lead -->", response.text)
        self.assertNotIn("Steve Yang", response.text)
        # Marketing tab rebuilt from the Closed Loop Marketing deck.
        for marker in ('data-mk-stage="retention"', 'data-mk-step="review"', 'id="mkOutStaff"', 'id="mkTocOut"', 'class="mk-temple"', 'class="or-table mk-src"'):
            self.assertIn(marker, response.text)
        for private in ("Unit price", "capital efficiency", "Youngsaeng"):
            self.assertNotIn(private, response.text)

    def test_drone_survey_simulation_is_served(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn('<button data-view="drone">🚁 Drone Survey</button>', response.text)
        self.assertIn('<section id="drone" class="view">', response.text)
        self.assertIn("drone:['Drone Survey',", response.text)
        # Linked to the terraced block map and the 1,183 design tree positions.
        self.assertIn("window.PB_PARCELS=DATA;", response.text)
        self.assertIn('"rows":{"positions":[[', response.text)
        self.assertLess(response.text.index("window.PB_PARCELS=DATA;"), response.text.index('<script id="droneScript">'))
        for marker in ('id="dsStage"', 'id="dsGate"', 'id="dsFly"', 'id="dsProcess"', 'data-ds-layer="ndvi"', 'data-ds-layer="delta"', 'id="dsAnalysis"'):
            self.assertIn(marker, response.text)
        # Mavic 3M camera model, flight limits and the regulatory gate before the first flight.
        self.assertIn("rgb:{label:'RGB · 4/3 CMOS, 20 MP',k:36.5,w:5280,h:3956}", response.text)
        self.assertIn("ms:{label:'Multispectral · 4 × 5 MP (G, R, RE, NIR)',k:21.6,w:2592,h:1944}", response.text)
        self.assertIn('id="dsAlt" min="30" max="120"', response.text)
        self.assertIn("MAX_WIND=12", response.text)
        self.assertIn("Drone One-Stop airspace / flight approval recorded", response.text)
        self.assertIn('<button type="button" class="or-btn" id="dsFly" disabled>', response.text)
        # Clearly simulated, tree IDs from the design, human validation before the twin is updated.
        self.assertIn("Simulation · no aircraft is controlled", response.text)
        self.assertIn("'B6-'+p[3]+'-'+String(p[4]).padStart(3,'0')", response.text)
        self.assertIn("lido2-drone-survey-1004-simulated.csv", response.text)
        self.assertIn('data-ds-v="re"', response.text)
        # Frames rendered from the drone camera: live view, gallery, zoomable viewer with RGB / NIR / NDVI bands.
        for marker in ('id="dsFeed"', 'id="dsStrip"', 'id="dsViewer"', 'id="dsVCanvas"', 'id="dsVMini"', 'data-ds-band="nir"', 'data-ds-band="ndvi"', 'id="dsVOverlay"', 'id="dsTreeCard"', 'data-ds-layer="ai"'):
            self.assertIn(marker, response.text)
        self.assertIn("capCam.setViewOffset(", response.text)
        self.assertIn("_MS_NIR.TIF", response.text)
        # Simulated AI pipeline: peer-normalised anomaly score, Gi* hotspots, explainable cause classifier.
        for marker in ("Getis-Ord Gi*", "rootstock × bank peers", "What would change this call:", "Why the model scored", "AI analyst · simulated model outputs"):
            self.assertIn(marker, response.text)
        for cause in ("water:{label:'Water stress'", "disease:{label:'Foliar disease / pest'", "nutrient:{label:'Nutrient (Mg / Ca) deficiency'", "artefact:{label:'Illumination artefact'"):
            self.assertIn(cause, response.text)

    def test_original_scenario_lab_is_not_replaced_by_phac_controls(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("phac-scenario-bridge", response.text)
        self.assertNotIn("applyPhacCurrent", response.text)
        self.assertNotIn("applyPhacLime", response.text)
        self.assertIn("Adjust field-to-market assumptions.", response.text)
        self.assertIn("Set current as baseline", response.text)

    def test_phac_soil_lab_has_independent_linked_scenario_controls(self) -> None:
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn('id="phacScenarioControls"', response.text)
        self.assertIn("PHAC_CONTROL_GROUPS", response.text)
        self.assertIn("phacScenarioState", response.text)
        self.assertIn("renderPhacScenarioControls", response.text)
        self.assertIn("PHAC_PRESETS", response.text)
        self.assertIn("resetPhacScenario", response.text)
        self.assertIn("phac-control-toolbar", response.text)
        self.assertIn("phacActiveScenario", response.text)
        self.assertIn("resetPhacScenarioState();Object.assign", response.text)
        self.assertIn("setPhacScenarioLabel(preset.label)", response.text)
        self.assertIn("phacScenarioLabel+' · standard baseline", response.text)
        self.assertIn("soilChemistry=phacSoilPenalty", response.text)


if __name__ == "__main__":
    unittest.main()
