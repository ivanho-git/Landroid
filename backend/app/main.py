from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from app.routes.ai import router as ai_router
from app.routes.ndvi import router as ndvi_router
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

FRONTEND_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <title>Landroid - AI Land Intelligence Platform</title>
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <link rel="stylesheet" href="https://unpkg.com/leaflet-draw@1.0.4/dist/leaflet.draw.css" />
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        *, *::before, *::after { margin: 0; padding: 0; box-sizing: border-box; }
        :root {
            --primary: #059669; --primary-light: #10b981; --primary-dark: #047857;
            --secondary: #3b82f6; --danger: #ef4444; --warning: #f59e0b; --purple: #8b5cf6;
            --gray-50: #f9fafb; --gray-100: #f3f4f6; --gray-200: #e5e7eb; --gray-300: #d1d5db;
            --gray-400: #9ca3af; --gray-500: #6b7280; --gray-600: #4b5563; --gray-700: #374151;
            --gray-800: #1f2937; --gray-900: #111827;
            --radius: 12px; --radius-sm: 8px; --radius-lg: 16px;
            --shadow: 0 1px 3px 0 rgb(0 0 0 / 0.1), 0 1px 2px -1px rgb(0 0 0 / 0.1);
            --shadow-md: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1);
            --shadow-lg: 0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1);
        }
        body { font-family: 'Inter', sans-serif; background: var(--gray-100); color: var(--gray-900); line-height: 1.5; }
        .screen { display: none; min-height: 100vh; }
        .screen.active { display: flex; }
        .view { display: none; }
        .view.active { display: block; }

        /* LOGIN */
        #login-screen {
            background: linear-gradient(135deg, var(--gray-900) 0%, var(--gray-800) 50%, var(--primary-dark) 100%);
            align-items: center; justify-content: center; padding: 2rem;
        }
        .login-card { background: white; padding: 2.5rem; border-radius: var(--radius-lg); box-shadow: var(--shadow-lg); width: 100%; max-width: 440px; }
        .login-header { text-align: center; margin-bottom: 2rem; }
        .login-logo { width: 72px; height: 72px; background: linear-gradient(135deg, var(--primary), var(--primary-light)); border-radius: var(--radius); display: flex; align-items: center; justify-content: center; margin: 0 auto 1rem; font-size: 2.5rem; }
        .login-header h1 { font-size: 1.875rem; font-weight: 700; margin-bottom: 0.25rem; }
        .login-header p { color: var(--gray-500); }
        .role-selector { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin-bottom: 1.5rem; }
        .role-card { padding: 1.25rem; border: 2px solid var(--gray-200); border-radius: var(--radius); cursor: pointer; text-align: center; transition: all 0.2s; }
        .role-card:hover { border-color: var(--primary-light); }
        .role-card.active { border-color: var(--primary); background: rgba(5, 150, 105, 0.05); }
        .role-card .icon { font-size: 2rem; margin-bottom: 0.5rem; }
        .role-card .title { font-weight: 600; color: var(--gray-800); }
        .role-card .desc { font-size: 0.8rem; color: var(--gray-500); margin-top: 0.25rem; }
        .form-group { margin-bottom: 1.25rem; }
        .form-label { display: block; font-size: 0.875rem; font-weight: 500; color: var(--gray-700); margin-bottom: 0.5rem; }
        .form-input { width: 100%; padding: 0.75rem 1rem; font-size: 0.95rem; border: 1.5px solid var(--gray-200); border-radius: var(--radius-sm); transition: all 0.2s; }
        .form-input:focus { outline: none; border-color: var(--primary); box-shadow: 0 0 0 3px rgba(5, 150, 105, 0.1); }
        .btn { display: inline-flex; align-items: center; justify-content: center; gap: 0.5rem; padding: 0.75rem 1.25rem; font-size: 0.95rem; font-weight: 500; border: none; border-radius: var(--radius-sm); cursor: pointer; transition: all 0.2s; }
        .btn-primary { background: var(--primary); color: white; }
        .btn-primary:hover { background: var(--primary-dark); }
        .btn-secondary { background: var(--gray-100); color: var(--gray-700); border: 1.5px solid var(--gray-200); }
        .btn-success { background: var(--primary); color: white; }
        .btn-info { background: var(--secondary); color: white; }
        .btn-warning { background: var(--warning); color: white; }
        .btn-danger { background: var(--danger); color: white; }
        .btn-block { width: 100%; }
        .btn:disabled { opacity: 0.5; cursor: not-allowed; }
        .btn-lg { padding: 1rem 1.5rem; font-size: 1rem; }

        /* DASHBOARD */
        #dashboard-screen { display: none; }
        #dashboard-screen.active { display: flex; }
        .sidebar { width: 260px; background: var(--gray-900); color: white; display: flex; flex-direction: column; position: fixed; height: 100vh; left: 0; top: 0; z-index: 100; }
        .sidebar-header { padding: 1.25rem 1.5rem; display: flex; align-items: center; gap: 0.75rem; border-bottom: 1px solid rgba(255,255,255,0.08); }
        .sidebar-logo { width: 40px; height: 40px; background: linear-gradient(135deg, var(--primary), var(--primary-light)); border-radius: var(--radius-sm); display: flex; align-items: center; justify-content: center; font-size: 1.25rem; }
        .sidebar-brand { font-size: 1.25rem; font-weight: 600; }
        .sidebar-role { margin: 1rem 1.5rem; padding: 0.5rem 0.75rem; background: rgba(255,255,255,0.05); border-radius: var(--radius-sm); font-size: 0.8rem; color: var(--primary-light); text-transform: uppercase; letter-spacing: 0.5px; }
        .nav-menu { list-style: none; padding: 0.5rem 0; flex: 1; overflow-y: auto; }
        .nav-section { padding: 0.75rem 1.5rem 0.5rem; font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.5px; color: var(--gray-500); }
        .nav-item { display: flex; align-items: center; gap: 0.75rem; padding: 0.875rem 1.5rem; cursor: pointer; color: var(--gray-400); font-size: 0.95rem; transition: all 0.2s; border-left: 3px solid transparent; }
        .nav-item:hover { background: rgba(255,255,255,0.05); color: white; }
        .nav-item.active { background: rgba(5, 150, 105, 0.1); color: var(--primary-light); border-left-color: var(--primary-light); }
        .nav-icon { font-size: 1.25rem; width: 24px; text-align: center; }
        .sidebar-footer { padding: 1rem 1.5rem; border-top: 1px solid rgba(255,255,255,0.08); }
        .user-card { display: flex; align-items: center; gap: 0.75rem; margin-bottom: 0.75rem; }
        .user-avatar { width: 42px; height: 42px; border-radius: 50%; background: linear-gradient(135deg, var(--primary), var(--primary-light)); display: flex; align-items: center; justify-content: center; font-weight: 600; font-size: 0.9rem; }
        .user-info { flex: 1; min-width: 0; }
        .user-name { font-weight: 500; font-size: 0.9rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
        .user-email { font-size: 0.75rem; color: var(--gray-400); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
        .btn-logout { width: 100%; padding: 0.6rem; background: transparent; border: 1px solid var(--gray-600); color: var(--gray-400); border-radius: var(--radius-sm); cursor: pointer; font-size: 0.85rem; transition: all 0.2s; }
        .btn-logout:hover { border-color: var(--danger); color: var(--danger); }

        .main-content { flex: 1; margin-left: 260px; min-height: 100vh; background: var(--gray-50); }
        .topbar { background: white; padding: 1rem 2rem; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--gray-200); position: sticky; top: 0; z-index: 50; }
        .topbar-title h1 { font-size: 1.25rem; font-weight: 600; }
        .topbar-title p { font-size: 0.85rem; color: var(--gray-500); }
        .topbar-actions { display: flex; gap: 0.75rem; }

        /* DASHBOARD HOME */
        .dashboard-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 1.25rem; padding: 1.5rem 2rem; }
        .stat-card { background: white; border-radius: var(--radius); padding: 1.5rem; box-shadow: var(--shadow); border: 1px solid var(--gray-200); }
        .stat-card .icon { width: 48px; height: 48px; border-radius: var(--radius-sm); display: flex; align-items: center; justify-content: center; font-size: 1.5rem; margin-bottom: 1rem; }
        .stat-card .icon.green { background: rgba(5, 150, 105, 0.1); }
        .stat-card .icon.blue { background: rgba(59, 130, 246, 0.1); }
        .stat-card .icon.purple { background: rgba(139, 92, 246, 0.1); }
        .stat-card .icon.orange { background: rgba(245, 158, 11, 0.1); }
        .stat-card .value { font-size: 2rem; font-weight: 700; color: var(--gray-900); }
        .stat-card .label { font-size: 0.9rem; color: var(--gray-500); margin-top: 0.25rem; }

        /* MAP */
        .map-wrapper { height: calc(100vh - 65px); position: relative; }
        #map { width: 100%; height: 100%; }
        .map-controls { position: absolute; top: 1rem; right: 1rem; z-index: 1000; display: flex; flex-direction: column; gap: 0.5rem; }
        .map-btn { padding: 0.75rem 1rem; background: white; border: none; border-radius: var(--radius-sm); box-shadow: var(--shadow-md); cursor: pointer; font-size: 0.9rem; font-weight: 500; transition: all 0.2s; }
        .map-btn:hover { background: var(--primary); color: white; }
        .layer-panel { position: absolute; top: 1rem; left: 1rem; background: white; border-radius: var(--radius); box-shadow: var(--shadow-lg); padding: 1rem; z-index: 1000; min-width: 200px; }
        .layer-panel h4 { font-size: 0.85rem; font-weight: 600; margin-bottom: 0.75rem; color: var(--gray-700); }
        .layer-item { display: flex; align-items: center; gap: 0.5rem; padding: 0.5rem 0; font-size: 0.9rem; }
        .layer-item input { width: 18px; height: 18px; accent-color: var(--primary); }

        /* CONTENT AREA */
        .content-area { padding: 1.5rem 2rem; }
        .section-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.25rem; }
        .section-header h2 { font-size: 1.125rem; font-weight: 600; }

        /* CARDS */
        .card { background: white; border-radius: var(--radius); box-shadow: var(--shadow); border: 1px solid var(--gray-200); overflow: hidden; }
        .card-header { padding: 1.25rem; border-bottom: 1px solid var(--gray-100); }
        .card-body { padding: 1.25rem; }
        .parcels-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 1.25rem; }
        .parcel-card { background: white; border-radius: var(--radius); overflow: hidden; box-shadow: var(--shadow); border: 1px solid var(--gray-200); transition: all 0.2s; }
        .parcel-card:hover { box-shadow: var(--shadow-md); transform: translateY(-2px); }
        .parcel-card-header { background: linear-gradient(135deg, var(--primary) 0%, var(--primary-dark) 100%); color: white; padding: 1.25rem; position: relative; }
        .parcel-card-header h3 { font-size: 1rem; font-weight: 600; }
        .parcel-card-header span { font-size: 0.8rem; opacity: 0.85; }
        .parcel-badge { position: absolute; top: 1rem; right: 1rem; padding: 0.25rem 0.75rem; border-radius: 2rem; font-size: 0.75rem; font-weight: 500; }
        .parcel-badge.healthy { background: rgba(255,255,255,0.2); }
        .parcel-card-body { padding: 1.25rem; }
        .parcel-stat { display: flex; justify-content: space-between; padding: 0.625rem 0; border-bottom: 1px solid var(--gray-100); }
        .parcel-stat:last-child { border-bottom: none; }
        .parcel-stat-label { color: var(--gray-500); font-size: 0.875rem; }
        .parcel-stat-value { font-weight: 600; }
        .parcel-card-actions { padding: 1rem 1.25rem; background: var(--gray-50); display: flex; gap: 0.5rem; }
        .parcel-card-actions .btn { flex: 1; padding: 0.625rem; font-size: 0.85rem; }

        /* LANDOWNERS LIST */
        .users-table { width: 100%; border-collapse: collapse; }
        .users-table th, .users-table td { padding: 1rem; text-align: left; border-bottom: 1px solid var(--gray-100); }
        .users-table th { font-size: 0.8rem; font-weight: 600; color: var(--gray-500); text-transform: uppercase; letter-spacing: 0.5px; }
        .users-table tr:hover { background: var(--gray-50); }
        .user-cell { display: flex; align-items: center; gap: 0.75rem; }
        .user-cell .avatar { width: 36px; height: 36px; border-radius: 50%; background: var(--gray-200); display: flex; align-items: center; justify-content: center; font-size: 0.8rem; font-weight: 600; color: var(--gray-600); }
        .status-badge { padding: 0.25rem 0.75rem; border-radius: 2rem; font-size: 0.75rem; font-weight: 500; }
        .status-badge.active { background: #d1fae5; color: #059669; }
        .status-badge.pending { background: #fef3c7; color: #d97706; }

        /* ANALYSIS */
        .analysis-container { max-width: 1000px; }
        .analysis-card { background: white; border-radius: var(--radius); box-shadow: var(--shadow); border: 1px solid var(--gray-200); padding: 1.5rem; margin-bottom: 1.25rem; }
        .analysis-actions { display: grid; grid-template-columns: repeat(2, 1fr); gap: 1rem; margin-bottom: 1.25rem; }
        .results-card { background: white; border-radius: var(--radius); box-shadow: var(--shadow); border: 1px solid var(--gray-200); padding: 2rem; }
        .health-score-display { text-align: center; padding: 2rem; background: linear-gradient(135deg, var(--gray-50), white); border-radius: var(--radius); margin-bottom: 1.5rem; }
        .health-score-number { font-size: 4.5rem; font-weight: 700; background: linear-gradient(135deg, var(--primary), var(--primary-light)); -webkit-background-clip: text; -webkit-text-fill-color: transparent; line-height: 1; }
        .health-score-status { font-size: 1.25rem; font-weight: 500; margin-top: 0.5rem; }
        .health-score-status.healthy { color: var(--primary); }
        .health-score-status.moderate { color: var(--warning); }
        .health-score-status.at-risk { color: var(--danger); }
        .confidence-badge { display: inline-block; padding: 0.35rem 0.75rem; border-radius: 2rem; font-size: 0.8rem; font-weight: 500; margin-top: 0.75rem; }
        .confidence-badge.high { background: #d1fae5; color: #059669; }
        .confidence-badge.medium { background: #fef3c7; color: #d97706; }
        .confidence-badge.low { background: #fee2e2; color: #dc2626; }
        .breakdown-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin-top: 1.5rem; }
        .breakdown-card { background: var(--gray-50); padding: 1.25rem; border-radius: var(--radius-sm); text-align: center; }
        .breakdown-card .icon { font-size: 1.5rem; margin-bottom: 0.5rem; }
        .breakdown-card .value { font-size: 1.5rem; font-weight: 700; color: var(--gray-900); }
        .breakdown-card .label { font-size: 0.8rem; color: var(--gray-500); margin-top: 0.25rem; }
        .ndvi-trend { margin-top: 1.5rem; padding: 1.25rem; background: var(--gray-50); border-radius: var(--radius-sm); }
        .ndvi-trend h4 { font-size: 0.9rem; font-weight: 500; margin-bottom: 1rem; }
        .trend-chart { display: flex; align-items: flex-end; gap: 0.35rem; height: 80px; }
        .trend-bar { flex: 1; background: linear-gradient(to top, var(--primary-dark), var(--primary-light)); border-radius: 4px 4px 0 0; min-height: 8px; transition: height 0.3s; }
        .zones-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; }
        .zone-card { text-align: center; padding: 1.5rem 1rem; border-radius: var(--radius-sm); }
        .zone-card.stressed { background: linear-gradient(135deg, #fee2e2, #fecaca); }
        .zone-card.stressed .percent { color: #dc2626; }
        .zone-card.sparse { background: linear-gradient(135deg, #fef3c7, #fde68a); }
        .zone-card.sparse .percent { color: #d97706; }
        .zone-card.healthy { background: linear-gradient(135deg, #d1fae5, #a7f3d0); }
        .zone-card.healthy .percent { color: #059669; }
        .zone-card.dense { background: linear-gradient(135deg, #cffafe, #a5f3fc); }
        .zone-card.dense .percent { color: #0891b2; }
        .zone-card .percent { font-size: 2.5rem; font-weight: 700; }
        .zone-card .label { font-size: 0.9rem; color: var(--gray-600); margin-top: 0.25rem; }

        /* MODALS */
        .modal-backdrop { display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.5); z-index: 1000; align-items: center; justify-content: center; padding: 1rem; }
        .modal-backdrop.active { display: flex; }
        .modal-box { background: white; border-radius: var(--radius-lg); width: 100%; max-width: 500px; max-height: 90vh; overflow: auto; animation: modalIn 0.2s ease; }
        @keyframes modalIn { from { opacity: 0; transform: scale(0.95); } to { opacity: 1; transform: scale(1); } }
        .modal-header { display: flex; justify-content: space-between; align-items: center; padding: 1.25rem 1.5rem; border-bottom: 1px solid var(--gray-100); }
        .modal-header h2 { font-size: 1.125rem; font-weight: 600; }
        .modal-close { background: none; border: none; font-size: 1.5rem; cursor: pointer; color: var(--gray-400); }
        .modal-body { padding: 1.5rem; }
        .modal-actions { display: flex; gap: 0.75rem; margin-top: 1.5rem; }
        .modal-actions .btn { flex: 1; }
        .geojson-preview { background: var(--gray-50); border: 1px solid var(--gray-200); padding: 1rem; border-radius: var(--radius-sm); font-family: monospace; font-size: 0.75rem; max-height: 120px; overflow: auto; }

        /* TOAST */
        #toast-container { position: fixed; top: 1rem; right: 1rem; z-index: 2000; display: flex; flex-direction: column; gap: 0.5rem; }
        .toast { padding: 0.875rem 1.25rem; border-radius: var(--radius-sm); box-shadow: var(--shadow-lg); animation: slideIn 0.3s ease; font-size: 0.9rem; font-weight: 500; display: flex; align-items: center; gap: 0.5rem; }
        .toast.success { background: var(--primary); color: white; }
        .toast.error { background: var(--danger); color: white; }
        .toast.warning { background: var(--warning); color: white; }
        .toast.info { background: var(--gray-800); color: white; }
        @keyframes slideIn { from { transform: translateX(100%); opacity: 0; } to { transform: translateX(0); opacity: 1; } }

        /* LOADING */
        .loading-overlay { display: none; position: fixed; inset: 0; background: rgba(255,255,255,0.95); z-index: 3000; align-items: center; justify-content: center; flex-direction: column; gap: 1rem; }
        .loading-overlay.active { display: flex; }
        .spinner { width: 48px; height: 48px; border: 3px solid var(--gray-200); border-top-color: var(--primary); border-radius: 50%; animation: spin 0.8s linear infinite; }
        @keyframes spin { to { transform: rotate(360deg); } }

        /* EMPTY STATE */
        .empty-state { text-align: center; padding: 4rem 2rem; }
        .empty-state .icon { font-size: 4rem; margin-bottom: 1rem; opacity: 0.5; }
        .empty-state h3 { font-size: 1.125rem; font-weight: 600; color: var(--gray-700); margin-bottom: 0.5rem; }
        .empty-state p { color: var(--gray-500); }

        /* HIDE ROLE-SPECIFIC ELEMENTS */
        .consultant-only { display: none; }
        .landowner-only { display: none; }
        body.role-consultant .consultant-only { display: revert !important; }
        body.role-landowner .landowner-only { display: revert !important; }
        body.role-consultant .landowner-only { display: none !important; }
        body.role-landowner .consultant-only { display: none !important; }
    </style>
</head>
<body>
    <!-- LOGIN -->
    <div id="login-screen" class="screen active">
        <div class="login-card">
            <div class="login-header">
                <div class="login-logo">🌱</div>
                <h1>Landroid</h1>
                <p>AI-Powered Land Intelligence Platform</p>
            </div>
            <form id="login-form">
                <div class="role-selector">
                    <div class="role-card" data-role="consultant">
                        <div class="icon">👨‍💼</div>
                        <div class="title">Land Consultant</div>
                        <div class="desc">Manage parcels & clients</div>
                    </div>
                    <div class="role-card active" data-role="landowner">
                        <div class="icon">🏡</div>
                        <div class="title">Landowner</div>
                        <div class="desc">View my land reports</div>
                    </div>
                </div>
                <div class="form-group">
                    <label class="form-label">Email Address</label>
                    <input type="email" id="user-email" class="form-input" placeholder="name@example.com" required>
                </div>
                <div class="form-group">
                    <label class="form-label">Full Name</label>
                    <input type="text" id="user-name" class="form-input" placeholder="Your full name" required>
                </div>
                <input type="hidden" id="user-role" value="landowner">
                <button type="submit" class="btn btn-primary btn-block btn-lg">Sign In to Dashboard</button>
            </form>
        </div>
    </div>

    <!-- DASHBOARD -->
    <div id="dashboard-screen" class="screen">
        <nav class="sidebar">
            <div class="sidebar-header">
                <div class="sidebar-logo">🌱</div>
                <span class="sidebar-brand">Landroid</span>
            </div>
            <div class="sidebar-role" id="sidebar-role">Land Consultant</div>
            <ul class="nav-menu">
                <li class="nav-section">Main</li>
                <li class="nav-item active" data-view="home"><span class="nav-icon">🏠</span><span>Dashboard</span></li>
                <li class="nav-item consultant-only" data-view="map" style="display:none;"><span class="nav-icon">🗺️</span><span>Map View</span></li>
                <li class="nav-item" data-view="parcels"><span class="nav-icon">📋</span><span>My Parcels</span></li>
                <li class="nav-item" data-view="analysis"><span class="nav-icon">📊</span><span>AI Analysis</span></li>
                <li class="nav-item landowner-only" data-view="documents" style="display:none;"><span class="nav-icon">📄</span><span>Documents</span></li>
                <li class="nav-section consultant-only" style="display:none;">Management</li>
                <li class="nav-item consultant-only" data-view="landowners" style="display:none;"><span class="nav-icon">👥</span><span>Landowners</span></li>
            </ul>
            <div class="sidebar-footer">
                <div class="user-card">
                    <div class="user-avatar" id="user-avatar">TC</div>
                    <div class="user-info">
                        <div class="user-name" id="display-name">Test Consultant</div>
                        <div class="user-email" id="display-email">consultant@test.com</div>
                    </div>
                </div>
                <button class="btn-logout" id="logout-btn">Sign Out</button>
            </div>
        </nav>

        <main class="main-content">
            <!-- HOME VIEW -->
            <div id="home-view" class="view active">
                <header class="topbar">
                    <div class="topbar-title">
                        <h1>Dashboard</h1>
                        <p id="welcome-msg">Welcome back, Test Consultant</p>
                    </div>
                </header>
                <div class="dashboard-grid">
                    <div class="stat-card">
                        <div class="icon green">📋</div>
                        <div class="value" id="stat-parcels">0</div>
                        <div class="label">Total Parcels</div>
                    </div>
                    <div class="stat-card">
                        <div class="icon blue">📐</div>
                        <div class="value" id="stat-area">0 ha</div>
                        <div class="label">Total Area</div>
                    </div>
                    <div class="stat-card consultant-only" style="display:none;">
                        <div class="icon purple">👥</div>
                        <div class="value" id="stat-landowners">0</div>
                        <div class="label">Landowners</div>
                    </div>
                    <div class="stat-card">
                        <div class="icon orange">🔬</div>
                        <div class="value" id="stat-analyses">0</div>
                        <div class="label">AI Analyses</div>
                    </div>
                </div>
                <div class="content-area">
                    <div class="section-header">
                        <h2 id="recent-parcels-title">Recent Parcels</h2>
                        <button class="btn btn-primary consultant-only" id="home-add-parcel" style="display:none;">+ Add Parcel</button>
                    </div>
                    <div class="parcels-grid" id="home-parcels-grid"></div>
                </div>
            </div>

            <!-- MAP VIEW -->
            <div id="map-view" class="view">
                <div class="map-wrapper">
                    <div id="map"></div>
                    <div class="layer-panel">
                        <h4>Map Layers</h4>
                        <label class="layer-item"><input type="checkbox" checked id="layer-satellite"> Satellite</label>
                        <label class="layer-item"><input type="checkbox" checked id="layer-parcels"> Parcels</label>
                    </div>
                    <div class="map-controls consultant-only" style="display:none;">
                        <button class="map-btn" id="draw-parcel-btn">✏️ Draw Parcel</button>
                        <button class="map-btn" id="cancel-draw-btn" style="display:none;">❌ Cancel</button>
                    </div>
                </div>
            </div>

            <!-- PARCELS VIEW -->
            <div id="parcels-view" class="view">
                <header class="topbar">
                    <div class="topbar-title">
                        <h1>My Parcels</h1>
                        <p>View and manage land parcels</p>
                    </div>
                    <div class="topbar-actions consultant-only" style="display:none;">
                        <button class="btn btn-primary" id="add-parcel-btn">+ Add New Parcel</button>
                    </div>
                </header>
                <div class="content-area">
                    <div class="parcels-grid" id="parcels-grid"></div>
                </div>
            </div>

            <!-- ANALYSIS VIEW -->
            <div id="analysis-view" class="view">
                <header class="topbar">
                    <div class="topbar-title">
                        <h1>AI Analysis</h1>
                        <p id="analysis-subtitle">Land health and plant zone intelligence</p>
                    </div>
                </header>
                <div class="content-area">
                    <div class="analysis-container">
                        <div class="analysis-card">
                            <label class="form-label">Select Parcel for Analysis</label>
                            <select id="analysis-parcel-select" class="form-input">
                                <option value="">— Choose a parcel —</option>
                            </select>
                        </div>
                        <div class="analysis-actions">
                            <button class="btn btn-success btn-lg" id="run-health-btn" disabled>🏥 Land Health Analysis</button>
                            <button class="btn btn-info btn-lg" id="run-zones-btn" disabled>🌿 Plant Zones Analysis</button>
                        </div>
                        <div class="results-card" id="analysis-results">
                            <div class="empty-state">
                                <div class="icon">📊</div>
                                <h3>No Analysis Yet</h3>
                                <p>Select a parcel and run an analysis to see AI-powered insights</p>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- DOCUMENTS VIEW (Landowner focused) -->
            <div id="documents-view" class="view">
                <header class="topbar">
                    <div class="topbar-title">
                        <h1>Parcel Documents</h1>
                        <p>Download orthomosaic, NDVI, and DEM files shared by your consultant</p>
                    </div>
                </header>
                <div class="content-area">
                    <div class="card">
                        <div class="card-body" id="documents-list"></div>
                    </div>
                </div>
            </div>

            <!-- LANDOWNERS VIEW (Consultant Only) -->
            <div id="landowners-view" class="view">
                <header class="topbar">
                    <div class="topbar-title">
                        <h1>Landowners</h1>
                        <p>Manage your client landowners</p>
                    </div>
                    <div class="topbar-actions">
                        <button class="btn btn-primary" id="invite-landowner-btn">+ Invite Landowner</button>
                    </div>
                </header>
                <div class="content-area">
                    <div class="card">
                        <table class="users-table">
                            <thead>
                                <tr><th>Landowner</th><th>Email</th><th>Parcels</th><th>Status</th><th>Actions</th></tr>
                            </thead>
                            <tbody id="landowners-tbody"></tbody>
                        </table>
                    </div>
                </div>
            </div>
        </main>
    </div>

    <!-- CREATE PARCEL MODAL -->
    <div id="parcel-modal" class="modal-backdrop">
        <div class="modal-box">
            <div class="modal-header">
                <h2>Create New Parcel</h2>
                <button class="modal-close" id="modal-close">&times;</button>
            </div>
            <div class="modal-body">
                <form id="parcel-form">
                    <div class="form-group">
                        <label class="form-label">Parcel Name</label>
                        <input type="text" id="parcel-name" class="form-input" placeholder="e.g. North Field Plot" required>
                    </div>
                    <div class="form-group">
                        <label class="form-label">Assign to Landowner</label>
                        <select id="landowner-select" class="form-input" required>
                            <option value="">— Select landowner —</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label class="form-label">Boundary (GeoJSON)</label>
                        <div class="geojson-preview" id="geojson-preview">Draw a polygon on the map first</div>
                    </div>
                    <div class="modal-actions">
                        <button type="button" class="btn btn-secondary" id="modal-cancel">Cancel</button>
                        <button type="submit" class="btn btn-primary" id="create-parcel-submit" disabled>Create Parcel</button>
                    </div>
                </form>
            </div>
        </div>
    </div>

    <!-- PARCEL DETAIL MODAL -->
    <div id="detail-modal" class="modal-backdrop">
        <div class="modal-box" style="max-width:600px;">
            <div class="modal-header">
                <h2>Parcel Details</h2>
                <button class="modal-close" id="detail-modal-close">&times;</button>
            </div>
            <div class="modal-body" id="detail-modal-body"></div>
        </div>
    </div>

    <div id="toast-container"></div>
    <div id="loading-overlay" class="loading-overlay"><div class="spinner"></div><p>Loading...</p></div>

    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <script src="https://unpkg.com/leaflet-draw@1.0.4/dist/leaflet.draw.js"></script>
    <script>
        const API = window.location.origin;
        let currentUser = null, authToken = null, map = null, drawnItems = null, drawControl = null;
        let parcels = [], allUsers = [], currentGeojson = null, analysisCount = 0;
        let satelliteLayer = null, parcelLayerGroup = null;

        const $ = id => document.getElementById(id);
        const showLoading = () => $('loading-overlay').classList.add('active');
        const hideLoading = () => $('loading-overlay').classList.remove('active');
        const showToast = (msg, type='info') => {
            const t = document.createElement('div');
            t.className = `toast ${type}`;
            t.innerHTML = `<span>${type==='success'?'✓':type==='error'?'✕':'ℹ'}</span> ${msg}`;
            $('toast-container').appendChild(t);
            setTimeout(() => t.remove(), 4000);
        };
        const formatArea = sqm => sqm >= 10000 ? `${(sqm/10000).toFixed(2)} ha` : `${Math.round(sqm)} m²`;
        const formatDate = str => new Date(str).toLocaleDateString('en-US', {year:'numeric',month:'short',day:'numeric'});
        const createJWT = u => btoa(JSON.stringify({alg:'HS256',typ:'JWT'}))+'.'+btoa(JSON.stringify({sub:u.id,email:u.email,role:u.role,iat:Date.now()/1000|0}))+'.mock';

        function parseGeojsonInput(raw) {
            if(!raw) return null;
            if(typeof raw === 'string') {
                try { return JSON.parse(raw); } catch { return null; }
            }
            return raw;
        }

        function normalizeBoundaryGeojson(raw) {
            const parsed = parseGeojsonInput(raw);
            if(!parsed) return null;

            let geometry = parsed;
            if(parsed.type === 'FeatureCollection') {
                geometry = parsed.features?.[0]?.geometry || null;
            } else if(parsed.type === 'Feature') {
                geometry = parsed.geometry || null;
            }
            if(!geometry) return null;

            if(geometry.type === 'Polygon') return geometry;
            if(geometry.type === 'LineString') {
                const coords = geometry.coordinates || [];
                const isClosed = coords.length >= 4 && JSON.stringify(coords[0]) === JSON.stringify(coords[coords.length - 1]);
                if(isClosed) return {type:'Polygon', coordinates:[coords]};
            }
            return null;
        }

        // Role Selection
        document.querySelectorAll('.role-card').forEach(card => {
            card.onclick = () => {
                document.querySelectorAll('.role-card').forEach(c => c.classList.remove('active'));
                card.classList.add('active');
                $('user-role').value = card.dataset.role;
                $('user-email').value = '';
                $('user-name').value = '';
            };
        });

        async function apiRequest(endpoint, options={}) {
            const headers = {'Content-Type':'application/json', ...options.headers};
            if(authToken) headers['Authorization'] = `Bearer ${authToken}`;
            const res = await fetch(`${API}${endpoint}`, {...options, headers});
            if(!res.ok) { const e = await res.json().catch(()=>({})); throw new Error(e.detail || `HTTP ${res.status}`); }
            return res.json();
        }

        async function login(data) {
            try {
                showLoading();
                const res = await fetch(`${API}/users/ensure?email=${encodeURIComponent(data.email)}&name=${encodeURIComponent(data.name)}&role=${encodeURIComponent(data.role)}`, {method:'POST'});
                if(!res.ok) throw new Error('Login failed');
                const user = await res.json();
                currentUser = {id:user.id, name:user.name, email:user.email, role:user.role};
                authToken = createJWT(currentUser);
                localStorage.setItem('landroid_user', JSON.stringify(currentUser));
                localStorage.setItem('landroid_token', authToken);
                await loadUsers();
                setupDashboard();
                loadParcels();
            } catch(e) { showToast('Login failed: '+e.message, 'error'); }
            finally { hideLoading(); }
        }

        function logout() {
            currentUser = null; authToken = null;
            localStorage.clear();
            document.body.classList.remove('role-consultant','role-landowner');
            $('login-screen').classList.add('active');
            $('dashboard-screen').classList.remove('active');
        }

        async function checkAuth() {
            const saved = localStorage.getItem('landroid_user');
            const token = localStorage.getItem('landroid_token');
            if(saved && token) {
                currentUser = JSON.parse(saved);
                authToken = token;
                await loadUsers();
                setupDashboard();
                loadParcels();
            }
        }

        async function loadUsers() {
            try { allUsers = await apiRequest('/users'); } catch { allUsers = []; }
        }

        function setupDashboard() {
            $('login-screen').classList.remove('active');
            $('dashboard-screen').classList.add('active');
            document.body.classList.remove('role-consultant','role-landowner');
            document.body.classList.add(`role-${currentUser.role}`);
            $('display-name').textContent = currentUser.name;
            $('display-email').textContent = currentUser.email;
            $('user-avatar').textContent = currentUser.name.split(' ').map(n=>n[0]).join('').toUpperCase();
            $('sidebar-role').textContent = currentUser.role === 'consultant' ? 'Land Consultant' : 'Landowner';
            $('welcome-msg').textContent = `Welcome back, ${currentUser.name}`;
            $('recent-parcels-title').textContent = currentUser.role === 'consultant' ? 'Recent Parcels' : 'Assigned Parcels';
            $('analysis-subtitle').textContent = currentUser.role === 'consultant'
                ? 'Run AI analysis for your parcels'
                : 'View the latest AI insights shared by your consultant';
            setTimeout(() => { if(!map) initMap(); }, 100);
        }

        function switchView(name) {
            document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
            document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
            $(`${name}-view`).classList.add('active');
            document.querySelector(`[data-view="${name}"]`)?.classList.add('active');
            if(name === 'map' && map) setTimeout(() => map.invalidateSize(), 100);
            if(name === 'landowners') renderLandowners();
            if(name === 'documents') renderDocuments();
        }

        function initMap() {
            map = L.map('map').setView([0, 0], 2);
            satelliteLayer = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {attribution:'Esri'}).addTo(map);
            drawnItems = new L.FeatureGroup();
            map.addLayer(drawnItems);
            parcelLayerGroup = new L.FeatureGroup();
            map.addLayer(parcelLayerGroup);
            drawControl = new L.Control.Draw({
                draw:{polygon:{allowIntersection:false,shapeOptions:{color:'#10b981',weight:3}},polyline:false,circle:false,rectangle:false,marker:false,circlemarker:false},
                edit:{featureGroup:drawnItems,remove:true}
            });
            map.on(L.Draw.Event.CREATED, e => {
                drawnItems.addLayer(e.layer);
                currentGeojson = e.layer.toGeoJSON().geometry;
                $('geojson-preview').innerHTML = `<pre>${JSON.stringify(currentGeojson,null,2)}</pre>`;
                $('create-parcel-submit').disabled = false;
                openParcelModal();
            });
            loadParcelsOnMap();
        }

        function startDrawing() {
            if(currentUser?.role !== 'consultant') {
                showToast('Only consultants can draw parcel boundaries.', 'error');
                return;
            }
            if(!map) return;
            drawnItems.clearLayers();
            new L.Draw.Polygon(map, drawControl.options.draw.polygon).enable();
            $('draw-parcel-btn').style.display = 'none';
            $('cancel-draw-btn').style.display = 'block';
        }

        function cancelDrawing() {
            drawnItems.clearLayers();
            currentGeojson = null;
            $('draw-parcel-btn').style.display = 'block';
            $('cancel-draw-btn').style.display = 'none';
        }

        function loadParcelsOnMap() {
            if(!map) return;
            if(parcelLayerGroup) parcelLayerGroup.clearLayers();
            parcels.forEach(p => {
                if(p.boundary_geojson?.coordinates?.length) {
                    const layer = L.geoJSON(p.boundary_geojson, {style:{color:'#10b981',weight:2,fillOpacity:0.3}}).addTo(parcelLayerGroup);
                    layer.bindPopup(`<strong>${p.name||'Parcel'}</strong><br>Area: ${formatArea(p.area_sq_meters||0)}<br><button onclick="showParcelDetail('${p.id}')" style="margin-top:8px;padding:6px 12px;background:#059669;color:white;border:none;border-radius:6px;cursor:pointer;">View</button>`);
                }
            });
            if(parcels.length && parcels[0].boundary_geojson?.coordinates?.length) {
                try {
                    const bounds = L.geoJSON(parcels.map(p=>p.boundary_geojson).filter(g=>g?.coordinates?.length)).getBounds();
                    if(bounds.isValid()) map.fitBounds(bounds, {padding:[50,50]});
                } catch {}
            }
        }

        async function loadParcels() {
            try {
                showLoading();
                const res = await apiRequest('/parcels');
                parcels = await Promise.all(res.items.map(async item => {
                    try {
                        const detail = await apiRequest(`/parcels/${item.id}`);
                        return {
                            ...detail,
                            boundary_geojson: normalizeBoundaryGeojson(detail.boundary_geojson),
                            centroid_geojson: parseGeojsonInput(detail.centroid_geojson),
                            bbox_geojson: normalizeBoundaryGeojson(detail.bbox_geojson),
                        };
                    } catch {
                        return {
                            ...item,
                            boundary_geojson: normalizeBoundaryGeojson(item.boundary_geojson),
                        };
                    }
                }));
                updateStats();
                renderParcels();
                loadParcelsOnMap();
                updateAnalysisSelect();
            } catch(e) { showToast('Failed to load parcels: '+e.message, 'error'); }
            finally { hideLoading(); }
        }

        function updateStats() {
            $('stat-parcels').textContent = parcels.length;
            const totalArea = parcels.reduce((sum,p) => sum + (p.area_sq_meters||0), 0);
            $('stat-area').textContent = formatArea(totalArea);
            const landowners = allUsers.filter(u => u.role === 'landowner');
            $('stat-landowners').textContent = landowners.length;
            $('stat-analyses').textContent = analysisCount;
        }

        function renderParcels() {
            const actionLabel = currentUser?.role === 'consultant' ? 'Analyze' : 'View Insights';
            const html = parcels.length ? parcels.map(p => `
                <div class="parcel-card">
                    <div class="parcel-card-header">
                        <h3>${p.name||'Land Parcel'}</h3>
                        <span>${p.id.substring(0,8)}...</span>
                        <span class="parcel-badge healthy">Active</span>
                    </div>
                    <div class="parcel-card-body">
                        <div class="parcel-stat"><span class="parcel-stat-label">Area</span><span class="parcel-stat-value">${formatArea(p.area_sq_meters||0)}</span></div>
                        <div class="parcel-stat"><span class="parcel-stat-label">Created</span><span class="parcel-stat-value">${formatDate(p.created_at)}</span></div>
                    </div>
                    <div class="parcel-card-actions">
                        <button class="btn btn-secondary" onclick="showParcelDetail('${p.id}')">View</button>
                        <button class="btn btn-success" onclick="runHealthAnalysis('${p.id}')">${actionLabel}</button>
                    </div>
                </div>
            `).join('') : `<div class="empty-state" style="grid-column:1/-1;"><div class="icon">🗺️</div><h3>No Parcels Yet</h3><p>${currentUser.role==='consultant'?'Draw a parcel on the map to get started':'Your consultant has not assigned any parcels to you yet'}</p></div>`;
            $('parcels-grid').innerHTML = html;
            $('home-parcels-grid').innerHTML = html;
        }

        function renderLandowners() {
            const landowners = allUsers.filter(u => u.role === 'landowner');
            $('landowners-tbody').innerHTML = landowners.length ? landowners.map(u => {
                const userParcels = parcels.filter(p => p.landowner_id === u.id);
                return `<tr>
                    <td><div class="user-cell"><div class="avatar">${(u.name||'?').split(' ').map(n=>n[0]).join('').toUpperCase()}</div><span>${u.name||'Unknown'}</span></div></td>
                    <td>${u.email}</td>
                    <td>${userParcels.length}</td>
                    <td><span class="status-badge active">Active</span></td>
                    <td><button class="btn btn-secondary" style="padding:0.4rem 0.75rem;font-size:0.8rem;">View Parcels</button></td>
                </tr>`;
            }).join('') : '<tr><td colspan="5" style="text-align:center;padding:2rem;color:#6b7280;">No landowners yet</td></tr>';
        }

        function updateAnalysisSelect() {
            $('analysis-parcel-select').innerHTML = '<option value="">— Choose a parcel —</option>' + parcels.map(p => `<option value="${p.id}">${p.name||'Parcel'} (${formatArea(p.area_sq_meters||0)})</option>`).join('');
            if(currentUser?.role === 'landowner') {
                $('run-health-btn').textContent = '👁️ View Latest Land Health';
                $('run-zones-btn').textContent = '👁️ View Latest Plant Zones';
            } else {
                $('run-health-btn').textContent = '🏥 Land Health Analysis';
                $('run-zones-btn').textContent = '🌿 Plant Zones Analysis';
            }
        }

        async function createParcel(name, landownerId, geojson) {
            if(currentUser?.role !== 'consultant') {
                showToast('Only consultants can create parcels.', 'error');
                return;
            }
            try {
                showLoading();
                await apiRequest('/parcels', {method:'POST', body:JSON.stringify({landowner_id:landownerId, geojson, name})});
                showToast('Parcel created successfully!', 'success');
                closeParcelModal();
                loadParcels();
            } catch(e) { showToast('Failed: '+e.message, 'error'); }
            finally { hideLoading(); }
        }

        async function showParcelDetail(id) {
            try {
                showLoading();
                const p = await apiRequest(`/parcels/${id}`);
                $('detail-modal-body').innerHTML = `
                    <div style="display:grid;gap:1rem;">
                        <div class="breakdown-grid" style="grid-template-columns:1fr 1fr;">
                            <div class="breakdown-card"><div class="label">Area</div><div class="value">${formatArea(p.area_sq_meters||0)}</div></div>
                            <div class="breakdown-card"><div class="label">Created</div><div class="value" style="font-size:1rem;">${formatDate(p.created_at)}</div></div>
                        </div>
                        <div style="padding:1rem;background:var(--gray-50);border-radius:8px;font-size:0.85rem;color:var(--gray-600);">
                            <strong>Parcel ID:</strong> ${p.id}
                        </div>
                        <div style="display:flex;gap:0.75rem;margin-top:0.5rem;">
                            <button class="btn btn-success" onclick="runHealthAnalysis('${p.id}');closeDetailModal();" style="flex:1;">🏥 Land Health</button>
                            <button class="btn btn-info" onclick="runZonesAnalysis('${p.id}');closeDetailModal();" style="flex:1;">🌿 Plant Zones</button>
                        </div>
                    </div>`;
                $('detail-modal').classList.add('active');
            } catch(e) { showToast('Failed: '+e.message, 'error'); }
            finally { hideLoading(); }
        }

        function closeDetailModal() { $('detail-modal').classList.remove('active'); }

        async function runHealthAnalysis(id) {
            try {
                showLoading();
                const isConsultant = currentUser?.role === 'consultant';
                const endpoint = isConsultant ? `/ai/land-health/${id}` : `/ai/land-health/${id}/latest`;
                const r = await apiRequest(endpoint, {method: isConsultant ? 'POST' : 'GET'});
                if(isConsultant) {
                    analysisCount++;
                    updateStats();
                }
                switchView('analysis');
                $('analysis-parcel-select').value = id;
                const confClass = r.confidence >= 0.8 ? 'high' : r.confidence >= 0.6 ? 'medium' : 'low';
                const statusClass = r.status.toLowerCase().replace(' ', '-');
                $('analysis-results').innerHTML = `
                    <div class="health-score-display">
                        <div class="health-score-number">${r.score.toFixed(1)}</div>
                        <div class="health-score-status ${statusClass}">${r.status}</div>
                        <span class="confidence-badge ${confClass}">${(r.confidence*100).toFixed(0)}% confidence</span>
                    </div>
                    <h4 style="font-weight:600;margin-bottom:1rem;">Score Breakdown</h4>
                    <div class="breakdown-grid">
                        <div class="breakdown-card"><div class="icon">🌿</div><div class="value">${r.breakdown.ndvi}</div><div class="label">NDVI (40%)</div></div>
                        <div class="breakdown-card"><div class="icon">🌧️</div><div class="value">${r.breakdown.rainfall}</div><div class="label">Rainfall (30%)</div></div>
                        <div class="breakdown-card"><div class="icon">🪨</div><div class="value">${r.breakdown.soil}</div><div class="label">Soil (20%)</div></div>
                        <div class="breakdown-card"><div class="icon">🌡️</div><div class="value">${r.breakdown.temperature}</div><div class="label">Temp (10%)</div></div>
                    </div>
                    <div class="ndvi-trend">
                        <h4>NDVI Historical Trend</h4>
                        <div class="trend-chart">${r.ndvi_trend.map(v => `<div class="trend-bar" style="height:${v*100}%;" title="${v.toFixed(3)}"></div>`).join('')}</div>
                    </div>`;
                showToast(isConsultant ? 'Land health analysis complete!' : 'Loaded latest land health insight', 'success');
            } catch(e) {
                const isLandowner = currentUser?.role === 'landowner';
                if(isLandowner && String(e.message || '').includes('No land health report found')) {
                    showToast('No land health report yet. Ask your consultant to run analysis first.', 'info');
                } else {
                    showToast('Analysis failed: '+e.message, 'error');
                }
            }
            finally { hideLoading(); }
        }

        async function runZonesAnalysis(id) {
            try {
                showLoading();
                const isConsultant = currentUser?.role === 'consultant';
                const endpoint = isConsultant ? `/ai/plant-zones/${id}` : `/ai/plant-zones/${id}/latest`;
                const r = await apiRequest(endpoint, {method: isConsultant ? 'POST' : 'GET'});
                if(isConsultant) {
                    analysisCount++;
                    updateStats();
                }
                switchView('analysis');
                $('analysis-parcel-select').value = id;
                $('analysis-results').innerHTML = `
                    <h4 style="text-align:center;font-weight:600;margin-bottom:1.5rem;">Plant Health Zone Distribution</h4>
                    <div class="zones-grid">
                        <div class="zone-card stressed"><div class="percent">${r.stressed.toFixed(1)}%</div><div class="label">Stressed</div></div>
                        <div class="zone-card sparse"><div class="percent">${r.sparse.toFixed(1)}%</div><div class="label">Sparse</div></div>
                        <div class="zone-card healthy"><div class="percent">${r.healthy.toFixed(1)}%</div><div class="label">Healthy</div></div>
                        <div class="zone-card dense"><div class="percent">${r.dense.toFixed(1)}%</div><div class="label">Dense</div></div>
                    </div>
                    <p style="text-align:center;margin-top:1.5rem;color:var(--gray-500);font-size:0.9rem;">NDVI Classification: Stressed (&lt;0.2) | Sparse (0.2-0.4) | Healthy (0.4-0.6) | Dense (&gt;0.6)</p>`;
                showToast(isConsultant ? 'Plant zones analysis complete!' : 'Loaded latest plant zone insight', 'success');
            } catch(e) {
                const isLandowner = currentUser?.role === 'landowner';
                if(isLandowner && String(e.message || '').includes('No plant zones report found')) {
                    showToast('No plant zone report yet. Ask your consultant to run analysis first.', 'info');
                } else {
                    showToast('Analysis failed: '+e.message, 'error');
                }
            }
            finally { hideLoading(); }
        }

        async function renderDocuments() {
            if(currentUser?.role !== 'landowner') {
                $('documents-list').innerHTML = '<p>Documents are available in this view for landowners.</p>';
                return;
            }

            const rows = [];
            for(const p of parcels) {
                try {
                    const files = await apiRequest(`/parcels/${p.id}/files`);
                    files.items.forEach(f => rows.push({parcel:p, file:f}));
                } catch {
                    // Continue rendering even when one parcel has no files.
                }
            }

            if(!rows.length) {
                $('documents-list').innerHTML = '<div class="empty-state"><div class="icon">📄</div><h3>No documents available</h3><p>Your consultant has not uploaded orthomosaic/NDVI/DEM files yet.</p></div>';
                return;
            }

            $('documents-list').innerHTML = rows.map(r => `
                <div class="parcel-stat" style="align-items:center;gap:1rem;">
                    <span class="parcel-stat-label" style="min-width:180px;">${r.parcel.name || 'Parcel'} (${r.file.type.toUpperCase()})</span>
                    <span style="flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${r.file.file_url}</span>
                    <a class="btn btn-secondary" href="${r.file.file_url}" target="_blank" rel="noreferrer">Download</a>
                </div>
            `).join('');
        }

        function toggleMapLayers() {
            if(!map) return;
            const showSatellite = $('layer-satellite')?.checked;
            const showParcels = $('layer-parcels')?.checked;

            if(satelliteLayer) {
                if(showSatellite && !map.hasLayer(satelliteLayer)) map.addLayer(satelliteLayer);
                if(!showSatellite && map.hasLayer(satelliteLayer)) map.removeLayer(satelliteLayer);
            }
            if(parcelLayerGroup) {
                if(showParcels && !map.hasLayer(parcelLayerGroup)) map.addLayer(parcelLayerGroup);
                if(!showParcels && map.hasLayer(parcelLayerGroup)) map.removeLayer(parcelLayerGroup);
            }
        }

        async function inviteLandowner() {
            if(currentUser?.role !== 'consultant') return;
            const name = prompt('Landowner full name:');
            if(!name) return;
            const email = prompt('Landowner email:');
            if(!email) return;
            try {
                showLoading();
                await fetch(`${API}/users/ensure?email=${encodeURIComponent(email)}&name=${encodeURIComponent(name)}&role=landowner`, {method:'POST'});
                await loadUsers();
                renderLandowners();
                showToast('Landowner invited successfully.', 'success');
            } catch(e) {
                showToast('Failed to invite landowner: '+e.message, 'error');
            } finally {
                hideLoading();
            }
        }

        function openParcelModal() {
            $('parcel-modal').classList.add('active');
            const landowners = allUsers.filter(u => u.role === 'landowner');
            $('landowner-select').innerHTML = '<option value="">— Select landowner —</option>' + 
                (landowners.length ? landowners : allUsers).map(u => `<option value="${u.id}">${u.name} (${u.email})</option>`).join('');
        }

        function closeParcelModal() {
            $('parcel-modal').classList.remove('active');
            currentGeojson = null;
            $('geojson-preview').innerHTML = 'Draw a polygon on the map first';
            $('create-parcel-submit').disabled = true;
            $('parcel-name').value = '';
            cancelDrawing();
        }

        // Event Listeners
        document.addEventListener('DOMContentLoaded', () => {
            $('login-form').onsubmit = e => { e.preventDefault(); login({name:$('user-name').value, email:$('user-email').value, role:$('user-role').value}); };
            $('logout-btn').onclick = logout;
            document.querySelectorAll('.nav-item').forEach(item => item.onclick = () => switchView(item.dataset.view));
            $('draw-parcel-btn')?.addEventListener('click', startDrawing);
            $('cancel-draw-btn')?.addEventListener('click', cancelDrawing);
            $('add-parcel-btn')?.addEventListener('click', () => { switchView('map'); setTimeout(startDrawing, 300); });
            $('home-add-parcel')?.addEventListener('click', () => { switchView('map'); setTimeout(startDrawing, 300); });
            $('modal-close').onclick = closeParcelModal;
            $('modal-cancel').onclick = closeParcelModal;
            $('parcel-form').onsubmit = e => { e.preventDefault(); const lid = $('landowner-select').value; const name = $('parcel-name').value; if(currentGeojson && lid) createParcel(name, lid, currentGeojson); };
            $('detail-modal-close').onclick = closeDetailModal;
            $('analysis-parcel-select').onchange = e => { const has = !!e.target.value; $('run-health-btn').disabled = !has; $('run-zones-btn').disabled = !has; };
            $('run-health-btn').onclick = () => { const id = $('analysis-parcel-select').value; if(id) runHealthAnalysis(id); };
            $('run-zones-btn').onclick = () => { const id = $('analysis-parcel-select').value; if(id) runZonesAnalysis(id); };
            $('invite-landowner-btn')?.addEventListener('click', inviteLandowner);
            $('layer-satellite')?.addEventListener('change', toggleMapLayers);
            $('layer-parcels')?.addEventListener('change', toggleMapLayers);
            checkAuth();
        });

        window.showParcelDetail = showParcelDetail;
        window.runHealthAnalysis = runHealthAnalysis;
        window.runZonesAnalysis = runZonesAnalysis;
        window.closeDetailModal = closeDetailModal;
    </script>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
async def root():
    return FRONTEND_HTML


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(parcels_router)
app.include_router(ndvi_router)
app.include_router(ai_router)
app.include_router(users_router)
