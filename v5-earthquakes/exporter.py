# exporter.py
import json
import numpy as np
import pandas as pd
import os

def export_dashboard_html(df, config, filename, output_dir=None):
    # BULLETPROOF DATA SANITIZATION
    data_records = df.to_dict('records')
    for record in data_records:
        for key, value in list(record.items()):
            if pd.isna(value):
                record[key] = None
            elif type(value).__module__ == 'numpy': 
                record[key] = value.item()
    
    data_json = json.dumps(data_records, indent=2)
    
    # Safe configuration injection to prevent Javascript crashes
    safe_config = {
        "title": config.get("title", "STRATEGIC SEISMIC TERMINAL"),
        "color_scale": config.get("color_scale", "Turbo"),
        "metric_label": config.get("metric_label", "Magnitude")
    }
    config_json = json.dumps(safe_config)
    
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>RESQFY INTELLIGENCE</title>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/loaders/GLTFLoader.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
    
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        html, body {{ width: 100%; height: 100%; }}
        body {{ background-color: #030303; color: #00d4ff; font-family: monospace; display: flex; flex-direction: column; overflow: hidden; }}
        
        .top-bar {{ height: 45px; background: #080808; border-bottom: 1px solid #222; display: flex; justify-content: space-between; align-items: center; padding: 0 25px; z-index: 100; }}
        .header-title {{ color: #fff; font-size: 18px; letter-spacing: 3px; font-weight: bold; text-shadow: 0 0 10px rgba(0,212,255,0.4); }}
        .btn-download {{ background: #00d4ff; color: #000; border: none; padding: 8px 18px; font-size: 13px; font-weight: bold; font-family: monospace; cursor: pointer; border-radius: 4px; transition: 0.2s; }}
        .btn-download:hover {{ background: #fff; box-shadow: 0 0 20px rgba(0,212,255,0.8); }}
        
        .main-container {{ display: flex; flex: 1; min-height: 0; gap: 10px; padding: 10px; }}
        .map-section {{ flex: 0 0 40%; background-color: #050505; border: 1px solid #1a1a1a; border-radius: 6px; overflow: hidden; position: relative; }}
        #seismic-map {{ width: 100% !important; height: 100% !important; }}
        
        .analysis-section {{ flex: 0 0 60%; display: flex; flex-direction: column; gap: 10px; background-color: transparent; }}
        .trend-panel {{ flex: 0 0 22%; background-color: #080808; border: 1px solid #1a1a1a; border-radius: 6px; min-height: 0; box-shadow: inset 0 0 20px rgba(0,0,0,0.5); }}
        #seismic-trend-graph {{ width: 100% !important; height: 100% !important; }}
        
        .image-panel {{ flex: 0 0 78%; background: radial-gradient(circle at center, #111 0%, #000 100%); border: 1px solid #1a1a1a; border-radius: 6px; position: relative; min-height: 0; overflow: hidden; box-shadow: inset 0 0 80px rgba(0,0,0,0.9); }}
        #geological-3d-canvas {{ width: 100%; height: 100%; outline: none; cursor: move; }} /* Changed cursor to move since panning is disabled */
        
        #ui-svg-layer {{ position: absolute; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; z-index: 5; opacity: 0; transition: opacity 0.5s; }}
        
        /* CORNER DOCKED DATA CARDS */
        .data-card {{
            position: absolute; background: rgba(5, 5, 5, 0.85); border: 1px solid #222;
            padding: 15px 20px; border-radius: 4px; color: #ddd; font-size: 12px;
            pointer-events: none; opacity: 0; transition: opacity 0.4s ease;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.8); backdrop-filter: blur(10px);
            min-width: 260px; z-index: 10;
        }}
        .data-card.active {{ opacity: 1; }}
        
        #card-surface {{ top: 25px; left: 25px; border-left: 4px solid #00d4ff; }}
        #card-epicenter {{ bottom: 25px; right: 25px; border-right: 4px solid #ff3333; }}
        
        .card-title {{ font-weight: bold; font-size: 15px; margin-bottom: 12px; text-transform: uppercase; letter-spacing: 2px; padding-bottom: 8px; border-bottom: 1px solid #333; }}
        #card-surface .card-title {{ color: #00d4ff; }}
        #card-epicenter .card-title {{ color: #ff3333; text-align: right; }}
        
        .card-row {{ display: flex; justify-content: space-between; gap: 20px; margin-bottom: 8px; }}
        .card-label {{ color: #aaa; text-transform: uppercase; letter-spacing: 1px; font-size: 10px; }}
        .card-val {{ color: #fff; font-weight: bold; text-align: right; font-size: 13px; font-family: monospace; }}
        .card-val.alert {{ color: #ff3333; text-shadow: 0 0 10px rgba(255,51,0,0.5); font-size: 15px; }}
        .card-val.money {{ color: #00ff88; }}
        
        .alt-label {{ position: absolute; color: #00d4ff; font-size: 11px; font-weight: bold; letter-spacing: 1px; pointer-events: none; transform: translate(-100%, -50%); padding-right: 15px; z-index: 10; opacity: 0; text-shadow: 0 0 5px #000; text-align: right; width: 120px; }}
        
        /* TIMELINE UI */
        #master-timeline-ui {{ position: absolute; bottom: 25px; left: 25px; background: rgba(0,5,10,0.8); border: 1px solid #004466; padding: 18px 25px; border-radius: 6px; z-index: 10; box-shadow: 0 5px 20px rgba(0,0,0,0.8); border-left: 4px solid #00d4ff; pointer-events: auto; }}
        #ui-city {{ font-size: 24px; color: #fff; letter-spacing: 3px; margin-bottom: 4px; font-weight: bold; text-shadow: 0 0 20px rgba(0,212,255,0.5);}}
        #ui-subtext {{ color: #00d4ff; font-size: 11px; text-transform: uppercase; letter-spacing: 2px; font-weight: bold; margin-bottom: 12px; }}
        
        .timeline-container {{ display: flex; gap: 8px; align-items: center; opacity: 0; transition: opacity 0.3s; }}
        .timeline-container.active {{ opacity: 1; }}
        .timeline-node {{ width: 32px; height: 32px; border-radius: 50%; background: #111; border: 2px solid #004466; color: #888; display: flex; align-items: center; justify-content: center; font-size: 10px; font-weight: bold; cursor: pointer; transition: 0.2s; box-shadow: inset 0 0 5px rgba(0,0,0,0.8); }}
        .timeline-node:hover {{ border-color: #00d4ff; color: #fff; transform: scale(1.1); }}
        .timeline-node.active {{ background: #00d4ff; border-color: #fff; color: #000; box-shadow: 0 0 15px rgba(0,212,255,0.6); transform: scale(1.1); }}
        
        .control-panel {{ height: 70px; background-color: #080808; border-top: 1px solid #222; padding: 15px 50px; display: flex; align-items: center; gap: 25px; flex-shrink: 0; z-index: 20; }}
        .slider-input {{ flex: 1; max-width: 800px; height: 6px; background: #222; border: none; outline: none; -webkit-appearance: none; border-radius: 3px; box-shadow: inset 0 1px 3px rgba(0,0,0,0.8); }}
        .slider-input::-webkit-slider-thumb {{ -webkit-appearance: none; appearance: none; width: 22px; height: 22px; border-radius: 50%; background: #00d4ff; cursor: pointer; transition: 0.2s; box-shadow: 0 0 15px rgba(0,212,255,0.8); border: 2px solid #fff; }}
    </style>
</head>
<body>
    <div class="top-bar">
        <div class="header-title">RESQFY // GEOLOGICAL SPATIAL ANALYSIS</div>
        <button class="btn-download" id="btn-download">EXPORT REGIONAL DATASET</button>
    </div>

    <div class="main-container">
        <div class="map-section"><div id="seismic-map"></div></div>
        
        <div class="analysis-section">
            <div class="trend-panel"><div id="seismic-trend-graph"></div></div>
            <div class="image-panel" id="canvas-container">
                <div id="geological-3d-canvas"></div>
                
                <svg id="ui-svg-layer">
                    <defs>
                        <marker id="arrow-cyan" markerWidth="6" markerHeight="6" refX="6" refY="3" orient="auto"><polygon points="0 0, 6 3, 0 6" fill="#00d4ff" /></marker>
                        <marker id="arrow-red" markerWidth="6" markerHeight="6" refX="6" refY="3" orient="auto"><polygon points="0 0, 6 3, 0 6" fill="#ff3333" /></marker>
                    </defs>
                    <line id="alt-ruler" x1="0" y1="0" x2="0" y2="0" stroke="#004466" stroke-width="3" stroke-dasharray="6" />
                    <line id="alt-tick-top" x1="0" y1="0" x2="0" y2="0" stroke="#00d4ff" stroke-width="4" />
                    <line id="alt-tick-mid" x1="0" y1="0" x2="0" y2="0" stroke="#00d4ff" stroke-width="4" />
                    <line id="alt-tick-bot" x1="0" y1="0" x2="0" y2="0" stroke="#00d4ff" stroke-width="4" />
                    
                    <line id="line-surf" x1="0" y1="0" x2="0" y2="0" stroke="#00d4ff" stroke-width="1.5" stroke-dasharray="4" marker-end="url(#arrow-cyan)" opacity="1" />
                    <line id="line-epi" x1="0" y1="0" x2="0" y2="0" stroke="#ff3333" stroke-width="1.5" stroke-dasharray="4" marker-end="url(#arrow-red)" opacity="1" />
                </svg>
                
                <div id="card-surface" class="data-card">
                    <div class="card-title">Regional Surface Impact</div>
                    <div id="ui-surface-content"></div>
                </div>
                
                <div id="card-epicenter" class="data-card">
                    <div class="card-title">Seismic Focal Data</div>
                    <div id="ui-epi-content"></div>
                </div>
                
                <div id="master-timeline-ui">
                    <div id="ui-city">SYSTEM STANDBY</div>
                    <div id="ui-subtext">Awaiting Coordinate Lock</div>
                    <div id="sector-timeline" class="timeline-container"></div>
                </div>
                
                <div id="alt-label-top" class="alt-label">0 KM (SURFACE)</div>
                <div id="alt-label-mid" class="alt-label">40 KM</div>
                <div id="alt-label-bot" class="alt-label">80 KM (BEDROCK)</div>
            </div>
        </div>
    </div>
    
    <div class="control-panel">
        <input type="range" id="year-min" class="slider-input" min="2007" max="2017" value="2007">
        <span id="year-display" style="margin: 0 20px; font-weight: bold; color: #00d4ff; font-size: 18px; letter-spacing: 2px;">2007 - 2017</span>
        <input type="range" id="year-max" class="slider-input" min="2007" max="2017" value="2017">
    </div>

    <script>
        const dfData = {data_json};
        const configParams = {config_json}; 
        
        function aggregateMapData(minY, maxY) {{
            const filtered = dfData.filter(d => d.Year >= minY && d.Year <= maxY);
            const grouped = new Map();
            filtered.forEach(d => {{
                const zoneName = d.City.split(' ').slice(0, -1).join(' ');
                if (!grouped.has(zoneName)) {{
                    grouped.set(zoneName, {{ ...d, ZoneName: zoneName, Events: [d] }});
                }} else {{
                    const existing = grouped.get(zoneName);
                    existing.Events.push(d);
                    if (d.Intensity_Metric > existing.Intensity_Metric) {{
                        existing.Intensity_Metric = d.Intensity_Metric;
                        existing.Max_Vibration_PGA = d.Max_Vibration_PGA;
                        existing.Depth_km = d.Depth_km;
                        existing.City = d.City; 
                    }}
                }}
            }});
            return Array.from(grouped.values());
        }}

        document.getElementById('btn-download').addEventListener('click', () => {{
            const replacer = (key, value) => value === null ? '' : value; 
            const header = Object.keys(dfData[0]);
            const csv = [header.join(','), ...dfData.map(row => header.map(f => JSON.stringify(row[f], replacer)).join(','))].join('\\r\\n');
            const blob = new Blob([csv], {{ type: 'text/csv' }});
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a'); a.setAttribute('href', url); a.setAttribute('download', 'resqfy_export.csv'); a.click();
        }});

        let scene, camera, renderer, controls, currentModel;
        
        // Multi-Phase Seismic Physics Arrays
        let pWaves = []; 
        let sWaves = []; 
        let rWaves = []; 
        
        let annotationGroup = new THREE.Group(); 
        let clippingPlanes = [];
        let trackPoints = {{ surfTarget: null, epiTarget: null, altTop: null, altMid: null, altBot: null }};
        let currentSectorEvents = [];
        let activeEpicenterCore = null;
        
        function init3DEngine() {{
            const container = document.getElementById('geological-3d-canvas');
            scene = new THREE.Scene(); scene.add(annotationGroup);
            camera = new THREE.PerspectiveCamera(35, container.clientWidth / container.clientHeight, 0.1, 1000);
            camera.position.set(15, 8, 20); 
            
            renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: true }});
            renderer.setSize(container.clientWidth, container.clientHeight);
            renderer.setPixelRatio(window.devicePixelRatio);
            renderer.localClippingEnabled = true; 
            renderer.outputEncoding = THREE.sRGBEncoding;
            renderer.toneMapping = THREE.ACESFilmicToneMapping;
            renderer.toneMappingExposure = 1.2;
            container.appendChild(renderer.domElement);
            
            controls = new THREE.OrbitControls(camera, renderer.domElement);
            controls.enableDamping = true; controls.dampingFactor = 0.05;
            controls.maxPolarAngle = Math.PI / 2 + 0.1; 
            
            // 🚨 CRITICAL FIX: Disable panning so the Epicenter remains permanently glued to the center of the screen
            controls.enablePan = false; 
            
            const ambientLight = new THREE.AmbientLight(0xffffff, 0.4); scene.add(ambientLight);
            const dirLight = new THREE.DirectionalLight(0xffffff, 0.8); dirLight.position.set(15, 25, 15); scene.add(dirLight);
            const backLight = new THREE.DirectionalLight(0x00d4ff, 0.6); backLight.position.set(-15, -10, -15); scene.add(backLight);
            animate3D();
        }}
        
        function updateHTMLOverlays() {{
            const container = document.getElementById('canvas-container');
            const w = container.clientWidth / 2; const h = container.clientHeight / 2;
            const svgLayer = document.getElementById('ui-svg-layer');
            const cardSurf = document.getElementById('card-surface');
            const cardEpi = document.getElementById('card-epicenter');
            
            function project(vec3) {{
                let pos = vec3.clone(); pos.project(camera);
                return {{ x: (pos.x * w) + w, y: -(pos.y * h) + h, visible: pos.z < 1 }};
            }}

            if (trackPoints.epiTarget) {{
                svgLayer.style.opacity = 1;
                
                // SVG Line linking Top-Left Card to the Terrain Surface
                if(trackPoints.surfTarget) {{
                    let pTop = project(trackPoints.surfTarget);
                    if(pTop.visible) {{
                        const surfRect = cardSurf.getBoundingClientRect();
                        const contRect = container.getBoundingClientRect();
                        const startX = surfRect.right - contRect.left + 10;
                        const startY = surfRect.bottom - contRect.top - 20;
                        
                        document.getElementById('line-surf').setAttribute('x1', startX);
                        document.getElementById('line-surf').setAttribute('y1', startY);
                        document.getElementById('line-surf').setAttribute('x2', pTop.x);
                        document.getElementById('line-surf').setAttribute('y2', pTop.y);
                    }}
                }}

                // SVG Line linking Bottom-Right Card EXACTLY to the Epicenter Core
                let pEpiCore = project(trackPoints.epiTarget);
                if (pEpiCore.visible) {{
                    const epiRect = cardEpi.getBoundingClientRect();
                    const contRect = container.getBoundingClientRect();
                    const startX = epiRect.left - contRect.left - 10;
                    const startY = epiRect.top - contRect.top + 20;
                    
                    document.getElementById('line-epi').setAttribute('x1', startX);
                    document.getElementById('line-epi').setAttribute('y1', startY);
                    document.getElementById('line-epi').setAttribute('x2', pEpiCore.x);
                    document.getElementById('line-epi').setAttribute('y2', pEpiCore.y);
                }}
                
                ['altTop', 'altMid', 'altBot'].forEach(id => {{
                    if (trackPoints[id]) {{
                        const p = project(trackPoints[id]);
                        let htmlId = id === 'altTop' ? 'alt-label-top' : (id === 'altMid' ? 'alt-label-mid' : 'alt-label-bot');
                        const el = document.getElementById(htmlId);
                        if (p.visible) {{ el.style.left = `${{p.x}}px`; el.style.top = `${{p.y}}px`; el.style.opacity = 1; }} else {{ el.style.opacity = 0; }}
                    }}
                }});
                
            }} else {{
                svgLayer.style.opacity = 0;
                ['alt-label-top', 'alt-label-mid', 'alt-label-bot'].forEach(id => document.getElementById(id).style.opacity = 0);
            }}
        }}
        
        function animate3D() {{
            requestAnimationFrame(animate3D);
            controls.update();
            
            // Biological Pulse on the Epicenter
            if (activeEpicenterCore) {{
                const pulseScale = 1.0 + 0.1 * Math.sin(Date.now() * 0.003); // Slower, menacing pulse
                activeEpicenterCore.scale.set(pulseScale, pulseScale, pulseScale);
            }}
            
            // 🚨 ULTRA-SLOW ANALYTICAL PHYSICS 🚨
            // P-WAVES (Compressional, Fast but faint)
            pWaves.forEach(ring => {{
                ring.progress += ring.speed; 
                if (ring.progress > 1.0) ring.progress = 0;
                const currentScale = 0.05 + (ring.progress * 5.0);
                ring.mesh.scale.set(currentScale, currentScale, currentScale);
                ring.mesh.material.opacity = Math.pow(1.0 - ring.progress, 3.0) * 0.4;
            }});

            // S-WAVES (Shear, Slower, Highly Destructive)
            sWaves.forEach(ring => {{
                ring.progress += ring.speed; 
                if (ring.progress > 1.0) ring.progress = 0;
                const currentScale = 0.05 + (ring.progress * 3.5);
                ring.mesh.scale.set(currentScale, currentScale, currentScale);
                
                const coreColor = new THREE.Color(0xff3333);
                const fadeColor = new THREE.Color(0x330000);
                ring.mesh.material.color.lerpColors(coreColor, fadeColor, ring.progress);
                ring.mesh.material.opacity = Math.pow(1.0 - ring.progress, 2.0) * 0.8;
            }});

            // R-WAVES (Surface Ripples)
            rWaves.forEach(wave => {{
                wave.progress += wave.speed;
                if(wave.progress > 1.0) wave.progress = 0;
                const currentScale = 0.05 + (wave.progress * 6.0);
                wave.mesh.scale.set(currentScale, currentScale, 1);
                wave.mesh.material.opacity = Math.pow(1.0 - wave.progress, 2.0) * 0.9;
            }});
            
            updateHTMLOverlays();
            renderer.render(scene, camera);
        }}
        
        function create3DLine(p1, p2, colorHex, isDashed=false) {{
            let mat = isDashed ? new THREE.LineDashedMaterial({{ color: colorHex, dashSize: 0.2, gapSize: 0.1, linewidth: 2 }}) : new THREE.LineBasicMaterial({{ color: colorHex, linewidth: 2 }});
            const geo = new THREE.BufferGeometry().setFromPoints([p1, p2]);
            const line = new THREE.Line(geo, mat);
            if(isDashed) line.computeLineDistances();
            annotationGroup.add(line);
            return line;
        }}

        function formatRow(label, val, unit='', colorClass='') {{
            if (val === undefined || val === null || val === '') return '';
            const displayVal = typeof val === 'number' && val > 100 ? val.toLocaleString() : val;
            return `<div class="card-row"><span class="card-label">${{label}}</span><span class="card-val ${{colorClass}}">${{displayVal}} <span style="font-size:11px; color:#888;">${{unit}}</span></span></div>`;
        }}
        
        function loadSector(aggZoneData) {{
            document.getElementById('ui-city').textContent = aggZoneData.ZoneName.toUpperCase();
            document.getElementById('ui-subtext').textContent = "Sector Render Active // Analytical Scan Mode";
            currentSectorEvents = aggZoneData.Events.sort((a, b) => a.Year - b.Year);
            
            const timelineDiv = document.getElementById('sector-timeline');
            let timelineHTML = `<div class="timeline-label">Event History (${{currentSectorEvents.length}})</div>`;
            
            currentSectorEvents.forEach((evt, idx) => {{
                const isMax = evt.City === aggZoneData.City ? 'active' : '';
                timelineHTML += `<div class="timeline-node ${{isMax}}" onclick="switchTimelineEvent(${{idx}})" id="node-${{idx}}">${{evt.Year}}</div>`;
            }});
            
            timelineDiv.innerHTML = timelineHTML;
            timelineDiv.classList.add('active');
            
            const maxEventData = currentSectorEvents.find(e => e.City === aggZoneData.City);
            render3DGeology(maxEventData);
        }}
        
        window.switchTimelineEvent = function(idx) {{
            document.querySelectorAll('.timeline-node').forEach(node => node.classList.remove('active'));
            document.getElementById(`node-${{idx}}`).classList.add('active');
            render3DGeology(currentSectorEvents[idx]);
        }}

        function render3DGeology(pointData) {{
            if (currentModel) scene.remove(currentModel);
            const toRemove = scene.children.filter(c => c.name === 'data-layer');
            toRemove.forEach(c => scene.remove(c));
            while(annotationGroup.children.length > 0){{ annotationGroup.remove(annotationGroup.children[0]); }}
            
            pWaves = []; sWaves = []; rWaves = []; 
            clippingPlanes = []; activeEpicenterCore = null;
            trackPoints = {{ surfTarget: null, epiTarget: null, altTop: null, altMid: null, altBot: null }};
            
            document.getElementById('card-surface').classList.remove('active');
            document.getElementById('card-epicenter').classList.remove('active');
            
            const glbPath = `result (1).glb`; 
            
            const loader = new THREE.GLTFLoader();
            loader.load(glbPath, function(gltf) {{
                currentModel = gltf.scene;
                
                const box = new THREE.Box3().setFromObject(currentModel);
                const center = box.getCenter(new THREE.Vector3());
                const size = box.getSize(new THREE.Vector3());
                const scale = 14 / Math.max(size.x, size.y, size.z);
                
                currentModel.scale.set(scale, scale, scale);
                currentModel.position.set(-center.x * scale, -center.y * scale, -center.z * scale);
                scene.add(currentModel);
                
                blockBoundingBox = new THREE.Box3().setFromObject(currentModel);
                const totalHeight = blockBoundingBox.max.y - blockBoundingBox.min.y;
                
                clippingPlanes = [
                    new THREE.Plane(new THREE.Vector3(-1, 0, 0), blockBoundingBox.max.x),
                    new THREE.Plane(new THREE.Vector3(1, 0, 0), -blockBoundingBox.min.x),
                    new THREE.Plane(new THREE.Vector3(0, -1, 0), blockBoundingBox.max.y),
                    new THREE.Plane(new THREE.Vector3(0, 1, 0), -blockBoundingBox.min.y),
                    new THREE.Plane(new THREE.Vector3(0, 0, -1), blockBoundingBox.max.z),
                    new THREE.Plane(new THREE.Vector3(0, 0, 1), -blockBoundingBox.min.z)
                ];
                
                // POPULATE DOCKED CARDS
                let surfaceHTML = formatRow('Terrain Class', pointData.Terrain);
                surfaceHTML += formatRow('Pop. Impacted', pointData.Affected_Population);
                surfaceHTML += formatRow('Est. Loss', pointData.Economic_Loss_Millions, 'M USD', 'money');
                surfaceHTML += formatRow('Block Matrix ID', pointData.Block_ID.substring(0, 15) + '...');
                document.getElementById('ui-surface-content').innerHTML = surfaceHTML;
                document.getElementById('card-surface').classList.add('active');
                
                let epiHTML = formatRow('Magnitude', pointData.Intensity_Metric, 'Mw', 'alert');
                epiHTML += formatRow('PGA Force', pointData.Max_Vibration_PGA, 'g');
                epiHTML += formatRow('Focal Depth', pointData.Depth_km, 'km', 'alert');
                epiHTML += formatRow('Soil Composition', pointData.Soil_Type);
                epiHTML += formatRow('Coordinates', `${{pointData.Lat}}, ${{pointData.Lon}}`);
                document.getElementById('ui-epi-content').innerHTML = epiHTML;
                document.getElementById('card-epicenter').classList.add('active');
                
                const leftEdgeX = blockBoundingBox.min.x - 0.5; 
                const frontEdgeZ = blockBoundingBox.max.z + 0.5;
                const rulerColor = 0x00d4ff;
                
                const pTop = new THREE.Vector3(leftEdgeX, blockBoundingBox.max.y, frontEdgeZ);
                const pMid = new THREE.Vector3(leftEdgeX, blockBoundingBox.max.y - (totalHeight/2), frontEdgeZ);
                const pBot = new THREE.Vector3(leftEdgeX, blockBoundingBox.min.y, frontEdgeZ);
                create3DLine(pBot, pTop, rulerColor, true);
                
                const tickLen = 0.5;
                create3DLine(pTop, new THREE.Vector3(leftEdgeX - tickLen, pTop.y, frontEdgeZ), rulerColor);
                create3DLine(pMid, new THREE.Vector3(leftEdgeX - tickLen, pMid.y, frontEdgeZ), rulerColor);
                create3DLine(pBot, new THREE.Vector3(leftEdgeX - tickLen, pBot.y, frontEdgeZ), rulerColor);
                
                trackPoints.altTop = new THREE.Vector3(leftEdgeX - tickLen, pTop.y, frontEdgeZ);
                trackPoints.altMid = new THREE.Vector3(leftEdgeX - tickLen, pMid.y, frontEdgeZ);
                trackPoints.altBot = new THREE.Vector3(leftEdgeX - tickLen, pBot.y, frontEdgeZ);
                
                if (pointData.Depth_km) {{
                    const MAX_DEPTH = 80.0; 
                    let depthRatio = pointData.Depth_km / MAX_DEPTH;
                    if(depthRatio > 1.0) depthRatio = 1.0;
                    
                    const epiY = blockBoundingBox.max.y - (depthRatio * totalHeight);
                    const tEpi = new THREE.Vector3(0, epiY, 0); 
                    
                    trackPoints.epiTarget = tEpi;
                    trackPoints.surfTarget = new THREE.Vector3(0, blockBoundingBox.max.y, 0);
                    
                    // 🚨 STRICT CENTER LOCK: Glues the camera target exactly to the Epicenter
                    controls.target.copy(tEpi);
                    controls.update();
                    
                    // 🚨 X-RAY EPICENTER CORE (Realistic scale, burns through rock)
                    const radius = Math.max(0.12, pointData.Intensity_Metric / 45); 
                    const sphereGeom = new THREE.SphereGeometry(radius, 32, 32);
                    const sphereMat = new THREE.MeshStandardMaterial({{ 
                        color: 0xff3333, emissive: 0xaa0000, 
                        depthTest: false, transparent: true, opacity: 1.0 
                    }});
                    activeEpicenterCore = new THREE.Mesh(sphereGeom, sphereMat);
                    activeEpicenterCore.position.copy(tEpi);
                    activeEpicenterCore.name = 'data-layer';
                    activeEpicenterCore.renderOrder = 999; 
                    scene.add(activeEpicenterCore);
                    
                    const intensityScale = (pointData.Intensity_Metric / 2.0); 
                    
                    // 1. P-WAVES (Ultra Slow: 0.0008)
                    for(let i=0; i<2; i++) {{ 
                        const waveMat = new THREE.MeshBasicMaterial({{ 
                            color: 0x88ccff, transparent: true, opacity: 0.3,
                            blending: THREE.AdditiveBlending, depthWrite: false, 
                            clippingPlanes: clippingPlanes, clipIntersection: false, side: THREE.DoubleSide
                        }});
                        const shockwave = new THREE.Mesh(new THREE.SphereGeometry(intensityScale*1.5, 48, 48), waveMat);
                        shockwave.position.copy(tEpi); shockwave.name = 'data-layer'; scene.add(shockwave);
                        pWaves.push({{ mesh: shockwave, progress: i * 0.5, speed: 0.0008 }}); 
                    }}

                    // 2. S-WAVES (Extremely Slow: 0.0003)
                    for(let i=0; i<3; i++) {{ 
                        const waveMat = new THREE.MeshBasicMaterial({{ 
                            color: 0xffffff, transparent: true, opacity: 0.8,
                            blending: THREE.AdditiveBlending, depthWrite: false, 
                            clippingPlanes: clippingPlanes, clipIntersection: false, side: THREE.DoubleSide
                        }});
                        const shockwave = new THREE.Mesh(new THREE.SphereGeometry(intensityScale, 48, 48), waveMat);
                        shockwave.position.copy(tEpi); shockwave.name = 'data-layer'; scene.add(shockwave);
                        sWaves.push({{ mesh: shockwave, progress: i * 0.33, speed: 0.0003 }}); 
                    }}

                    // 3. RAYLEIGH WAVES (Slow Ripples: 0.0005)
                    let surfaceY = blockBoundingBox.max.y + 0.05;
                    for(let i=0; i<4; i++) {{
                        const surfGeom = new THREE.RingGeometry(0.1, 0.5, 64);
                        const surfMat = new THREE.MeshBasicMaterial({{
                            color: 0xff3333, transparent: true, opacity: 0.9,
                            blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide
                        }});
                        const surfaceRipple = new THREE.Mesh(surfGeom, surfMat);
                        surfaceRipple.rotation.x = -Math.PI / 2; 
                        surfaceRipple.position.set(0, surfaceY, 0);
                        surfaceRipple.name = 'data-layer';
                        scene.add(surfaceRipple);
                        rWaves.push({{ mesh: surfaceRipple, progress: i * 0.25, speed: 0.0005 }});
                    }}
                }}
            }}, undefined, function(e) {{ 
                document.getElementById('ui-subtext').innerHTML = `<span style="color:#FF3300">Asset Missing: ${{glbPath}}</span>`;
            }});
        }}
        
        function generateMap(minYear, maxYear) {{
            const mapData = aggregateMapData(minYear, maxYear);
            if (mapData.length === 0) return;
            
            const impactSizes = mapData.map(d => Math.pow(d.Intensity_Metric, 1.2) / 2);
            const maxSize = Math.max(...impactSizes); const minSize = Math.min(...impactSizes);
            const normalizedSizes = impactSizes.map(s => 15 + ((s - minSize) / (maxSize - minSize || 1)) * 30);
            
            const trace = {{
                lat: mapData.map(d => d.Lat), lon: mapData.map(d => d.Lon),
                mode: 'markers', type: 'scattermapbox',
                marker: {{ size: normalizedSizes, color: mapData.map(d => d.Intensity_Metric), colorscale: configParams.colorScale, showscale: true, opacity: 0.95, line: {{ color: '#111', width: 1 }} }},
                text: mapData.map(d => d.ZoneName + ` (Max M${{d.Intensity_Metric}})`), 
                customdata: mapData.map(d => d.ZoneName), 
                hoverinfo: 'text'
            }};
            return {{ data: [trace], layout: {{
                title: {{ text: ``, margin: 0 }}, mapbox: {{ style: 'carto-darkmatter', center: {{ lat: 22.5, lon: 82.0 }}, zoom: 4.5 }}, paper_bgcolor: '#050505', margin: {{ r: 0, t: 0, l: 0, b: 0 }}
            }} }};
        }}
        
        function generateTrendGraph(zoneName) {{
            const zoneData = dfData.filter(d => d.City.startsWith(zoneName));
            const stats = {{}};
            for (let year = 2007; year <= 2017; year++) {{
                const yearData = zoneData.filter(d => d.Year === year);
                stats[year] = yearData.length > 0 ? yearData.reduce((sum, d) => sum + d.Intensity_Metric, 0) / yearData.length : null;
            }}
            const years = Object.keys(stats).map(Number); const vals = years.map(y => stats[y]);
            const trace = {{ x: years, y: vals, name: 'Magnitude', type: 'scatter', mode: 'lines+markers', line: {{ color: '#00d4ff', width: 2, shape: 'spline' }}, connectgaps: true }};
            return {{ data: [trace], layout: {{
                title: {{ text: `SEISMIC HISTORY: ${{zoneName.toUpperCase()}}`, font: {{ color: '#00d4ff', size: 12, family: 'monospace' }} }},
                paper_bgcolor: '#080808', plot_bgcolor: '#080808', font: {{ color: '#888', size: 10 }},
                margin: {{ l: 35, r: 20, t: 35, b: 20 }}, yaxis: {{ gridcolor: '#1a1a1a' }}, xaxis: {{ gridcolor: '#1a1a1a' }}
            }} }};
        }}
        
        function updateDashboard() {{
            const minYear = parseInt(document.getElementById('year-min').value);
            const maxYear = parseInt(document.getElementById('year-max').value);
            if (minYear <= maxYear) {{
                document.getElementById('year-display').textContent = minYear + ' - ' + maxYear;
                Plotly.newPlot('seismic-map', generateMap(minYear, maxYear).data, generateMap(minYear, maxYear).layout, {{ responsive: true }}).then(() => attachMapHoverListener());
            }}
        }}
        
        function attachMapHoverListener() {{
            const mapElement = document.getElementById('seismic-map');
            if (mapElement.removeAllListeners) mapElement.removeAllListeners('plotly_hover');
            mapElement.on('plotly_hover', function(data) {{
                if (data.points && data.points.length > 0) {{
                    const hoveredZone = data.points[0].customdata;
                    Plotly.newPlot('seismic-trend-graph', generateTrendGraph(hoveredZone).data, generateTrendGraph(hoveredZone).layout, {{ responsive: true }});
                    
                    const minYear = parseInt(document.getElementById('year-min').value);
                    const maxYear = parseInt(document.getElementById('year-max').value);
                    const aggDataMap = aggregateMapData(minYear, maxYear);
                    const sectorData = aggDataMap.find(d => d.ZoneName === hoveredZone);
                    
                    if (sectorData) loadSector(sectorData);
                }}
            }});
        }}
        
        window.addEventListener('resize', () => {{
            if (!camera || !renderer) return;
            const container = document.getElementById('geological-3d-canvas');
            camera.aspect = container.clientWidth / container.clientHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(container.clientWidth, container.clientHeight);
        }}, false);
        
        document.addEventListener('DOMContentLoaded', function() {{
            init3DEngine();
            Plotly.newPlot('seismic-map', generateMap(2007, 2017).data, generateMap(2007, 2017).layout, {{ responsive: true }}).then(() => attachMapHoverListener());
            
            const firstZone = dfData[0].City.split(' ').slice(0, -1).join(' ');
            Plotly.newPlot('seismic-trend-graph', generateTrendGraph(firstZone).data, generateTrendGraph(firstZone).layout, {{ responsive: true }});
            
            const aggDataMap = aggregateMapData(2007, 2017);
            if(aggDataMap.length > 0) loadSector(aggDataMap[0]);
            
            document.getElementById('year-min').addEventListener('input', updateDashboard);
            document.getElementById('year-max').addEventListener('input', updateDashboard);
        }});
    </script>
</body>
</html>"""
    
    if output_dir is None: output_dir = '.'
    if not os.path.exists(output_dir) and output_dir != '.': os.makedirs(output_dir)
    output_path = os.path.join(output_dir, filename)
    with open(output_path, 'w', encoding='utf-8') as f: f.write(html_content)
    
    print(f"✅ EXPORT SUCCESS: {filename}")
    return output_path