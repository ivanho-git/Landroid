from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from app.routes.ai import router as ai_router
from app.routes.parcels import router as parcels_router
from app.routes.users import router as users_router
from app.utils.logging import configure_logging

configure_logging()

app = FastAPI(
    title="Landroid Backend",
    version="1.0.0",
    description="AI-powered land intelligence backend built with FastAPI + Supabase/PostGIS",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_HTML = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">
<title>Landroid - AI Land Intelligence</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<link rel="stylesheet" href="https://unpkg.com/leaflet-draw@1.0.4/dist/leaflet.draw.css"/>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
*,*::before,*::after{margin:0;padding:0;box-sizing:border-box}
:root{--c:#059669;--c2:#10b981;--c3:#047857;--blue:#3b82f6;--red:#ef4444;--yellow:#f59e0b;--g50:#f9fafb;--g100:#f3f4f6;--g200:#e5e7eb;--g300:#d1d5db;--g400:#9ca3af;--g500:#6b7280;--g600:#4b5563;--g700:#374151;--g800:#1f2937;--g900:#111827;--r:12px}
body{font-family:'Inter',sans-serif;background:var(--g100);color:var(--g900);line-height:1.5}
.hide{display:none!important}
.screen{display:none;min-height:100vh}
.screen.active{display:flex}

/* LOGIN */
#login{background:linear-gradient(135deg,var(--g900),var(--g800),var(--c3));align-items:center;justify-content:center;padding:1.5rem}
.login-box{background:#fff;padding:2rem;border-radius:var(--r);box-shadow:0 25px 50px -12px rgba(0,0,0,.25);width:100%;max-width:420px}
.login-hdr{text-align:center;margin-bottom:1.5rem}
.login-logo{width:64px;height:64px;background:linear-gradient(135deg,var(--c),var(--c2));border-radius:var(--r);display:flex;align-items:center;justify-content:center;margin:0 auto .75rem;font-size:2rem}
.login-hdr h1{font-size:1.75rem;font-weight:700}
.login-hdr p{color:var(--g500);font-size:.9rem}
.roles{display:grid;grid-template-columns:1fr 1fr;gap:.75rem;margin-bottom:1.25rem}
.role{padding:1rem;border:2px solid var(--g200);border-radius:var(--r);cursor:pointer;text-align:center;transition:.2s}
.role:hover{border-color:var(--c2)}
.role.on{border-color:var(--c);background:rgba(5,150,105,.05)}
.role .ico{font-size:1.75rem;margin-bottom:.35rem}
.role .ttl{font-weight:600;font-size:.95rem}
.role .dsc{font-size:.75rem;color:var(--g500)}
.fgrp{margin-bottom:1rem}
.fgrp label{display:block;font-size:.85rem;font-weight:500;color:var(--g700);margin-bottom:.35rem}
.fgrp input,.fgrp select{width:100%;padding:.7rem .9rem;font-size:.9rem;border:1.5px solid var(--g200);border-radius:8px;transition:.2s}
.fgrp input:focus,.fgrp select:focus{outline:none;border-color:var(--c);box-shadow:0 0 0 3px rgba(5,150,105,.1)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:.5rem;padding:.7rem 1.1rem;font-size:.9rem;font-weight:500;border:none;border-radius:8px;cursor:pointer;transition:.2s}
.btn-p{background:var(--c);color:#fff}.btn-p:hover{background:var(--c3)}
.btn-s{background:var(--g100);color:var(--g700);border:1.5px solid var(--g200)}
.btn-g{background:var(--c);color:#fff}
.btn-b{background:var(--blue);color:#fff}
.btn-y{background:var(--yellow);color:#fff}
.btn-r{background:var(--red);color:#fff}
.btn-w{width:100%}
.btn-l{padding:.9rem 1.3rem;font-size:1rem}
.btn:disabled{opacity:.5;cursor:not-allowed}

/* DASHBOARD */
#dash{display:none}
#dash.active{display:flex}
.side{width:250px;background:var(--g900);color:#fff;display:flex;flex-direction:column;position:fixed;height:100vh;left:0;top:0;z-index:100}
.side-hdr{padding:1rem 1.25rem;display:flex;align-items:center;gap:.6rem;border-bottom:1px solid rgba(255,255,255,.08)}
.side-logo{width:36px;height:36px;background:linear-gradient(135deg,var(--c),var(--c2));border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:1.1rem}
.side-brand{font-size:1.15rem;font-weight:600}
.side-role{margin:.75rem 1.25rem;padding:.4rem .6rem;background:rgba(255,255,255,.05);border-radius:6px;font-size:.7rem;color:var(--c2);text-transform:uppercase;letter-spacing:.5px}
.nav{list-style:none;flex:1;overflow-y:auto;padding:.5rem 0}
.nav-sec{padding:.6rem 1.25rem .4rem;font-size:.65rem;text-transform:uppercase;letter-spacing:.5px;color:var(--g500)}
.nav-item{display:flex;align-items:center;gap:.6rem;padding:.75rem 1.25rem;cursor:pointer;color:var(--g400);font-size:.9rem;transition:.2s;border-left:3px solid transparent}
.nav-item:hover{background:rgba(255,255,255,.05);color:#fff}
.nav-item.on{background:rgba(5,150,105,.1);color:var(--c2);border-left-color:var(--c2)}
.nav-ico{font-size:1.15rem;width:22px;text-align:center}
.side-foot{padding:.75rem 1.25rem;border-top:1px solid rgba(255,255,255,.08)}
.usr-card{display:flex;align-items:center;gap:.6rem;margin-bottom:.6rem}
.usr-av{width:38px;height:38px;border-radius:50%;background:linear-gradient(135deg,var(--c),var(--c2));display:flex;align-items:center;justify-content:center;font-weight:600;font-size:.8rem}
.usr-info{flex:1;min-width:0}
.usr-name{font-weight:500;font-size:.85rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.usr-email{font-size:.7rem;color:var(--g400);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.btn-out{width:100%;padding:.5rem;background:transparent;border:1px solid var(--g600);color:var(--g400);border-radius:6px;cursor:pointer;font-size:.8rem;transition:.2s}
.btn-out:hover{border-color:var(--red);color:var(--red)}
.main{flex:1;margin-left:250px;min-height:100vh;background:var(--g50)}
.top{background:#fff;padding:.85rem 1.5rem;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--g200);position:sticky;top:0;z-index:50}
.top-ttl h1{font-size:1.15rem;font-weight:600}
.top-ttl p{font-size:.8rem;color:var(--g500)}

/* VIEWS */
.view{display:none}
.view.active{display:block}
.pad{padding:1.25rem 1.5rem}

/* STATS */
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:1rem;margin-bottom:1.25rem}
.stat{background:#fff;border-radius:var(--r);padding:1.25rem;box-shadow:0 1px 3px rgba(0,0,0,.08);border:1px solid var(--g200)}
.stat .ico{width:44px;height:44px;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:1.35rem;margin-bottom:.75rem}
.stat .ico.gr{background:rgba(5,150,105,.1)}
.stat .ico.bl{background:rgba(59,130,246,.1)}
.stat .ico.pu{background:rgba(139,92,246,.1)}
.stat .ico.or{background:rgba(245,158,11,.1)}
.stat .val{font-size:1.75rem;font-weight:700}
.stat .lbl{font-size:.85rem;color:var(--g500)}

/* MAP */
.map-wrap{height:calc(100vh - 57px);position:relative}
#map{width:100%;height:100%}
.map-ctrl{position:absolute;top:.75rem;right:.75rem;z-index:1000;display:flex;flex-direction:column;gap:.4rem}
.map-btn{padding:.6rem .85rem;background:#fff;border:none;border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,.15);cursor:pointer;font-size:.85rem;font-weight:500;transition:.2s}
.map-btn:hover{background:var(--c);color:#fff}
.layer-panel{position:absolute;top:.75rem;left:.75rem;background:#fff;border-radius:var(--r);box-shadow:0 4px 12px rgba(0,0,0,.15);padding:.85rem;z-index:1000;min-width:180px}
.layer-panel h4{font-size:.8rem;font-weight:600;margin-bottom:.6rem;color:var(--g700)}
.layer-item{display:flex;align-items:center;gap:.4rem;padding:.4rem 0;font-size:.85rem}
.layer-item input{width:16px;height:16px;accent-color:var(--c)}

/* CARDS */
.card{background:#fff;border-radius:var(--r);box-shadow:0 1px 3px rgba(0,0,0,.08);border:1px solid var(--g200);overflow:hidden}
.card-hdr{padding:1rem;border-bottom:1px solid var(--g100)}
.card-body{padding:1rem}

/* PARCELS GRID */
.pgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:1rem}
.pcard{background:#fff;border-radius:var(--r);overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.08);border:1px solid var(--g200);transition:.2s}
.pcard:hover{box-shadow:0 4px 12px rgba(0,0,0,.12);transform:translateY(-2px)}
.pcard-hdr{background:linear-gradient(135deg,var(--c),var(--c3));color:#fff;padding:1rem;position:relative}
.pcard-hdr h3{font-size:.95rem;font-weight:600}
.pcard-hdr span{font-size:.75rem;opacity:.85}
.pcard-badge{position:absolute;top:.75rem;right:.75rem;padding:.2rem .6rem;border-radius:2rem;font-size:.7rem;font-weight:500;background:rgba(255,255,255,.2)}
.pcard-body{padding:1rem}
.pstat{display:flex;justify-content:space-between;padding:.5rem 0;border-bottom:1px solid var(--g100)}
.pstat:last-child{border-bottom:none}
.pstat-lbl{color:var(--g500);font-size:.8rem}
.pstat-val{font-weight:600;font-size:.85rem}
.pcard-acts{padding:.75rem 1rem;background:var(--g50);display:flex;gap:.5rem}
.pcard-acts .btn{flex:1;padding:.5rem;font-size:.8rem}

/* ANALYSIS */
.analysis-box{max-width:900px}
.analysis-card{background:#fff;border-radius:var(--r);box-shadow:0 1px 3px rgba(0,0,0,.08);border:1px solid var(--g200);padding:1.25rem;margin-bottom:1rem}
.analysis-acts{display:grid;grid-template-columns:1fr 1fr;gap:.75rem;margin-bottom:1rem}
.results-box{background:#fff;border-radius:var(--r);box-shadow:0 1px 3px rgba(0,0,0,.08);border:1px solid var(--g200);padding:1.5rem}
.health-score{text-align:center;padding:1.5rem;background:linear-gradient(135deg,var(--g50),#fff);border-radius:var(--r);margin-bottom:1.25rem}
.health-num{font-size:4rem;font-weight:700;background:linear-gradient(135deg,var(--c),var(--c2));-webkit-background-clip:text;-webkit-text-fill-color:transparent;line-height:1}
.health-stat{font-size:1.15rem;font-weight:500;margin-top:.35rem}
.health-stat.healthy{color:var(--c)}
.health-stat.moderate{color:var(--yellow)}
.health-stat.at-risk{color:var(--red)}
.conf-badge{display:inline-block;padding:.3rem .65rem;border-radius:2rem;font-size:.75rem;font-weight:500;margin-top:.6rem}
.conf-badge.high{background:#d1fae5;color:#059669}
.conf-badge.med{background:#fef3c7;color:#d97706}
.conf-badge.low{background:#fee2e2;color:#dc2626}
.breakdown{display:grid;grid-template-columns:repeat(4,1fr);gap:.75rem;margin-top:1.25rem}
.bd-card{background:var(--g50);padding:1rem;border-radius:8px;text-align:center}
.bd-card .ico{font-size:1.25rem;margin-bottom:.35rem}
.bd-card .val{font-size:1.35rem;font-weight:700;color:var(--g900)}
.bd-card .lbl{font-size:.75rem;color:var(--g500);margin-top:.2rem}
.ndvi-trend{margin-top:1.25rem;padding:1rem;background:var(--g50);border-radius:8px}
.ndvi-trend h4{font-size:.85rem;font-weight:500;margin-bottom:.75rem}
.trend-chart{display:flex;align-items:flex-end;gap:.25rem;height:70px}
.trend-bar{flex:1;background:linear-gradient(to top,var(--c3),var(--c2));border-radius:3px 3px 0 0;min-height:6px;transition:.3s}
.zones-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:.75rem}
.zone{text-align:center;padding:1.25rem .75rem;border-radius:8px}
.zone.stressed{background:linear-gradient(135deg,#fee2e2,#fecaca)}
.zone.stressed .pct{color:#dc2626}
.zone.sparse{background:linear-gradient(135deg,#fef3c7,#fde68a)}
.zone.sparse .pct{color:#d97706}
.zone.healthy{background:linear-gradient(135deg,#d1fae5,#a7f3d0)}
.zone.healthy .pct{color:#059669}
.zone.dense{background:linear-gradient(135deg,#cffafe,#a5f3fc)}
.zone.dense .pct{color:#0891b2}
.zone .pct{font-size:2.25rem;font-weight:700}
.zone .lbl{font-size:.85rem;color:var(--g600);margin-top:.2rem}

/* LANDOWNERS TABLE */
.tbl{width:100%;border-collapse:collapse}
.tbl th,.tbl td{padding:.85rem;text-align:left;border-bottom:1px solid var(--g100)}
.tbl th{font-size:.75rem;font-weight:600;color:var(--g500);text-transform:uppercase;letter-spacing:.5px}
.tbl tr:hover{background:var(--g50)}
.usr-cell{display:flex;align-items:center;gap:.6rem}
.usr-cell .av{width:32px;height:32px;border-radius:50%;background:var(--g200);display:flex;align-items:center;justify-content:center;font-size:.7rem;font-weight:600;color:var(--g600)}
.st-badge{padding:.2rem .6rem;border-radius:2rem;font-size:.7rem;font-weight:500}
.st-badge.active{background:#d1fae5;color:#059669}
.st-badge.pending{background:#fef3c7;color:#d97706}

/* MODALS */
.modal{display:none;position:fixed;inset:0;background:rgba(0,0,0,.5);z-index:1000;align-items:center;justify-content:center;padding:1rem}
.modal.on{display:flex}
.modal-box{background:#fff;border-radius:var(--r);width:100%;max-width:480px;max-height:90vh;overflow:auto;animation:modalIn .2s ease}
@keyframes modalIn{from{opacity:0;transform:scale(.95)}to{opacity:1;transform:scale(1)}}
.modal-hdr{display:flex;justify-content:space-between;align-items:center;padding:1rem 1.25rem;border-bottom:1px solid var(--g100)}
.modal-hdr h2{font-size:1.05rem;font-weight:600}
.modal-x{background:none;border:none;font-size:1.4rem;cursor:pointer;color:var(--g400)}
.modal-body{padding:1.25rem}
.modal-acts{display:flex;gap:.6rem;margin-top:1.25rem}
.modal-acts .btn{flex:1}
.geo-preview{background:var(--g50);border:1px solid var(--g200);padding:.75rem;border-radius:8px;font-family:monospace;font-size:.7rem;max-height:100px;overflow:auto}

/* TOAST */
#toast{position:fixed;top:.75rem;right:.75rem;z-index:2000;display:flex;flex-direction:column;gap:.4rem}
.toast{padding:.75rem 1rem;border-radius:8px;box-shadow:0 4px 12px rgba(0,0,0,.15);animation:slideIn .3s ease;font-size:.85rem;font-weight:500;display:flex;align-items:center;gap:.4rem}
.toast.ok{background:var(--c);color:#fff}
.toast.err{background:var(--red);color:#fff}
.toast.warn{background:var(--yellow);color:#fff}
.toast.info{background:var(--g800);color:#fff}
@keyframes slideIn{from{transform:translateX(100%);opacity:0}to{transform:translateX(0);opacity:1}}

/* LOADING */
.loading{display:none;position:fixed;inset:0;background:rgba(255,255,255,.95);z-index:3000;align-items:center;justify-content:center;flex-direction:column;gap:.75rem}
.loading.on{display:flex}
.spin{width:42px;height:42px;border:3px solid var(--g200);border-top-color:var(--c);border-radius:50%;animation:sp .8s linear infinite}
@keyframes sp{to{transform:rotate(360deg)}}

/* EMPTY */
.empty{text-align:center;padding:3rem 1.5rem}
.empty .ico{font-size:3.5rem;margin-bottom:.75rem;opacity:.5}
.empty h3{font-size:1rem;font-weight:600;color:var(--g700);margin-bottom:.35rem}
.empty p{color:var(--g500);font-size:.9rem}

/* ROLE VISIBILITY */
.c-only{display:none}
.l-only{display:none}
body.r-c .c-only{display:flex}
body.r-l .l-only{display:flex}
body.r-c .l-only{display:none!important}
body.r-l .c-only{display:none!important}
</style>
</head>
<body>

<!-- LOGIN SCREEN -->
<div id="login" class="screen active">
<div class="login-box">
<div class="login-hdr">
<div class="login-logo">🌱</div>
<h1>Landroid</h1>
<p>AI-Powered Land Intelligence Platform</p>
</div>
<form id="login-form">
<div class="roles">
<div class="role on" data-r="consultant">
<div class="ico">👨‍💼</div>
<div class="ttl">Land Consultant</div>
<div class="dsc">Manage parcels & clients</div>
</div>
<div class="role" data-r="landowner">
<div class="ico">🏡</div>
<div class="ttl">Landowner</div>
<div class="dsc">View my land reports</div>
</div>
</div>
<div class="fgrp">
<label>Email Address</label>
<input type="email" id="in-email" value="consultant@test.com" required>
</div>
<div class="fgrp">
<label>Full Name</label>
<input type="text" id="in-name" value="Test Consultant" required>
</div>
<input type="hidden" id="in-role" value="consultant">
<button type="submit" class="btn btn-p btn-w btn-l">Sign In to Dashboard</button>
</form>
</div>
</div>

<!-- DASHBOARD -->
<div id="dash" class="screen">
<nav class="side">
<div class="side-hdr">
<div class="side-logo">🌱</div>
<span class="side-brand">Landroid</span>
</div>
<div class="side-role" id="side-role">Land Consultant</div>
<ul class="nav">
<li class="nav-sec">Main</li>
<li class="nav-item on" data-v="home"><span class="nav-ico">🏠</span><span>Dashboard</span></li>
<li class="nav-item" data-v="map"><span class="nav-ico">🗺️</span><span>Map View</span></li>
<li class="nav-item" data-v="parcels"><span class="nav-ico">📋</span><span>My Parcels</span></li>
<li class="nav-item" data-v="analysis"><span class="nav-ico">📊</span><span>AI Analysis</span></li>
<li class="nav-sec c-only" style="display:none">Management</li>
<li class="nav-item c-only" data-v="landowners" style="display:none"><span class="nav-ico">👥</span><span>Landowners</span></li>
</ul>
<div class="side-foot">
<div class="usr-card">
<div class="usr-av" id="usr-av">TC</div>
<div class="usr-info">
<div class="usr-name" id="usr-name">Test Consultant</div>
<div class="usr-email" id="usr-email">consultant@test.com</div>
</div>
</div>
<button class="btn-out" id="logout-btn">Sign Out</button>
</div>
</nav>

<main class="main">
<!-- HOME -->
<div id="v-home" class="view active">
<header class="top">
<div class="top-ttl"><h1>Dashboard</h1><p id="welcome">Welcome back</p></div>
</header>
<div class="pad">
<div class="stats">
<div class="stat"><div class="ico gr">📋</div><div class="val" id="s-parcels">0</div><div class="lbl">Total Parcels</div></div>
<div class="stat"><div class="ico bl">📐</div><div class="val" id="s-area">0 ha</div><div class="lbl">Total Area</div></div>
<div class="stat c-only" style="display:none"><div class="ico pu">👥</div><div class="val" id="s-lo">0</div><div class="lbl">Landowners</div></div>
<div class="stat"><div class="ico or">🔬</div><div class="val" id="s-ai">0</div><div class="lbl">AI Analyses</div></div>
</div>
<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:1rem">
<h2 style="font-size:1rem;font-weight:600">Recent Parcels</h2>
<button class="btn btn-p c-only" id="home-add" style="display:none">+ Add Parcel</button>
</div>
<div class="pgrid" id="home-grid"></div>
</div>
</div>

<!-- MAP -->
<div id="v-map" class="view">
<div class="map-wrap">
<div id="map"></div>
<div class="layer-panel">
<h4>Map Layers</h4>
<label class="layer-item"><input type="checkbox" checked id="lyr-sat"> Satellite</label>
<label class="layer-item"><input type="checkbox" checked id="lyr-parcels"> Parcels</label>
</div>
<div class="map-ctrl c-only" style="display:none">
<button class="map-btn" id="draw-btn">✏️ Draw Parcel</button>
<button class="map-btn hide" id="cancel-btn">❌ Cancel</button>
</div>
</div>
</div>

<!-- PARCELS -->
<div id="v-parcels" class="view">
<header class="top">
<div class="top-ttl"><h1>My Parcels</h1><p>View and manage land parcels</p></div>
<div class="c-only" style="display:none"><button class="btn btn-p" id="add-btn">+ Add New Parcel</button></div>
</header>
<div class="pad"><div class="pgrid" id="parcels-grid"></div></div>
</div>

<!-- ANALYSIS -->
<div id="v-analysis" class="view">
<header class="top">
<div class="top-ttl"><h1>AI Analysis</h1><p>Land health, plant zones & tree detection</p></div>
</header>
<div class="pad">
<div class="analysis-box">
<div class="analysis-card">
<label class="fgrp" style="margin-bottom:0">
<span style="font-size:.85rem;font-weight:500;color:var(--g700)">Select Parcel for Analysis</span>
<select id="analysis-sel" class="fgrp" style="margin-top:.5rem;padding:.7rem;border:1.5px solid var(--g200);border-radius:8px;font-size:.9rem;width:100%">
<option value="">— Choose a parcel —</option>
</select>
</label>
</div>
<div class="analysis-acts" style="grid-template-columns:1fr 1fr 1fr;">
<button class="btn btn-g btn-l" id="run-health" disabled>🏥 Land Health</button>
<button class="btn btn-b btn-l" id="run-zones" disabled>🌿 Plant Zones</button>
<button class="btn btn-y btn-l" id="run-trees" disabled>🌳 Tree Detection</button>
</div>
<div class="results-box" id="results">
<div class="empty">
<div class="ico">📊</div>
<h3>No Analysis Yet</h3>
<p>Select a parcel and run an analysis to see AI-powered insights</p>
</div>
</div>
</div>
</div>
</div>

<!-- LANDOWNERS -->
<div id="v-landowners" class="view">
<header class="top">
<div class="top-ttl"><h1>Landowners</h1><p>Manage your client landowners</p></div>
<div><button class="btn btn-p" id="invite-btn">+ Invite Landowner</button></div>
</header>
<div class="pad">
<div class="card">
<table class="tbl">
<thead><tr><th>Landowner</th><th>Email</th><th>Parcels</th><th>Status</th><th>Actions</th></tr></thead>
<tbody id="lo-tbody"></tbody>
</table>
</div>
</div>
</div>

</main>
</div>

<!-- CREATE PARCEL MODAL -->
<div id="parcel-modal" class="modal">
<div class="modal-box">
<div class="modal-hdr"><h2>Create New Parcel</h2><button class="modal-x" id="m-close">&times;</button></div>
<div class="modal-body">
<form id="parcel-form">
<div class="fgrp"><label>Parcel Name</label><input type="text" id="p-name" placeholder="e.g. North Field Plot" required></div>
<div class="fgrp"><label>Assign to Landowner</label><select id="p-lo" required><option value="">— Select landowner —</option></select></div>
<div class="fgrp"><label>Boundary (GeoJSON)</label><div class="geo-preview" id="geo-preview">Draw a polygon on the map first</div></div>
<div class="modal-acts">
<button type="button" class="btn btn-s" id="m-cancel">Cancel</button>
<button type="submit" class="btn btn-p" id="m-submit" disabled>Create Parcel</button>
</div>
</form>
</div>
</div>
</div>

<!-- DETAIL MODAL -->
<div id="detail-modal" class="modal">
<div class="modal-box" style="max-width:550px">
<div class="modal-hdr"><h2>Parcel Details</h2><button class="modal-x" id="d-close">&times;</button></div>
<div class="modal-body" id="detail-body"></div>
</div>
</div>

<div id="toast"></div>
<div id="loading" class="loading"><div class="spin"></div><p>Loading...</p></div>

<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="https://unpkg.com/leaflet-draw@1.0.4/dist/leaflet.draw.js"></script>
<script>
const API=location.origin;
let user=null,token=null,map=null,drawnItems=null,drawCtrl=null;
let parcels=[],users=[],curGeo=null,aiCount=0;

const $=id=>document.getElementById(id);
const show=()=>$('loading').classList.add('on');
const hide=()=>$('loading').classList.remove('on');
const toast=(m,t='info')=>{const d=document.createElement('div');d.className=`toast ${t}`;d.innerHTML=`<span>${t==='ok'?'✓':t==='err'?'✕':'ℹ'}</span> ${m}`;$('toast').appendChild(d);setTimeout(()=>d.remove(),4000)};
const fmtArea=s=>s>=10000?`${(s/10000).toFixed(2)} ha`:`${Math.round(s)} m²`;
const fmtDate=s=>new Date(s).toLocaleDateString('en-US',{year:'numeric',month:'short',day:'numeric'});
const mkJWT=u=>btoa(JSON.stringify({alg:'HS256',typ:'JWT'}))+'.'+btoa(JSON.stringify({sub:u.id,email:u.email,role:u.role,iat:Date.now()/1000|0}))+'.mock';

// Role selection
document.querySelectorAll('.role').forEach(r=>{
r.onclick=()=>{
document.querySelectorAll('.role').forEach(x=>x.classList.remove('on'));
r.classList.add('on');
$('in-role').value=r.dataset.r;
if(r.dataset.r==='landowner'){$('in-email').value='landowner@test.com';$('in-name').value='Test Landowner';}
else{$('in-email').value='consultant@test.com';$('in-name').value='Test Consultant';}
}});

async function api(ep,opt={}){
const h={'Content-Type':'application/json',...opt.headers};
if(token)h['Authorization']=`Bearer ${token}`;
const r=await fetch(`${API}${ep}`,{...opt,headers:h});
if(!r.ok){const e=await r.json().catch(()=>({}));throw new Error(e.detail||`HTTP ${r.status}`);}
return r.json();
}

async function login(data){
try{show();
const r=await fetch(`${API}/users/ensure?email=${encodeURIComponent(data.email)}&name=${encodeURIComponent(data.name)}&role=${encodeURIComponent(data.role)}`,{method:'POST'});
if(!r.ok)throw new Error('Login failed');
const u=await r.json();
user={id:u.id,name:u.name,email:u.email,role:u.role};
token=mkJWT(user);
localStorage.setItem('lu',JSON.stringify(user));
localStorage.setItem('lt',token);
await loadUsers();
setupDash();
loadParcels();
}catch(e){toast('Login failed: '+e.message,'err');}
finally{hide();}
}

function logout(){
user=null;token=null;
localStorage.clear();
document.body.classList.remove('r-c','r-l');
$('login').classList.add('active');
$('dash').classList.remove('active');
}

async function checkAuth(){
const s=localStorage.getItem('lu'),t=localStorage.getItem('lt');
if(s&&t){user=JSON.parse(s);token=t;await loadUsers();setupDash();loadParcels();}
}

async function loadUsers(){try{users=await api('/users');}catch{users=[];}}

function setupDash(){
$('login').classList.remove('active');
$('dash').classList.add('active');
document.body.classList.remove('r-c','r-l');
document.body.classList.add(`r-${user.role==='consultant'?'c':'l'}`);
$('usr-name').textContent=user.name;
$('usr-email').textContent=user.email;
$('usr-av').textContent=user.name.split(' ').map(n=>n[0]).join('').toUpperCase();
$('side-role').textContent=user.role==='consultant'?'Land Consultant':'Landowner';
$('welcome').textContent=`Welcome back, ${user.name}`;
setTimeout(()=>{if(!map)initMap();},100);
}

function goView(n){
document.querySelectorAll('.view').forEach(v=>v.classList.remove('active'));
document.querySelectorAll('.nav-item').forEach(i=>i.classList.remove('on'));
$(`v-${n}`).classList.add('active');
document.querySelector(`[data-v="${n}"]`)?.classList.add('on');
if(n==='map'&&map)setTimeout(()=>map.invalidateSize(),100);
if(n==='landowners')renderLO();
}

function initMap(){
map=L.map('map').setView([13.0827,80.2707],10);
L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',{attribution:'Esri'}).addTo(map);
drawnItems=new L.FeatureGroup();
map.addLayer(drawnItems);
drawCtrl=new L.Control.Draw({draw:{polygon:{allowIntersection:false,shapeOptions:{color:'#10b981',weight:3}},polyline:false,circle:false,rectangle:false,marker:false,circlemarker:false},edit:{featureGroup:drawnItems,remove:true}});
map.on(L.Draw.Event.CREATED,e=>{
drawnItems.addLayer(e.layer);
curGeo=e.layer.toGeoJSON().geometry;
$('geo-preview').innerHTML=`<pre>${JSON.stringify(curGeo,null,2)}</pre>`;
$('m-submit').disabled=false;
openModal();
});
loadMapParcels();
}

function startDraw(){
if(!map)return;
drawnItems.clearLayers();
new L.Draw.Polygon(map,drawCtrl.options.draw.polygon).enable();
$('draw-btn').classList.add('hide');
$('cancel-btn').classList.remove('hide');
}

function cancelDraw(){
drawnItems.clearLayers();
curGeo=null;
$('draw-btn').classList.remove('hide');
$('cancel-btn').classList.add('hide');
}

function loadMapParcels(){
if(!map)return;
map.eachLayer(l=>{if(l.options?.isPcl)map.removeLayer(l);});
parcels.forEach(p=>{
if(p.boundary_geojson?.coordinates?.length){
const ly=L.geoJSON(p.boundary_geojson,{style:{color:'#10b981',weight:2,fillOpacity:.3},isPcl:true}).addTo(map);
ly.bindPopup(`<strong>${p.name||'Parcel'}</strong><br>Area: ${fmtArea(p.area_sq_meters||0)}<br><button onclick="showDetail('${p.id}')" style="margin-top:8px;padding:6px 12px;background:#059669;color:white;border:none;border-radius:6px;cursor:pointer;">View</button>`);
}});
if(parcels.length&&parcels[0].boundary_geojson?.coordinates?.length){
try{const b=L.geoJSON(parcels.map(p=>p.boundary_geojson).filter(g=>g?.coordinates?.length)).getBounds();if(b.isValid())map.fitBounds(b,{padding:[50,50]});}catch{}
}
}

async function loadParcels(){
try{show();
const r=await api('/parcels');
parcels=await Promise.all(r.items.map(async i=>{try{return await api(`/parcels/${i.id}`);}catch{return i;}}));
updateStats();
renderParcels();
loadMapParcels();
updateAnalysisSel();
}catch(e){toast('Failed to load parcels: '+e.message,'err');}
finally{hide();}
}

function updateStats(){
$('s-parcels').textContent=parcels.length;
const tot=parcels.reduce((s,p)=>s+(p.area_sq_meters||0),0);
$('s-area').textContent=fmtArea(tot);
const lo=users.filter(u=>u.role==='landowner');
$('s-lo').textContent=lo.length;
$('s-ai').textContent=aiCount;
}

function renderParcels(){
const h=parcels.length?parcels.map(p=>`
<div class="pcard">
<div class="pcard-hdr"><h3>${p.name||'Land Parcel'}</h3><span>${p.id.substring(0,8)}...</span><span class="pcard-badge">Active</span></div>
<div class="pcard-body">
<div class="pstat"><span class="pstat-lbl">Area</span><span class="pstat-val">${fmtArea(p.area_sq_meters||0)}</span></div>
<div class="pstat"><span class="pstat-lbl">Created</span><span class="pstat-val">${fmtDate(p.created_at)}</span></div>
</div>
<div class="pcard-acts">
<button class="btn btn-s" onclick="showDetail('${p.id}')">View</button>
<button class="btn btn-g" onclick="runHealth('${p.id}')">Analyze</button>
</div>
</div>`).join(''):`<div class="empty" style="grid-column:1/-1"><div class="ico">🗺️</div><h3>No Parcels Yet</h3><p>${user.role==='consultant'?'Draw a parcel on the map to get started':'Your consultant has not assigned any parcels yet'}</p></div>`;
$('parcels-grid').innerHTML=h;
$('home-grid').innerHTML=h;
}

function renderLO(){
const lo=users.filter(u=>u.role==='landowner');
$('lo-tbody').innerHTML=lo.length?lo.map(u=>{
const up=parcels.filter(p=>p.landowner_id===u.id);
return`<tr>
<td><div class="usr-cell"><div class="av">${(u.name||'?').split(' ').map(n=>n[0]).join('').toUpperCase()}</div><span>${u.name||'Unknown'}</span></div></td>
<td>${u.email}</td>
<td>${up.length}</td>
<td><span class="st-badge active">Active</span></td>
<td><button class="btn btn-s" style="padding:.4rem .6rem;font-size:.75rem;">View Parcels</button></td>
</tr>`;}).join(''):'<tr><td colspan="5" style="text-align:center;padding:1.5rem;color:#6b7280;">No landowners yet</td></tr>';
}

function updateAnalysisSel(){
$('analysis-sel').innerHTML='<option value="">— Choose a parcel —</option>'+parcels.map(p=>`<option value="${p.id}">${p.name||'Parcel'} (${fmtArea(p.area_sq_meters||0)})</option>`).join('');
}

async function createParcel(name,loId,geo){
try{show();
await api('/parcels',{method:'POST',body:JSON.stringify({landowner_id:loId,geojson:geo,name})});
toast('Parcel created successfully!','ok');
closeModal();
loadParcels();
}catch(e){toast('Failed: '+e.message,'err');}
finally{hide();}
}

async function showDetail(id){
try{show();
const p=await api(`/parcels/${id}`);
$('detail-body').innerHTML=`
<div style="display:grid;gap:1rem;">
<div class="breakdown" style="grid-template-columns:1fr 1fr;">
<div class="bd-card"><div class="lbl">Area</div><div class="val">${fmtArea(p.area_sq_meters||0)}</div></div>
<div class="bd-card"><div class="lbl">Created</div><div class="val" style="font-size:1rem;">${fmtDate(p.created_at)}</div></div>
</div>
<div style="padding:.85rem;background:var(--g50);border-radius:8px;font-size:.8rem;color:var(--g600);"><strong>ID:</strong> ${p.id}</div>
<div style="display:flex;gap:.6rem;margin-top:.5rem;">
<button class="btn btn-g" onclick="runHealth('${p.id}');closeDetail();" style="flex:1;">🏥 Land Health</button>
<button class="btn btn-b" onclick="runZones('${p.id}');closeDetail();" style="flex:1;">🌿 Plant Zones</button>
</div>
</div>`;
$('detail-modal').classList.add('on');
}catch(e){toast('Failed: '+e.message,'err');}
finally{hide();}
}

function closeDetail(){$('detail-modal').classList.remove('on');}

async function runHealth(id){
try{show();
const r=await api(`/ai/land-health/${id}`,{method:'POST'});
aiCount++;updateStats();
goView('analysis');
$('analysis-sel').value=id;
const cc=r.confidence>=0.8?'high':r.confidence>=0.6?'med':'low';
const sc=r.status.toLowerCase().replace(' ','-');
$('results').innerHTML=`
<div class="health-score">
<div class="health-num">${r.score.toFixed(1)}</div>
<div class="health-stat ${sc}">${r.status}</div>
<span class="conf-badge ${cc}">${(r.confidence*100).toFixed(0)}% confidence</span>
</div>
<h4 style="font-weight:600;margin-bottom:.75rem;">Score Breakdown (NDVI 40%, Rainfall 30%, Soil 20%, Temp 10%)</h4>
<div class="breakdown">
<div class="bd-card"><div class="ico">🌿</div><div class="val">${r.breakdown.ndvi}</div><div class="lbl">NDVI</div></div>
<div class="bd-card"><div class="ico">🌧️</div><div class="val">${r.breakdown.rainfall}</div><div class="lbl">Rainfall</div></div>
<div class="bd-card"><div class="ico">🪨</div><div class="val">${r.breakdown.soil}</div><div class="lbl">Soil</div></div>
<div class="bd-card"><div class="ico">🌡️</div><div class="val">${r.breakdown.temperature}</div><div class="lbl">Temp</div></div>
</div>
<div class="ndvi-trend">
<h4>NDVI Historical Trend (${r.ndvi_trend.length} periods)</h4>
<div class="trend-chart">${r.ndvi_trend.map(v=>`<div class="trend-bar" style="height:${v*100}%;" title="${v.toFixed(3)}"></div>`).join('')}</div>
</div>`;
toast('Land health analysis complete!','ok');
}catch(e){toast('Analysis failed: '+e.message,'err');}
finally{hide();}
}

async function runZones(id){
try{show();
const r=await api(`/ai/plant-zones/${id}`,{method:'POST'});
aiCount++;updateStats();
goView('analysis');
$('analysis-sel').value=id;
$('results').innerHTML=`
<h4 style="text-align:center;font-weight:600;margin-bottom:1.25rem;">Plant Health Zone Distribution</h4>
<div class="zones-grid">
<div class="zone stressed"><div class="pct">${r.stressed.toFixed(1)}%</div><div class="lbl">Stressed</div></div>
<div class="zone sparse"><div class="pct">${r.sparse.toFixed(1)}%</div><div class="lbl">Sparse</div></div>
<div class="zone healthy"><div class="pct">${r.healthy.toFixed(1)}%</div><div class="lbl">Healthy</div></div>
<div class="zone dense"><div class="pct">${r.dense.toFixed(1)}%</div><div class="lbl">Dense</div></div>
</div>
<p style="text-align:center;margin-top:1.25rem;color:var(--g500);font-size:.85rem;">NDVI Classification: Stressed (&lt;0.2) | Sparse (0.2-0.4) | Healthy (0.4-0.6) | Dense (&gt;0.6)</p>`;
toast('Plant zones analysis complete!','ok');
}catch(e){toast('Analysis failed: '+e.message,'err');}
finally{hide();}
}

async function runTrees(id){
try{show();
const r=await api(`/ai/tree-detection/${id}`,{method:'POST'});
aiCount++;updateStats();
goView('analysis');
$('analysis-sel').value=id;
const cc=r.confidence>=0.8?'high':r.confidence>=0.6?'med':'low';
$('results').innerHTML=`
<div class="health-score">
<div class="health-num">${r.total_count}</div>
<div class="health-stat healthy">Trees Detected</div>
<span class="conf-badge ${cc}">${(r.confidence*100).toFixed(0)}% confidence</span>
</div>
<h4 style="font-weight:600;margin-bottom:.75rem;">Tree Detection Summary</h4>
<div class="breakdown">
<div class="bd-card"><div class="ico">🌳</div><div class="val">${r.total_count}</div><div class="lbl">Total Trees</div></div>
<div class="bd-card"><div class="ico">⚠️</div><div class="val">${r.stressed_count}</div><div class="lbl">Stressed</div></div>
<div class="bd-card"><div class="ico">📊</div><div class="val">${r.density_per_acre}</div><div class="lbl">per Acre</div></div>
<div class="bd-card"><div class="ico">📐</div><div class="val">${r.median_canopy_area_sqm}</div><div class="lbl">Avg m²</div></div>
</div>
<div style="margin-top:1.25rem;padding:1rem;background:var(--g50);border-radius:8px;">
<h4 style="font-size:.85rem;font-weight:500;margin-bottom:.5rem;">Analysis Notes</h4>
<p style="font-size:.8rem;color:var(--g600);">Detected ${r.total_count} tree canopies using blob detection. ${r.stressed_count} trees (${((r.stressed_count/r.total_count)*100).toFixed(1)}%) are flagged as potentially stressed due to smaller canopy size compared to the median.</p>
</div>`;
toast('Tree detection complete!','ok');
}catch(e){toast('Tree detection failed: '+e.message,'err');}
finally{hide();}
}

function openModal(){
$('parcel-modal').classList.add('on');
const lo=users.filter(u=>u.role==='landowner');
$('p-lo').innerHTML='<option value="">— Select landowner —</option>'+(lo.length?lo:users).map(u=>`<option value="${u.id}">${u.name} (${u.email})</option>`).join('');
}

function closeModal(){
$('parcel-modal').classList.remove('on');
curGeo=null;
$('geo-preview').innerHTML='Draw a polygon on the map first';
$('m-submit').disabled=true;
$('p-name').value='';
cancelDraw();
}

// Events
document.addEventListener('DOMContentLoaded',()=>{
$('login-form').onsubmit=e=>{e.preventDefault();login({name:$('in-name').value,email:$('in-email').value,role:$('in-role').value});};
$('logout-btn').onclick=logout;
document.querySelectorAll('.nav-item').forEach(i=>i.onclick=()=>goView(i.dataset.v));
$('draw-btn')?.addEventListener('click',startDraw);
$('cancel-btn')?.addEventListener('click',cancelDraw);
$('add-btn')?.addEventListener('click',()=>{goView('map');setTimeout(startDraw,300);});
$('home-add')?.addEventListener('click',()=>{goView('map');setTimeout(startDraw,300);});
$('m-close').onclick=closeModal;
$('m-cancel').onclick=closeModal;
$('parcel-form').onsubmit=e=>{e.preventDefault();const lo=$('p-lo').value,nm=$('p-name').value;if(curGeo&&lo)createParcel(nm,lo,curGeo);};
$('d-close').onclick=closeDetail;
$('analysis-sel').onchange=e=>{const h=!!e.target.value;$('run-health').disabled=!h;$('run-zones').disabled=!h;$('run-trees').disabled=!h;};
$('run-health').onclick=()=>{const id=$('analysis-sel').value;if(id)runHealth(id);};
$('run-zones').onclick=()=>{const id=$('analysis-sel').value;if(id)runZones(id);};
$('run-trees').onclick=()=>{const id=$('analysis-sel').value;if(id)runTrees(id);};
checkAuth();
});

// Expose global
window.showDetail=showDetail;
window.runHealth=runHealth;
window.runZones=runZones;
window.runTrees=runTrees;
window.closeDetail=closeDetail;
</script>
</body>
</html>'''


@app.get("/", response_class=HTMLResponse)
async def root():
    return FRONTEND_HTML


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(parcels_router)
app.include_router(ai_router)
app.include_router(users_router)
