// Builds desktop/dist from the web app: the same index.html, with CesiumJS and shpjs
// served from local copies instead of the CDN, plus the ERCOT queue data.
import { cpSync, mkdirSync, readFileSync, rmSync, writeFileSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const dist = join(here, 'dist');
const cesium = join(here, 'node_modules/cesium/Build/Cesium');
rmSync(dist, { recursive: true, force: true });
mkdirSync(join(dist, 'cesium'), { recursive: true });
for (const p of ['Cesium.js', 'Widgets', 'Workers', 'ThirdParty', 'Assets']) cpSync(join(cesium, p), join(dist, 'cesium', p), { recursive: true });
mkdirSync(join(dist, 'vendor'), { recursive: true });
cpSync(join(here, 'node_modules/shpjs/dist/shp.min.js'), join(dist, 'vendor/shp.min.js'));
const data = join(here, '../data');
if (existsSync(data)) cpSync(data, join(dist, 'data'), { recursive: true });

let html = readFileSync(join(here, '../index.html'), 'utf8');
const n = (html.match(/https:\/\/cdn\.jsdelivr\.net\/npm\/cesium@[\d.]+\/Build\/Cesium\//g) || []).length;
if (n < 3) throw new Error('expected CesiumJS CDN references in index.html, found ' + n);
html = html.replace(/https:\/\/cdn\.jsdelivr\.net\/npm\/cesium@[\d.]+\/Build\/Cesium\//g, 'cesium/')
           .replace('https://cdn.jsdelivr.net/npm/shpjs@4.0.4/dist/shp.min.js', 'vendor/shp.min.js')
           .replace("window.CESIUM_BASE_URL='cesium/'", "window.CESIUM_BASE_URL=new URL('cesium/',location.href).href");
writeFileSync(join(dist, 'index.html'), html);
console.log('dist ready:', dist);
