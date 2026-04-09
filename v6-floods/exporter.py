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
    
    safe_config = {
        "title": "RESQFY // HYDRODYNAMIC DIGITAL TWIN",
        "color_scale": "Blues",
        "metric_label": "Rainfall (mm)"
    }
    config_json = json.dumps(safe_config)
    
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>RESQFY // HYDROLOGICAL</title>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/loaders/GLTFLoader.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
    
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        html, body {{ width: 100%; height: 100%; }}
        body {{ background-color: #01060e; color: #00d4ff; font-family: monospace; display: flex; flex-direction: column; overflow: hidden; }}
        
        .top-bar {{ height: 45px; background: #010a14; border-bottom: 1px solid #002244; display: flex; justify-content: space-between; align-items: center; padding: 0 25px; z-index: 100; }}
        .header-title {{ color: #e6ffff; font-size: 18px; letter-spacing: 3px; font-weight: bold; text-shadow: 0 0 10px rgba(0,212,255,0.6); }}
        .btn-download {{ background: #006699; color: #fff; border: 1px solid #00d4ff; padding: 8px 18px; font-size: 13px; font-weight: bold; font-family: monospace; cursor: pointer; border-radius: 4px; transition: 0.2s; }}
        .btn-download:hover {{ background: #00d4ff; color: #000; box-shadow: 0 0 20px rgba(0,212,255,0.8); }}
        
        .main-container {{ display: flex; flex: 1; min-height: 0; gap: 10px; padding: 10px; }}
        .map-section {{ flex: 0 0 40%; background-color: #010a14; border: 1px solid #002244; border-radius: 6px; overflow: hidden; position: relative; }}
        #seismic-map {{ width: 100% !important; height: 100% !important; }}
        
        .analysis-section {{ flex: 0 0 60%; display: flex; flex-direction: column; gap: 10px; background-color: transparent; }}
        .trend-panel {{ flex: 0 0 22%; background-color: #010a14; border: 1px solid #002244; border-radius: 6px; min-height: 0; box-shadow: inset 0 0 20px rgba(0,20,40,0.8); }}
        #seismic-trend-graph {{ width: 100% !important; height: 100% !important; }}
        
        .image-panel {{ flex: 0 0 78%; background: radial-gradient(circle at center, #021124 0%, #000205 100%); border: 1px solid #002244; border-radius: 6px; position: relative; min-height: 0; overflow: hidden; box-shadow: inset 0 0 80px rgba(0,0,0,0.9); }}
        #geological-3d-canvas {{ width: 100%; height: 100%; outline: none; cursor: move; }}
        
        #ui-svg-layer {{ position: absolute; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; z-index: 5; opacity: 0; transition: opacity 0.5s; }}
        
        .data-card {{
            position: absolute; background: rgba(1, 10, 20, 0.85); border: 1px solid #003366;
            padding: 15px 20px; border-radius: 4px; color: #b3e6ff; font-size: 12px;
            pointer-events: none; opacity: 0; transition: opacity 0.4s ease;
            box-shadow: 0 10px 40px rgba(0, 100, 200, 0.2); backdrop-filter: blur(10px);
            min-width: 260px; z-index: 10;
        }}
        .data-card.active {{ opacity: 1; }}
        
        #card-surface {{ top: 25px; left: 25px; border-left: 4px solid #00ffcc; }}
        #card-epicenter {{ bottom: 25px; right: 25px; border-right: 4px solid #0066cc; }}
        
        .card-title {{ font-weight: bold; font-size: 15px; margin-bottom: 12px; text-transform: uppercase; letter-spacing: 2px; padding-bottom: 8px; border-bottom: 1px solid #003366; }}
        #card-surface .card-title {{ color: #00ffcc; }}
        #card-epicenter .card-title {{ color: #0099ff; text-align: right; }}
        
        .card-row {{ display: flex; justify-content: space-between; gap: 20px; margin-bottom: 8px; }}
        .card-label {{ color: #6699cc; text-transform: uppercase; letter-spacing: 1px; font-size: 10px; }}
        .card-val {{ color: #fff; font-weight: bold; text-align: right; font-size: 13px; font-family: monospace; }}
        .card-val.alert {{ color: #00ffcc; text-shadow: 0 0 10px rgba(0,255,204,0.5); font-size: 15px; }}
        .card-val.money {{ color: #ffeb3b; }}
        
        .alt-label {{ position: absolute; color: #00d4ff; font-size: 11px; font-weight: bold; letter-spacing: 1px; pointer-events: none; transform: translate(-100%, -50%); padding-right: 15px; z-index: 10; opacity: 0; text-shadow: 0 0 5px #000; text-align: right; width: 120px; }}
        
        #master-timeline-ui {{ position: absolute; bottom: 25px; left: 25px; background: rgba(1,10,20,0.8); border: 1px solid #003366; padding: 18px 25px; border-radius: 6px; z-index: 10; box-shadow: 0 5px 20px rgba(0,0,0,0.8); border-left: 4px solid #00ffcc; pointer-events: auto; display: flex; align-items: center; gap: 20px; }}
        .sector-info {{ display: flex; flex-direction: column; }}
        #ui-city {{ font-size: 20px; color: #fff; letter-spacing: 2px; margin-bottom: 4px; font-weight: bold; text-shadow: 0 0 20px rgba(0,255,204,0.4);}}
        #ui-subtext {{ color: #00ffcc; font-size: 11px; text-transform: uppercase; letter-spacing: 2px; font-weight: bold; }}
        
        .timeline-container {{ display: flex; gap: 8px; align-items: center; opacity: 0; transition: opacity 0.3s; border-left: 1px solid #004466; padding-left: 20px; }}
        .timeline-container.active {{ opacity: 1; }}
        .timeline-node {{ width: 36px; height: 36px; border-radius: 50%; background: #011a33; border: 2px solid #004466; color: #6699cc; display: flex; align-items: center; justify-content: center; font-size: 11px; font-weight: bold; cursor: pointer; transition: 0.2s; box-shadow: inset 0 0 5px rgba(0,0,0,0.8); }}
        .timeline-node:hover {{ border-color: #00ffcc; color: #fff; transform: scale(1.1); }}
        .timeline-node.active {{ background: #00ffcc; border-color: #fff; color: #000; box-shadow: 0 0 15px rgba(0,255,204,0.6); transform: scale(1.1); }}
        
        .control-panel {{ height: 70px; background-color: #010a14; border-top: 1px solid #002244; padding: 15px 50px; display: flex; align-items: center; gap: 25px; flex-shrink: 0; z-index: 20; }}
        .slider-input {{ flex: 1; max-width: 800px; height: 6px; background: #001a33; border: none; outline: none; -webkit-appearance: none; border-radius: 3px; box-shadow: inset 0 1px 3px rgba(0,0,0,0.8); }}
        .slider-input::-webkit-slider-thumb {{ -webkit-appearance: none; appearance: none; width: 22px; height: 22px; border-radius: 50%; background: #00ffcc; cursor: pointer; transition: 0.2s; box-shadow: 0 0 15px rgba(0,255,204,0.6); border: 2px solid #fff; }}
        
        /* 🚨 ERROR FALLBACK UI */
        #model-error-overlay {{ position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); text-align: center; color: #ff3333; display: none; z-index: 50; background: rgba(20,0,0,0.8); padding: 20px; border: 1px solid #ff3333; border-radius: 8px; backdrop-filter: blur(5px); }}
        #model-error-overlay h2 {{ font-size: 20px; margin-bottom: 10px; letter-spacing: 2px; }}
        #model-error-overlay p {{ font-size: 12px; color: #ffaaaa; }}
    </style>
</head>
<body>
    <div class="top-bar">
        <div class="header-title">RESQFY // HYDRODYNAMIC DIGITAL TWIN</div>
        <button class="btn-download" id="btn-download">EXPORT REGIONAL DATASET</button>
    </div>

    <div class="main-container">
        <div class="map-section"><div id="seismic-map"></div></div>
        
        <div class="analysis-section">
            <div class="trend-panel"><div id="seismic-trend-graph"></div></div>
            <div class="image-panel" id="canvas-container">
                <div id="geological-3d-canvas"></div>
                
                <div id="model-error-overlay">
                    <h2>3D ASSET PENDING</h2>
                    <p id="error-msg">Awaiting topology model from Asset Team.</p>
                </div>
                
                <svg id="ui-svg-layer">
                    <defs>
                        <marker id="arrow-cyan" markerWidth="6" markerHeight="6" refX="6" refY="3" orient="auto"><polygon points="0 0, 6 3, 0 6" fill="#00ffcc" /></marker>
                        <marker id="arrow-blue" markerWidth="6" markerHeight="6" refX="6" refY="3" orient="auto"><polygon points="0 0, 6 3, 0 6" fill="#0066cc" /></marker>
                    </defs>
                    <line id="alt-ruler" x1="0" y1="0" x2="0" y2="0" stroke="#004466" stroke-width="3" stroke-dasharray="6" />
                    <line id="alt-tick-top" x1="0" y1="0" x2="0" y2="0" stroke="#00d4ff" stroke-width="4" />
                    <line id="alt-tick-mid" x1="0" y1="0" x2="0" y2="0" stroke="#00d4ff" stroke-width="4" />
                    <line id="alt-tick-bot" x1="0" y1="0" x2="0" y2="0" stroke="#00d4ff" stroke-width="4" />
                    
                    <line id="line-surf" x1="0" y1="0" x2="0" y2="0" stroke="#00ffcc" stroke-width="1.5" stroke-dasharray="4" marker-end="url(#arrow-cyan)" opacity="1" />
                    <line id="line-epi" x1="0" y1="0" x2="0" y2="0" stroke="#0066cc" stroke-width="1.5" stroke-dasharray="4" marker-end="url(#arrow-blue)" opacity="1" />
                </svg>
                
                <div id="card-surface" class="data-card">
                    <div class="card-title">Topographical Data</div>
                    <div id="ui-surface-content"></div>
                </div>
                
                <div id="card-epicenter" class="data-card">
                    <div class="card-title">Inundation Metrics</div>
                    <div id="ui-epi-content"></div>
                </div>
                
                <div id="master-timeline-ui">
                    <div class="sector-info">
                        <div id="ui-city">SYSTEM STANDBY</div>
                        <div id="ui-subtext">Awaiting Coordinate Lock</div>
                    </div>
                    <div id="sector-timeline" class="timeline-container"></div>
                </div>
                
                <div id="alt-label-top" class="alt-label">15M (CRITICAL)</div>
                <div id="alt-label-mid" class="alt-label">8M (WARNING)</div>
                <div id="alt-label-bot" class="alt-label">0M (BASE LEVEL)</div>
            </div>
        </div>
    </div>
    
    <div class="control-panel">
        <input type="range" id="year-min" class="slider-input" min="2007" max="2017" value="2007">
        <span id="year-display" style="margin: 0 20px; font-weight: bold; color: #00ffcc; font-size: 18px; letter-spacing: 2px;">2007 - 2017</span>
        <input type="range" id="year-max" class="slider-input" min="2007" max="2017" value="2017">
    </div>

    <script>
        const dfData = {data_json};
        const configParams = {config_json}; 
        
        // 🚨 DYNAMIC TERRAIN ROUTER 🚨
        // Maps the text in the CSV "Terrain" column directly to the .glb files
        const terrainFileMap = {{
            "River Valley": "terrain_valley.glb",
            "Floodplain": "terrain_plains.glb",
            "Coastal Delta": "terrain_coast.glb",
            "Urban Catchment": "terrain_urban.glb"
        }};
        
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
                    if (d.Flood_Depth_Meters > existing.Flood_Depth_Meters) {{
                        existing.Rainfall_mm = d.Rainfall_mm;
                        existing.Flood_Depth_Meters = d.Flood_Depth_Meters;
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
        
        let waterPlane; 
        let waterVertices = []; 
        let rainParticles = null;
        let rainGeo = null;
        let iotSensors = []; 
        
        let annotationGroup = new THREE.Group(); 
        let clippingPlanes = [];
        let trackPoints = {{ surfTarget: null, epiTarget: null, altTop: null, altMid: null, altBot: null }};
        let currentSectorEvents = [];
        let currentWaterLevel = 0;
        
        function init3DEngine() {{
            const container = document.getElementById('geological-3d-canvas');
            scene = new THREE.Scene(); scene.add(annotationGroup);
            camera = new THREE.PerspectiveCamera(35, container.clientWidth / container.clientHeight, 0.1, 1000);
            camera.position.set(15, 12, 18); 
            
            renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: true }});
            renderer.setSize(container.clientWidth, container.clientHeight);
            renderer.setPixelRatio(window.devicePixelRatio);
            renderer.localClippingEnabled = true; 
            renderer.outputEncoding = THREE.sRGBEncoding;
            renderer.toneMapping = THREE.ACESFilmicToneMapping;
            renderer.toneMappingExposure = 1.0;
            container.appendChild(renderer.domElement);
            
            controls = new THREE.OrbitControls(camera, renderer.domElement);
            controls.enableDamping = true; controls.dampingFactor = 0.05;
            controls.maxPolarAngle = Math.PI / 2 - 0.1; 
            controls.enablePan = false; 
            
            const ambientLight = new THREE.AmbientLight(0xffffff, 0.6); scene.add(ambientLight);
            const dirLight = new THREE.DirectionalLight(0xffffff, 0.9); dirLight.position.set(15, 25, 15); scene.add(dirLight);
            const waterGlow = new THREE.PointLight(0x00aaff, 1.5, 25); waterGlow.position.set(0, 5, 0); scene.add(waterGlow);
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
                
                if(trackPoints.surfTarget) {{
                    let pTop = project(trackPoints.surfTarget);
                    if(pTop.visible) {{
                        const surfRect = cardSurf.getBoundingClientRect();
                        const contRect = container.getBoundingClientRect();
                        document.getElementById('line-surf').setAttribute('x1', surfRect.right - contRect.left + 10);
                        document.getElementById('line-surf').setAttribute('y1', surfRect.bottom - contRect.top - 20);
                        document.getElementById('line-surf').setAttribute('x2', pTop.x);
                        document.getElementById('line-surf').setAttribute('y2', pTop.y);
                    }}
                }}

                let pEpiCore = project(trackPoints.epiTarget);
                if (pEpiCore.visible) {{
                    const epiRect = cardEpi.getBoundingClientRect();
                    const contRect = container.getBoundingClientRect();
                    document.getElementById('line-epi').setAttribute('x1', epiRect.left - contRect.left - 10);
                    document.getElementById('line-epi').setAttribute('y1', epiRect.top - contRect.top + 20);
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
            
            const time = Date.now() * 0.002;
            
            if (waterPlane) {{
                const positionAttribute = waterPlane.geometry.getAttribute('position');
                const vertex = new THREE.Vector3();
                
                for (let i = 0; i < positionAttribute.count; i++) {{
                    vertex.fromBufferAttribute(positionAttribute, i);
                    const wave1 = Math.sin(vertex.x * 2.5 + time) * 0.08;
                    const wave2 = Math.cos(vertex.y * 3.0 - time * 1.5) * 0.05;
                    const wave3 = Math.sin((vertex.x + vertex.y) * 1.5 + time * 2) * 0.06;
                    positionAttribute.setZ(i, waterVertices[i] + wave1 + wave2 + wave3);
                }}
                positionAttribute.needsUpdate = true;
            }}
            
            if (rainParticles && rainGeo) {{
                const positions = rainGeo.attributes.position.array;
                for(let i=1; i<positions.length; i+=3) {{
                    positions[i] -= 0.4; 
                    if(positions[i] < -2) positions[i] = 15; 
                }}
                rainGeo.attributes.position.needsUpdate = true;
            }}
            
            iotSensors.forEach(sensor => {{
                if (currentWaterLevel > sensor.thresholdY) {{
                    sensor.mat.color.setHex(0xff0000); 
                    sensor.mat.emissive.setHex(0xaa0000);
                }} else {{
                    sensor.mat.color.setHex(0x00ffcc); 
                    sensor.mat.emissive.setHex(0x00aa88);
                }}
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
            return `<div class="card-row"><span class="card-label">${{label}}</span><span class="card-val ${{colorClass}}">${{displayVal}} <span style="font-size:11px; color:#6699cc;">${{unit}}</span></span></div>`;
        }}
        
        function loadSector(aggZoneData) {{
            document.getElementById('ui-city').textContent = aggZoneData.ZoneName.toUpperCase();
            document.getElementById('ui-subtext').textContent = "Inundation Scan Active // Digital Twin Synchronized";
            currentSectorEvents = aggZoneData.Events.sort((a, b) => a.Year - b.Year);
            
            const timelineDiv = document.getElementById('sector-timeline');
            let timelineHTML = "";
            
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
            // Clean up old scene
            if (currentModel) scene.remove(currentModel);
            if (waterPlane) scene.remove(waterPlane);
            if (rainParticles) scene.remove(rainParticles);
            while(annotationGroup.children.length > 0){{ annotationGroup.remove(annotationGroup.children[0]); }}
            
            clippingPlanes = []; iotSensors = [];
            trackPoints = {{ surfTarget: null, epiTarget: null, altTop: null, altMid: null, altBot: null }};
            
            document.getElementById('card-surface').classList.remove('active');
            document.getElementById('card-epicenter').classList.remove('active');
            document.getElementById('model-error-overlay').style.display = 'none';
            
            // 🚨 DYNAMIC GLB ROUTING 🚨
            // Fetch the correct file based on the Terrain type, fallback to river.glb if missing from map
            let requestedFile = terrainFileMap[pointData.Terrain];
            if (!requestedFile) requestedFile = "river.glb"; // Ultimate Fallback
            
            const loader = new THREE.GLTFLoader();
            loader.load(requestedFile, function(gltf) {{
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
                
                // POPULATE CARDS
                let surfaceHTML = formatRow('Terrain Class', pointData.Terrain);
                surfaceHTML += formatRow('Pop. Impacted', pointData.Affected_Population);
                surfaceHTML += formatRow('Est. Loss', pointData.Economic_Loss_Millions, 'M USD', 'money');
                surfaceHTML += formatRow('Block Matrix ID', pointData.Block_ID.substring(0, 15) + '...');
                document.getElementById('ui-surface-content').innerHTML = surfaceHTML;
                document.getElementById('card-surface').classList.add('active');
                
                let epiHTML = formatRow('Precipitation', pointData.Rainfall_mm, 'mm');
                epiHTML += formatRow('Max Depth', pointData.Flood_Depth_Meters, 'm', 'alert');
                epiHTML += formatRow('Coordinates', `${{pointData.Lat}}, ${{pointData.Lon}}`);
                document.getElementById('ui-epi-content').innerHTML = epiHTML;
                document.getElementById('card-epicenter').classList.add('active');
                
                const leftEdgeX = blockBoundingBox.min.x - 0.5; 
                const frontEdgeZ = blockBoundingBox.max.z + 0.5;
                const rulerColor = 0x004466;
                
                const pTop = new THREE.Vector3(leftEdgeX, blockBoundingBox.max.y, frontEdgeZ);
                const pMid = new THREE.Vector3(leftEdgeX, blockBoundingBox.max.y - (totalHeight/2), frontEdgeZ);
                const pBot = new THREE.Vector3(leftEdgeX, blockBoundingBox.min.y, frontEdgeZ);
                create3DLine(pBot, pTop, rulerColor, true);
                
                const tickLen = 0.5;
                create3DLine(pTop, new THREE.Vector3(leftEdgeX - tickLen, pTop.y, frontEdgeZ), 0x00d4ff);
                create3DLine(pMid, new THREE.Vector3(leftEdgeX - tickLen, pMid.y, frontEdgeZ), 0x00d4ff);
                create3DLine(pBot, new THREE.Vector3(leftEdgeX - tickLen, pBot.y, frontEdgeZ), 0x00d4ff);
                
                trackPoints.altTop = new THREE.Vector3(leftEdgeX - tickLen, pTop.y, frontEdgeZ);
                trackPoints.altMid = new THREE.Vector3(leftEdgeX - tickLen, pMid.y, frontEdgeZ);
                trackPoints.altBot = new THREE.Vector3(leftEdgeX - tickLen, pBot.y, frontEdgeZ);
                
                if (pointData.Flood_Depth_Meters) {{
                    const MAX_FLOOD_M = 20.0; // Updated logic to give the water more room to rise
                    let depthRatio = pointData.Flood_Depth_Meters / MAX_FLOOD_M;
                    if(depthRatio > 1.0) depthRatio = 1.0;
                    
                    const waterY = blockBoundingBox.min.y + (depthRatio * totalHeight);
                    currentWaterLevel = waterY; 
                    
                    trackPoints.epiTarget = new THREE.Vector3(0, waterY, 0); 
                    trackPoints.surfTarget = new THREE.Vector3(0, blockBoundingBox.max.y, 0);
                    
                    controls.target.copy(new THREE.Vector3(0, blockBoundingBox.max.y - (totalHeight/2), 0));
                    controls.update();
                    
                    const waterGeo = new THREE.PlaneGeometry(30, 30, 48, 48); 
                    waterVertices = [];
                    const pos = waterGeo.attributes.position.array;
                    for(let i=2; i<pos.length; i+=3) {{ waterVertices.push(pos[i]); }}
                    
                    const waterMat = new THREE.MeshPhysicalMaterial({{
                        color: 0x006699,          
                        emissive: 0x001122,       
                        roughness: 0.15,
                        metalness: 0.1,
                        transmission: 0.95,       
                        thickness: 2.0,           
                        transparent: true, 
                        opacity: 0.85,
                        side: THREE.DoubleSide,
                        clippingPlanes: clippingPlanes, 
                        clipIntersection: false
                    }});
                    
                    waterPlane = new THREE.Mesh(waterGeo, waterMat);
                    waterPlane.rotation.x = -Math.PI / 2; 
                    waterPlane.position.y = waterY;       
                    scene.add(waterPlane);
                    
                    const rainIntensity = Math.min(20000, pointData.Rainfall_mm * 15);
                    rainGeo = new THREE.BufferGeometry();
                    const rainPos = new Float32Array(rainIntensity * 3);
                    for(let i=0; i<rainIntensity*3; i+=3) {{
                        rainPos[i] = (Math.random() - 0.5) * 20; 
                        rainPos[i+1] = (Math.random() * 20) - 2; 
                        rainPos[i+2] = (Math.random() - 0.5) * 20; 
                    }}
                    rainGeo.setAttribute('position', new THREE.BufferAttribute(rainPos, 3));
                    const rainMat = new THREE.PointsMaterial({{ color: 0x88ccff, size: 0.05, transparent: true, opacity: 0.6 }});
                    rainParticles = new THREE.Points(rainGeo, rainMat);
                    scene.add(rainParticles);
                    
                    // Center the IoT sensors dynamically based on block width
                    const sensorPositions = [
                        new THREE.Vector3(blockBoundingBox.max.x * 0.5, blockBoundingBox.min.y, blockBoundingBox.max.z * 0.5),
                        new THREE.Vector3(blockBoundingBox.min.x * 0.6, blockBoundingBox.min.y + (totalHeight*0.3), blockBoundingBox.min.z * 0.2),
                        new THREE.Vector3(blockBoundingBox.max.x * 0.2, blockBoundingBox.min.y + (totalHeight*0.6), blockBoundingBox.min.z * 0.8)
                    ];
                    
                    sensorPositions.forEach(sp => {{
                        const sensorHeight = blockBoundingBox.max.y - sp.y + 1.0;
                        const sGeo = new THREE.CylinderGeometry(0.05, 0.05, sensorHeight, 8);
                        const sMat = new THREE.MeshStandardMaterial({{ color: 0x00ffcc, emissive: 0x00aa88 }});
                        const sMesh = new THREE.Mesh(sGeo, sMat);
                        sMesh.position.set(sp.x, sp.y + (sensorHeight/2), sp.z);
                        scene.add(sMesh);
                        
                        iotSensors.push({{ mesh: sMesh, thresholdY: sp.y + 1.5, mat: sMat }});
                    }});
                }}
            }}, undefined, function(e) {{ 
                // SAFETY NET: If the 3D team didn't provide the file, show an error but KEEP the dashboard running!
                document.getElementById('model-error-overlay').style.display = 'block';
                document.getElementById('error-msg').textContent = `Missing File: ${{requestedFile}}`;
                console.error("Asset Missing: ", requestedFile);
            }});
        }}
        
        function generateMap(minYear, maxYear) {{
            const mapData = aggregateMapData(minYear, maxYear);
            if (mapData.length === 0) return;
            
            const impactSizes = mapData.map(d => Math.pow(d.Rainfall_mm, 1.2) / 2);
            const maxSize = Math.max(...impactSizes); const minSize = Math.min(...impactSizes);
            const normalizedSizes = impactSizes.map(s => 15 + ((s - minSize) / (maxSize - minSize || 1)) * 30);
            
            const trace = {{
                lat: mapData.map(d => d.Lat), lon: mapData.map(d => d.Lon),
                mode: 'markers', type: 'scattermapbox',
                marker: {{ size: normalizedSizes, color: mapData.map(d => d.Flood_Depth_Meters), colorscale: 'Blues', showscale: true, opacity: 0.8, line: {{ color: '#00d4ff', width: 1.5 }} }},
                text: mapData.map(d => d.ZoneName + ` (Max Depth: ${{d.Flood_Depth_Meters}}m)`), 
                customdata: mapData.map(d => d.ZoneName), 
                hoverinfo: 'text'
            }};
            return {{ data: [trace], layout: {{
                title: {{ text: ``, margin: 0 }}, mapbox: {{ style: 'carto-darkmatter', center: {{ lat: 22.5, lon: 82.0 }}, zoom: 4.5 }}, paper_bgcolor: '#010a14', margin: {{ r: 0, t: 0, l: 0, b: 0 }}
            }} }};
        }}
        
        function generateTrendGraph(zoneName) {{
            const zoneData = dfData.filter(d => d.City.startsWith(zoneName));
            const stats = {{}};
            for (let year = 2007; year <= 2017; year++) {{
                const yearData = zoneData.filter(d => d.Year === year);
                stats[year] = yearData.length > 0 ? yearData.reduce((sum, d) => sum + d.Flood_Depth_Meters, 0) / yearData.length : null;
            }}
            const years = Object.keys(stats).map(Number); const vals = years.map(y => stats[y]);
            const trace = {{ x: years, y: vals, name: 'Depth (m)', type: 'scatter', mode: 'lines+markers', fill: 'tozeroy', line: {{ color: '#00d4ff', width: 2, shape: 'spline' }}, connectgaps: true }};
            return {{ data: [trace], layout: {{
                title: {{ text: `INUNDATION HISTORY: ${{zoneName.toUpperCase()}}`, font: {{ color: '#00ffcc', size: 11, family: 'monospace' }} }},
                paper_bgcolor: '#010a14', plot_bgcolor: '#010a14', font: {{ color: '#6699cc', size: 10 }},
                margin: {{ l: 35, r: 20, t: 35, b: 20 }}, yaxis: {{ gridcolor: '#002244' }}, xaxis: {{ gridcolor: '#002244' }}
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