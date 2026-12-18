/* LiDO2 in-browser API.
 * A JavaScript port of scenario_engine.py and the FastAPI routes in app.py, so the
 * page runs as a static Claude artifact with no Render backend.
 * Open-Meteo and Sketchfab cannot be reached from an artifact page (the page's
 * content security policy blocks other hosts): open data is answered from a
 * bundled ERA5-Land snapshot, and the Sketchfab route returns 503.
 */
const LOCAL_ENGINE_VERSION = 'js-rules-v1 (port of python-rules-v1)';

const SCENARIO_FIELDS = {
  crop: {literal: ['apple', 'vineyard'], def: 'apple'},
  temperature: [0, -5, 10], rain: [20, 0, 100], humidity: [65, 30, 100], vpd: [1.2, 0, 4],
  solar: [100, 40, 130], wind: [3, 0, 15],
  soil: [28, 10, 50], irrigation: [18, 0, 40], ec: [0.8, 0, 3], soil_ph: [6.25, 3.5, 9],
  organic_matter: [30, 0, 100], available_phosphorus: [250, 0, 1500], exchangeable_k: [0.45, 0, 5],
  exchangeable_ca: [5.5, 0, 30], exchangeable_mg: [1.75, 0, 15],
  soil_evidence: {literal: ['generic', 'measured', 'projected'], def: 'generic'},
  drainage: [75, 0, 100], water_cost: [100, 50, 150],
  phenology: [78, 0, 100], stress: [20, 0, 100], canopy: [72, 30, 100], crop_load: [100, 50, 140],
  maturity: [82, 40, 110], disease: [18, 0, 100], pollen_tube: [0, 0, 100],
  labor: [90, 40, 120], spray: [82, 20, 100], harvest_delay: [6, 0, 72], handling: [92, 40, 100], cooling: [6, 0, 48],
  cold: [94, 20, 100], lead: [7, 1, 30], shelf: [4, 1, 20], pack: [88, 40, 100], claims: [12, 0, 100],
  price: [100, 60, 140], energy: [100, 50, 150], carbon: [100, 50, 150], biodiversity: [68, 20, 100], waste_target: [20, 0, 50],
};

function toCamel(name) {
  const [first, ...rest] = name.split('_');
  return first + rest.map(p => p.charAt(0).toUpperCase() + p.slice(1)).join('');
}

/* Mirrors the pydantic model: camelCase aliases or snake_case names, unknown keys
 * rejected, numeric bounds enforced. Returns {value} or {errors}. */
function validateScenario(body) {
  const errors = [], value = {};
  if (body === null || typeof body !== 'object' || Array.isArray(body)) {
    return {errors: [{type: 'model_attributes_type', loc: ['body'], msg: 'Input should be a valid dictionary or object'}]};
  }
  const lookup = {};
  for (const name of Object.keys(SCENARIO_FIELDS)) { lookup[name] = name; lookup[toCamel(name)] = name; }
  const seen = {};
  for (const [key, raw] of Object.entries(body)) {
    const name = lookup[key];
    if (!name) { errors.push({type: 'extra_forbidden', loc: ['body', key], msg: 'Extra inputs are not permitted', input: raw}); continue; }
    if (name in seen) continue; // alias wins, like pydantic
    seen[name] = true;
    const spec = SCENARIO_FIELDS[name];
    if (!Array.isArray(spec)) {
      if (!spec.literal.includes(raw)) errors.push({type: 'literal_error', loc: ['body', key], msg: 'Input should be ' + spec.literal.map(v => "'" + v + "'").join(' or '), input: raw});
      else value[name] = raw;
      continue;
    }
    const num = typeof raw === 'number' ? raw : (typeof raw === 'string' && raw.trim() !== '' ? Number(raw) : NaN);
    if (typeof raw === 'boolean' || !Number.isFinite(num)) { errors.push({type: 'float_parsing', loc: ['body', key], msg: 'Input should be a valid number', input: raw}); continue; }
    if (num < spec[1]) { errors.push({type: 'greater_than_equal', loc: ['body', key], msg: 'Input should be greater than or equal to ' + spec[1], input: raw}); continue; }
    if (num > spec[2]) { errors.push({type: 'less_than_equal', loc: ['body', key], msg: 'Input should be less than or equal to ' + spec[2], input: raw}); continue; }
    value[name] = num;
  }
  if (errors.length) return {errors};
  for (const [name, spec] of Object.entries(SCENARIO_FIELDS)) {
    if (!(name in value)) value[name] = Array.isArray(spec) ? spec[0] : spec.def;
  }
  return {value};
}

/* Line-for-line port of evaluate_scenario() in scenario_engine.py. */
function evaluateScenario(s) {
  const max = Math.max, min = Math.min, abs = Math.abs;
  const climate = abs(s.temperature) * 1.3 + max(0, s.vpd - 1.2) * 7 + max(0, s.humidity - 80) * 0.25;
  const water = max(0, 28 - s.soil) * 1.1 + max(0, 18 - s.irrigation) * 0.7;
  const biology = s.stress * 0.18 + s.disease * 0.22 + abs(s.crop_load - 100) * 0.08;
  const soilChemistry =
    max(0, 6.0 - s.soil_ph) * 4
    + max(0, s.soil_ph - 6.5) * 3
    + max(0, 25 - s.organic_matter) * 0.2
    + min(2.0, max(0, s.available_phosphorus - 300) / 150)
    + min(2.0, max(0, s.exchangeable_k - 0.6) * 5)
    + max(0, 5.0 - s.exchangeable_ca)
    + max(0, 1.5 - s.exchangeable_mg) * 2
    + max(0, s.ec - 2.0) * 2;
  const operations = s.harvest_delay * 0.18 + s.cooling * 0.35 + (100 - s.handling) * 0.22 + (100 - s.cold) * 0.25;
  const chain = s.lead * 0.28 + s.shelf * 0.35 + s.claims * 0.08;

  const quality = max(35, 96 - climate - water - biology - soilChemistry * 0.65 - operations - chain * 0.35 + s.pack * 0.04);
  const yieldIndex = max(40, 104 - climate * 0.45 - water * 0.7 - biology * 0.5 - soilChemistry * 0.8 - max(0, 100 - s.labor) * 0.2);
  const waterEfficiency = max(30, 96 - abs(s.irrigation - 18) * 1.2 - max(0, s.vpd - 1.5) * 5 + (s.drainage - 75) * 0.08 - soilChemistry * 0.15);
  const wasteScore = max(2, 100 - quality + s.cooling * 0.25 + s.lead * 0.25);
  const valueIndex = max(30, quality * 0.55 + yieldIndex * 0.35 + s.price * 0.1 - max(0, s.energy - 100) * 0.08);
  const confidence = max(0.42, min(0.94,
    0.82 - (s.disease + s.stress) * 0.0015 - abs(s.temperature) * 0.006 - (s.soil_evidence === 'projected' ? 0.04 : 0)));

  const drivers = [
    ['climate', climate], ['water', water], ['plant physiology', biology],
    ['soil chemistry', soilChemistry], ['field operations', operations], ['value chain', chain],
  ];
  const dominantDrivers = drivers.slice().sort((a, b) => b[1] - a[1]).slice(0, 3).map(d => d[0]); // stable, like Python
  const wasteRisk = wasteScore < 18 ? 'Low' : wasteScore < 35 ? 'Medium' : 'High';

  return {
    quality, yieldIndex, waterEfficiency, wasteScore, wasteRisk, valueIndex, confidence,
    dominantDrivers, engineVersion: LOCAL_ENGINE_VERSION, dataSource: 'scenario',
  };
}

/* ---- Open data: port of open_data_service.py, served from a bundled snapshot ----
 * Artifact pages cannot call Open-Meteo, so build_artifact.py embeds one saved
 * ERA5-Land response (ERA5_SNAPSHOT) and requests are answered from it. */
const OPEN_METEO_ARCHIVE_URL = 'https://archive-api.open-meteo.com/v1/archive';
const LIDO_LATITUDE = 46.3827, LIDO_LONGITUDE = 11.2881;
const MAX_RANGE_DAYS = 31, MAX_GRID_OFFSET_DEGREES = 0.15, MAX_REQUEST_OFFSET_DEGREES = 0.5;
const HOURLY_VARIABLES = ['temperature_2m', 'relative_humidity_2m', 'precipitation', 'shortwave_radiation',
  'soil_temperature_0_to_7cm', 'soil_moisture_0_to_7cm', 'et0_fao_evapotranspiration', 'wind_speed_10m'];

class OpenDataError extends Error {}

const isNum = v => v !== null && v !== undefined && Number.isFinite(Number(v));
function pyMean(values) { const valid = values.filter(isNum).map(Number); return valid.length ? valid.reduce((a, b) => a + b, 0) / valid.length : null; }
function pySum(values) { return values.filter(isNum).map(Number).reduce((a, b) => a + b, 0); }
function pyRound(x, digits) { return Number(Number(x).toFixed(digits)); }
function calculateVpd(t, rh) { const sat = 0.6108 * Math.exp((17.27 * t) / (t + 237.3)); return Math.max(0, sat * (1 - rh / 100)); }
function dayCount(start, end) { return Math.round((Date.parse(end) - Date.parse(start)) / 86400000) + 1; }
function addDays(iso, days) { const d = new Date(iso + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + days); return d.toISOString().slice(0, 10); }

function validateResponseMetadata(raw, lat, lon) {
  const rlat = Number(raw.latitude), rlon = Number(raw.longitude);
  if (!Number.isFinite(rlat) || !Number.isFinite(rlon)) throw new OpenDataError('Open-Meteo response is missing valid latitude/longitude metadata');
  if (Math.abs(rlat - lat) > MAX_GRID_OFFSET_DEGREES) throw new OpenDataError('Open-Meteo response latitude is outside the expected ERA5-Land grid area');
  if (Math.abs(rlon - lon) > MAX_GRID_OFFSET_DEGREES) throw new OpenDataError('Open-Meteo response longitude is outside the expected ERA5-Land grid area');
  if (raw.timezone !== 'Europe/Rome') throw new OpenDataError('Unexpected Open-Meteo timezone: ' + raw.timezone);
  const hourly = raw.hourly, units = raw.hourly_units;
  if (!hourly || typeof hourly !== 'object' || !units || typeof units !== 'object') throw new OpenDataError('Open-Meteo response is missing hourly data or unit metadata');
  const required = ['time', ...HOURLY_VARIABLES];
  const missingCols = required.filter(n => !(n in hourly)), missingUnits = required.filter(n => !(n in units));
  if (missingCols.length || missingUnits.length) {
    const details = [];
    if (missingCols.length) details.push('columns=' + missingCols.join(','));
    if (missingUnits.length) details.push('units=' + missingUnits.join(','));
    throw new OpenDataError('Open-Meteo response metadata validation failed: ' + details.join('; '));
  }
  return {
    provider: 'Open-Meteo', endpoint: OPEN_METEO_ARCHIVE_URL, requestedModel: 'era5_land', modelLabel: 'ERA5-Land',
    modelPinned: true, responseMetadataValidated: true,
    responseGrid: {latitude: rlat, longitude: rlon, elevation: raw.elevation ?? null},
    timezone: raw.timezone, utcOffsetSeconds: raw.utc_offset_seconds ?? null,
    hourlyUnits: Object.fromEntries(required.map(n => [n, units[n]])),
  };
}

/* Port of _normalize(). */
function normalizeOpenData(raw, start, end, lat, lon) {
  const provenance = validateResponseMetadata(raw, lat, lon);
  const hourly = raw.hourly || {}, timestamps = hourly.time || [];
  if (!timestamps.length) throw new OpenDataError('Open-Meteo returned no hourly observations');
  const size = timestamps.length, cols = {};
  for (const v of HOURLY_VARIABLES) { const vals = (hourly[v] || []).slice(0, size); while (vals.length < size) vals.push(null); cols[v] = vals; }
  const series = [], vpds = [];
  timestamps.forEach((time, i) => {
    const t = cols.temperature_2m[i], rh = cols.relative_humidity_2m[i];
    const vpd = t !== null && rh !== null ? calculateVpd(Number(t), Number(rh)) : null;
    if (vpd !== null) vpds.push(vpd);
    series.push({
      time, temperature: t, humidity: rh, precipitation: cols.precipitation[i], solarRadiation: cols.shortwave_radiation[i],
      soilTemperature: cols.soil_temperature_0_to_7cm[i], soilMoisture: cols.soil_moisture_0_to_7cm[i],
      et0: cols.et0_fao_evapotranspiration[i], windSpeed: cols.wind_speed_10m[i], vpd: vpd !== null ? pyRound(vpd, 3) : null,
    });
  });
  const meanT = pyMean(cols.temperature_2m), meanSoil = pyMean(cols.soil_moisture_0_to_7cm), meanVpd = pyMean(vpds);
  const daily = new Map();
  for (const row of series) if (row.temperature !== null) { const k = row.time.slice(0, 10); if (!daily.has(k)) daily.set(k, []); daily.get(k).push(Number(row.temperature)); }
  let gdd = 0;
  for (const vals of daily.values()) gdd += Math.max(0, vals.reduce((a, b) => a + b, 0) / vals.length - 10);
  const soilPercent = (meanSoil || 0) * 100;
  const stress = Math.min(100, Math.max(0, (25 - soilPercent) * 2.4 + Math.max(0, (meanVpd || 0) - 1.2) * 28));
  return {
    source: 'Open-Meteo / ERA5-Land', provenance, dataType: 'Reanalysis / model estimate',
    validationStatus: 'Proxy data — not validated against LiDO sensors',
    location: {name: 'LiDO field-lab area, Laimburg Research Centre', latitude: lat, longitude: lon, timezone: provenance.timezone},
    period: {start, end},
    summary: {
      temperature: meanT !== null ? pyRound(meanT, 2) : null,
      humidity: pyRound(pyMean(cols.relative_humidity_2m) || 0, 2),
      precipitation: pyRound(pySum(cols.precipitation), 2),
      solarRadiation: pyRound(pyMean(cols.shortwave_radiation) || 0, 2),
      soilTemperature: pyRound(pyMean(cols.soil_temperature_0_to_7cm) || 0, 2),
      soilMoisture: pyRound(soilPercent, 2),
      et0: pyRound(pySum(cols.et0_fao_evapotranspiration), 2),
      windSpeed: pyRound(pyMean(cols.wind_speed_10m) || 0, 2),
      vpd: pyRound(meanVpd || 0, 3),
      growingDegreeDays: pyRound(gdd, 2),
      waterStressIndex: pyRound(stress, 1),
    },
    series,
    model: 'ERA5-Land via Open-Meteo Historical Weather API',
  };
}

/* Cut the snapshot's hourly arrays down to [start, end], as if Open-Meteo had been asked for that range. */
function sliceSnapshot(raw, start, end) {
  const times = raw.hourly.time, keep = [];
  times.forEach((t, i) => { const d = t.slice(0, 10); if (d >= start && d <= end) keep.push(i); });
  const hourly = {};
  for (const [k, v] of Object.entries(raw.hourly)) hourly[k] = keep.map(i => v[i]);
  return {...raw, hourly};
}

/* Port of get_environmental_data() + the route's query bounds, answered from the snapshot. */
function getEnvironmentalData(params, snapshot) {
  const latitude = params.has('latitude') ? Number(params.get('latitude')) : LIDO_LATITUDE;
  const longitude = params.has('longitude') ? Number(params.get('longitude')) : LIDO_LONGITUDE;
  const days = params.has('days') ? Number(params.get('days')) : 7;
  let start = params.get('start_date'), end = params.get('end_date');
  if (!Number.isFinite(latitude) || latitude < 45.8 || latitude > 46.9 || !Number.isFinite(longitude) || longitude < 10.7 || longitude > 11.8) throw new RangeError('latitude/longitude are outside the accepted range');
  if (!Number.isInteger(days) || days < 1 || days > 31) throw new RangeError('days must be between 1 and ' + MAX_RANGE_DAYS);
  if (Math.abs(latitude - LIDO_LATITUDE) > MAX_REQUEST_OFFSET_DEGREES || Math.abs(longitude - LIDO_LONGITUDE) > MAX_REQUEST_OFFSET_DEGREES) throw new RangeError('coordinates must remain within the configured LiDO-area analysis boundary');
  if (!snapshot) throw new OpenDataError('No ERA5-Land snapshot is bundled with this page.');
  const meta = snapshot.meta, raw = snapshot.response;
  if (!start && !end) { end = meta.end; start = addDays(end, -(days - 1)); }
  else if (!start || !end) throw new RangeError('start_date and end_date must be supplied together');
  if (!/^\d{4}-\d{2}-\d{2}$/.test(start) || !/^\d{4}-\d{2}-\d{2}$/.test(end)) throw new RangeError('dates must use YYYY-MM-DD');
  if (start > end) throw new RangeError('start_date must be on or before end_date');
  if (dayCount(start, end) > MAX_RANGE_DAYS) throw new RangeError('date range cannot exceed ' + MAX_RANGE_DAYS + ' days');
  if (start < meta.start || end > meta.end) throw new RangeError('This page carries a saved ERA5-Land snapshot for ' + meta.start + ' to ' + meta.end + ' only. Choose dates inside that window.');
  // The snapshot is one ERA5-Land grid cell (0.1°). Other coordinates would need a different cell.
  const cellLat = Math.round(latitude * 10) / 10, cellLon = Math.round(longitude * 10) / 10;
  if (Math.abs(cellLat - Number(raw.latitude)) > 0.051 || Math.abs(cellLon - Number(raw.longitude)) > 0.051) {
    throw new OpenDataError('The saved snapshot covers only the ERA5-Land grid cell at ' + Number(raw.latitude).toFixed(2) + ', ' + Number(raw.longitude).toFixed(2) + '. Coordinates ' + latitude + ', ' + longitude + ' fall in another cell.');
  }
  const result = normalizeOpenData(sliceSnapshot(raw, start, end), start, end, latitude, longitude);
  result.retrievedAt = meta.retrievedAt;
  result.cacheStatus = 'snapshot';
  return result;
}

function localResponse(status, payload) {
  return {
    response: {ok: status >= 200 && status < 300, status, headers: {get: () => 'application/json'}},
    payload,
  };
}

/* Routes the page's API calls to the in-browser engine. */
async function localApi(url, options) {
  const parsed = new URL(url, 'https://lido2.local');
  const path = parsed.pathname, method = ((options && options.method) || 'GET').toUpperCase();
  if (path === '/health') return localResponse(200, {status: 'ok', service: 'lido2', index_available: true, runtime: 'in-browser'});
  if (path === '/api/platform-info') {
    return localResponse(200, {name: 'International Digital Twin Platform', version: '2.4', application: 'LiDO2 Multi-Stakeholder Scenario Lab', runtime: 'In-browser JavaScript (Claude artifact)'});
  }
  if (path === '/api/scenarios/evaluate' && method === 'POST') {
    let body;
    try { body = options && options.body ? JSON.parse(options.body) : {}; }
    catch (e) { return localResponse(422, {detail: [{type: 'json_invalid', loc: ['body'], msg: 'JSON decode error'}]}); }
    const {value, errors} = validateScenario(body);
    if (errors) return localResponse(422, {detail: errors});
    return localResponse(200, evaluateScenario(value));
  }
  if (path === '/api/open-data/environment') {
    try { return localResponse(200, getEnvironmentalData(parsed.searchParams, typeof ERA5_SNAPSHOT !== 'undefined' ? ERA5_SNAPSHOT : null)); }
    catch (error) { return localResponse(error instanceof RangeError ? 422 : 503, {detail: error.message}); }
  }
  if (path === '/api/models/vineyard-sketchfab') {
    return localResponse(503, {detail: 'Sketchfab models cannot be embedded in this Claude-hosted page.'});
  }
  return localResponse(404, {detail: 'Not Found'});
}

if (typeof module !== 'undefined') module.exports = {validateScenario, evaluateScenario, localApi, normalizeOpenData, getEnvironmentalData, LOCAL_ENGINE_VERSION};
