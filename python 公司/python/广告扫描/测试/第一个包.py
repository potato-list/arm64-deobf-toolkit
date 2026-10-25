from flask import Flask
from flask_cors import CORS
from pyngrok import ngrok

# ====================== 初始化服务 ======================
app = Flask(__name__)
CORS(app)

# ====================== 你的系统HTML（已内置） ======================
HTML_CONTENT = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Ad Matrix - GeoEdge Ad Security</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
        }

        .login-container {
            width: 100vw;
            height: 100vh;
            background-color: #f0f0f0;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
        }
        .login-logo {
            display: flex;
            align-items: center;
            gap: 8px;
            margin-bottom: 40px;
        }
        .logo-icon {
            width: 48px;
            height: 48px;
            background: radial-gradient(circle, #88e040 0%, #88e040 30%, transparent 30%, transparent 70%, #88e040 70%);
            clip-path: polygon(50% 0%, 61% 35%, 98% 35%, 68% 57%, 79% 91%, 50% 70%, 21% 91%, 32% 57%, 2% 35%, 39% 35%);
        }
        .logo-text {
            font-size: 36px;
            font-weight: 700;
            color: #333;
        }
        .login-form {
            background-color: #fff;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            width: 360px;
            display: flex;
            flex-direction: column;
            gap: 16px;
        }
        .form-group {
            display: flex;
            flex-direction: column;
            gap: 6px;
        }
        .form-group label {
            font-size: 14px;
            color: #666;
            font-weight: 500;
        }
        .form-group input {
            padding: 10px 12px;
            border: 1px solid #ccc;
            border-radius: 4px;
            font-size: 14px;
        }
        .forgot-password {
            font-size: 12px;
            color: #0066cc;
            text-align: right;
            cursor: pointer;
        }
        .btn-login {
            padding: 10px 16px;
            background-color: #00ccff;
            color: #fff;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 14px;
            font-weight: 600;
        }
        .divider {
            text-align: center;
            color: #888;
            font-size: 12px;
            margin: 8px 0;
        }
        .btn-sso {
            padding: 10px 16px;
            background-color: #f0f0f0;
            color: #333;
            border: 1px solid #ccc;
            border-radius: 4px;
            cursor: pointer;
            font-size: 14px;
        }

        .top-nav {
            width: 100%;
            height: 60px;
            background-color: #f0f0f0;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 20px;
            border-bottom: 1px solid #ccc;
        }
        .nav-logo {
            display: flex;
            align-items: center;
            gap: 8px;
            color: #88e040;
            font-size: 24px;
            font-weight: 700;
        }
        .nav-logo .logo-icon {
            width: 36px;
            height: 36px;
        }
        .nav-tabs {
            display: flex;
            gap: 4px;
            margin-left: 20px;
        }
        .nav-tab {
            padding: 8px 20px;
            background-color: #00ccff;
            color: #fff
            border: 1px solid #0099cc;
            border-radius: 6px 6px 0 0;
            cursor: pointer;
            font-size: 16px;
            font-weight: 600;
        }
        .nav-tab.active {
            background-color: #00a8e8;
            order-bottom: 1px solid #00a8e8;
        }
        .nav-user {
            font-size: 14px;
            color: #666;
        }
        .nav-user a {
            color: #666;
            text-decoration: none;
            margin: 0 4px;
        }
        .nav-user a:hover {
            text-decoration: underline;
        }

        .project-container {
            display: none;
            width: 100vw;
            min-height: calc(100vh - 60px);
            backgrund-color: #f0f0f0;
            padding: 20px;
        }
        .project-modal {
            background-color: #fff;
            border-radius: 8px 8px 0 0;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            max-width: 900px;
            margin: 0 auto;
            padding: 24px;
            position: relative;
        }
        .modal-close {
            position: absolute;
            top: 12px;
            right: 12px;
            font-size: 20px;
            cursor: pointer;
            color: #666;
        }
        .modal-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 24px;
        }
        .header-title {
            font-size: 24px;
            color: #00a8e8;
            font-weight: 600;
        }
        .header-location {
            font-size: 22px;
            color: #222;
            font-weight: 600;
        }
        .project-form {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
        }
        .form-left, .form-right {
            display: flex;
            flex-direction: column;
            gap: 16px;
        }
        .form-item {
            display: flex;
            flex-direction: colmn;
            gap: 6px;
        }
        .form-item label {
            font-size: 14px;
            color: #333;
            font-weight: 500;
        }
       .form-item input,
        .form-item select,
        .form-item textarea {
            padding: 8px 12px;
            border: 1px solid #ccc;
            border-radius: 4px;
            font-size: 14px;
        }
        .form-item textarea {
            resize: vertical;
            min-height: 80px;
        }
        .form-hint {
            font-size: 12px;
            color: #888;
            font-style: italic;
        }
        .world-map {
            width: 100%;
            height: 200px;
            background-image: url('data:image/svg+xml;utf8,<svg viewBox="0 0 800 400" xmlns="http://www.w3.org/2000/svg"><path fill="%23cccccc" d="M150,50 L200,80 L250,60 L300,90 L350,70 L400,100 L450,80 L500,110 L550,90 L600,120 L650,100 L700,130 L750,110 L800,140 M150,150 L200,180 L250,160 L300,190 L350,170 L400,200 L450,180 L500,210 L550,190 L600,220 L650,200 L700,230 L750,210 L800,240 M150,250 L200,280 L250,260 L300,290 L350,270 L400,300 L450,280 L500,30 L550,290 L600,320 L650,300 L700,330 L750,310 L800,340" stroke="%23cccccc" stroke-width="2"/></svg>');
            background-size: contain;
            background-repeat: no-repeat;
            background-position: center;
        }
        .modal-footer {
            display: flex;
            justify-content: flex-end;
            gap: 12px;
            margin-top: 24px;
        }
        .btn-cancel {
            padding: 8px 16px;
            background-color: #ccc;
            color: #222;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 14px;
        }
        .btn-create {
            padding: 8px 16px;
            background-color: #222;
            color: #fff;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 14px;
        }

        .result-container {
            display: none;
            width: 100vw;
            min-height: calc(100vh - 60px);
            background-color: #333;
            padding: 20px;
        }
        .result-card {
            background-color: #2b2b2b;
            border-radius: 8px;
            max-width: 1400px;
            margin: 0 auto 20px auto;
            padding: 20px;
            color: #fff;
            display: grid;
            grid-template-columns: 1fr 1fr 1fr;
            gap: 20px;
            position: relative;
            overflow: hidden;
        }
        .result-card.warning::before {
            content: "Warning! Loading this ad triggered an Auto Redirect";
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            background-color: #ff3333;
            color: #fff;
            padding: 6px 12px;
            font-size: 14px;
            font-weight: 600;
        }
        .warning-header {
            grid-column: 1 / -1;
            font-size: 12px;
            color: #ff3333;
            margin-bottom: 10px;
            line-height: 1.5;
        }
        .warning-header span {
            color: #fff;
            font-weight: 600;
        }
        .result-col {
            display: flex;
            flex-direction: column;
            gap: 12px;
        }
        .col-title {
            font-size: 24px;
            font-weight: 700;
            margin-bottom: 4px;
            color: #fff;
        }
        .col-subtitle {
            font-size: 16px;
            color: #fff;
            margin-bottom: 8px;
        }
        .ad-monitor {
            background-color: #1a1a1a;
            border-radius: 8px;
            padding: 10px;
            text-align: center;
            position: relative;
        }
        .monitor-screen {
            background-color: #000;
            border: 2px solid #444;
            border-radius: 4px;
            padding: 30px 20px;
            color: #fff;
            min-height: 200px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 16px;
            margin-bottom: 40px;
        }
        .monitor-screen.no-ad {
            color: #888;
        }
        .monitor-base {
            position: absolute;
            bottom: 10px;
            left: 50%;
            transform: translateX(-50%);
            width: 80px;
            height: 40px;
            background-color: #ccc;
            border-radius: 0 0 8px 8px;
        }
        .monitor-base::after {
            content: '';
            position: absolute;
            bottom: -10px;
            left: 50%;
            transform: translateX(-50%);
            width: 120px;
            height: 10px;
            background-color: #aaa;
            border-radius: 4px;
        }
        .ad-code {
            font-size: 12px;
            color: #00ccff;
            word-break: break-all;
            text-align: left;
            margin: 10px 0;
            background-color: #1a1a1a;
            padding: 4px 8px;
            border-radius: 4px;
            display: inline-block;
            border: 1px solid #00ccff;
        
        .ad-info {
            font-size: 14px;
            color: #ccc;
            text-align: left;
            line-height: 1.4;
        }
        .ad-info .info-item {
            margin: 3px 0;
        }
        .info-item .label {
            color: #fff;
            font-weight: 600;
            display: inline-block;
            min-width: 110px;
        }
        .expand-btn {
            color: #00ccff;
            cursor: pointer;
            font-size: 14px;
            margin-left: 4px;
        }
        .creative-box {
            background-color: #fff;
            border-radius: 8px;
            padding: 20px;
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 200px;
            margin-top: 40px;
            overflow: hidden;
        }
        .creative-render {
            width: 100%;
            height: 100%;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .landing-monitor {
            background-color: #1a1a1a;
            border-radius: 8px;
            padding: 10px;
            text-align: center;
            position: relative;
        }
        .landing-screen {
            background-color: #fff;
            border: 2px solid #444;
            border-radius: 4px;
            padding: 10px;
            color: #000;
            min-height: 200px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin-bottom: 40px;
            overflow: hidden;
        }
        .landing-screen img {
            max-width: 100%;
            max-height: 100%;
        }
        .landing-info {
            font-size: 14px;
            color: #ccc;
            text-align: left;
            line-height: 1.5;
        }
        .landing-info .path {
            color: #00ccff;
            word-break: break-all;
            margin: 4px 0;
        }
        .landing-info .tag {
            color: #00ccff;
            cursor: pointer;
        }
        .result-footer {
            display: flex;
            justify-content: center;
            gap: 12px;
            margin-top: 20px;
            grid-column: 1 / -1;
        }
        .btn-share, .btn-download {
            padding: 6px 16px;
            background-color: #00ccff;
            color: #fff;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 14px;
            display: flex;
            align-items: center;
            gap: 4px;
        }
        .btn-back {
            position: absolute;
            top: 20px;
            right: 20px;
            padding: 8px 24px;
            background-color: #000;
            color: #fff;
            border: 2px solid #666;
            border-radius: 8px;
            cursor: pointer;
            font-size: 16px;
            font-weight: 600;
        }
        .footer {
            width: 100%;
            height: 50px;
            background-color: #222;
            color: #aaa;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 20px;
            font-size: 12px;
        }
        .footer a {
            color: #aaa;
            text-decoration: underline;
        }
        .help-btn {
            position: fixed;
            bottom: 20px;
            right: 20px;
            background-color: #cceeff;
            border 1px solid #00ccff;
            border-radius: 8px;
            padding: 8px 16px;
            font-size: 14px;
            cursor: pointer;
            display: flex;
            align-items: center;
            gap: 4px;
        }
        .help-btn::before {
            content: '?';
            width: 24px;
            height: 24px;
            background-color: #00ccff;
            color: #fff;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
        }

        @media (max-width: 1024px) {
            .result-card {
                grid-template-columns: 1fr;
            }
            .nav-tabs {
                flex-wrap: wrap;
            }
            .project-form {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="login-container" id="loginPage">
        <div class="login-logo">
            <span class="logo-icon"></span>
            <span class="logo-text">Ad Matrix</span>
        </div>
        <form class="login-form" id="loginForm">
            <div class="form-group">
                <label>Username:</label>
                <input type="text" id="username" required>
            </div>
            <div class="form-group">
                <label>Password:</label>
                <input type="password" id="password" required>
            </div>
            <div class="forgot-password">Forgot Password?</div>
            <button type="submit" class="btn-login">Login</button>
            <div class="divider">Or</div>
            <button type="button" class="btn-sso">SSO Login</button>
        </form>
    </div>

    <div class="top-nav" id="topNav" style="display: none;">
        <div class="nav-logo">
            <span class="logo-icon"></span>
            <span>Ad Matrix</span>
        </div>
        <div class="nav-tabs">
            <div class="nav-tab">Manage</div>
            <div class="nav-tab">Dashboard</div>
            <div class="nav-tab active">Ad Matrix</div>
            <div class="nav-tab">LP Matrix</div>
            <div class="nav-tab">Performance</div>
            <div class="nav-tab">Verticals</div>
            <div class="nav-tab">Networks</div>
            <div class="nav-tab">GDPR</div>
        </div>
        <div class="nav-user">
            Hello smartermobi.verifl |
            <a href="#">Reports</a> | <a href="#">Settings</a> | <a href="#">My Account</a> | <a href="#">Contact Us</a> | <a href="#">Help Center</a> | <a href="#">Sign out</a>
        </div>
    </div>

    <div class="project-container" id="projectPage" style="display: none;">
        <div class="project-modal">
            <span class="modal-close" id="closeModal">&times;</span>
            <div class="modal-header">
               <span class="header-title">New Project:</span>
                <span class="header-location">Select Location:</span>
            </div>
            <form class="project-form" id="projectForm">
                <div class="form-left">
                    <div class="form-item">
                        <label><input type="checkbox" id="uploadBulk"> Bulk Upload</label>
                    </div>
                    <div class="form-item">
                        <label>Project Type:</label>
                        <select id="projectType">
                            <option value="trackAds" selected>Ad Tracking (Default)</option>
                        </select>
                    </div>
                    <div class="form-item">
                        <label>Project Name:</label>
                        <input type="text" id="projectName" placeholder="e.g. Yahoo">
                    </div>
                    <div class="form-item">
                        <label>Line Item ID (Optional):</label>
                       <input type="text" id="lineItemId" placeholder="e.g. 31958924">
                    </div>
                    <div class="form-item">
                        <label>Ad Tag/URL:</label>
                        <textarea id="urlTag" placeholder="e.g. &lt;script src='xxxx'...">&lt;div style='width:300px;height:250px;background:linear-gradient(135deg,#4285f4,#34a853);color:white;font-size:18px;font-weight:bold;display:flex;align-items:center;justify-content:center;flex-direction:column;text-align:center;border-radius:12px;box-shadow:0 4px 12px rgba(0,0,0,0.3)'>ShiftMed.com&lt;br/&gt;Healthcare Staffing&lt;br/&gt;Made Simple&lt;/div></textarea>
                    </div>
                    <div class="form-item">
                        <label>Creative ID (Optional):</label>
                        <input type="text" id="creativeId" placeholder="e.g. 47771330084">
                    </div>
                    <div class="form-item">
                        <label>Landing Page URL:</label>
                        <textarea id="topUrl" placeholder="Separate multiple values with commas">https://www.shiftmed.com</textarea>
                        <div class="form-hint">Separate multiple values with commas</div>
                    </div>
                    <div class="form-item">
                        <label>Scan Frequency:</label>
                        <select id="timesPerDay">
                            <option value="0" selected>0 (Manual Scan)</option>
                            <option value="1">1 (Daily)</option>
                            <option value="2">2 (Twice Daily)</option>
                        </select>
                    </div>
                    <div class="form-item">
                        <label>Emulation Device:</label>
                        <select id="emulationSets">
                            <option value="" selected>Select Device...</option>
                            <option value="iphone14">iPhone 14</option>
                            <option value="iphone15">iPhone 15</option>
                            <option value="samsungS23">Samsung Galaxy S23</option>
                            <option value="windows11">Windows 11 (Chrome)</option>
                        </select>
                    </div>
                </div>
               <div class="form-right">
                    <div class="world-map"></div>
                    <div class="form-item">
                        <label>
                            <select id="loadLocations">
                                <option value="" selected>Load Location...</option>
                                <option value="us">United States</option>
                                <option value="eu">European Union</option>
                                <option value="cn">China</option>
                                <option value="jp">Japan</option>
                            </select>
                            <button type="button" id="loadBtn">Load</button>
                        </label>
                    </div>
                </div>
            </form>
            <div class="modal-footer">
                <button type="button" class="btn-cancel" id="cancelBtn">Cancel</button>
                <button type="button" class="btn-create" id="createBtn">Start Scan →</button>
            </div>
        </div>
    </div>

    <div class="result-container" id="resultPage" style="display: none;">
        <button class="btn-back" id="backToProjectBtn">Back</button>

        <div class="result-card normal" id="normalAdCard">
            <div class="result-col">
                <div class="col-title">Ad on:</div>
                <div class="col-subtitle">Captured in: 🇺🇸 United States</div>
                <div class="ad-monitor">
                    <div class="monitor-screen">Ad detected & rendered successfully</div>
                    <div class="monitor-base"></div>
                </div>
               <div class="ad-code" id="adCodeDisplay">&lt;script src="https://cdn-cn-cool.com/prod/..."&gt;</div>
                <div class="ad-info">
                    <div class="info-item"><span class="label">Project Name:</span> 17758532460515333255</div>
                    <div class="info-item"><span class="label">Creative ID:</span> 33189922132822161_1189</div>
                    <div class="info-item"><span class="label">Type:</span> 161x134 - HTML5</div>
                    <div class="info-item"><span class="label">Device:</span> Chrome 144 (Mac OS X)</div>
                    <div class="info-item"><span class="label">Scan Status:</span> ✅ Completed</div>
                </div>
            </div>

            <div class="result-col">
                <div class="creative-box">
                    <div id="creativeRender" class="creative-render"></div>
                </div>
            </div>

            <div class="result-col">
                <div class="col-title">Leads to:</div>
                <div class="col-subtitle">ShiftMed | Healthcare Workforce Management</div>
                <div class="landing-monitor">
                    <div class="landing-screen">
                        <img id="landingPreview" src="https://via.placeholder.com/300x200?text=ShiftMed+Landing+Page" alt="Landing Page">
                    </div>
                    <div class="monitor-base"></div>
                </div>
                <div class="landing-info">
                    <div class="path" id="landingUrl">https://www.shiftmed.com/?ref=8A22ED1C</div>
                    <div class="info-item"><span class="label">Security Status:</span> ✅ Safe</div>
                </div>
            </div>

            <div class="result-footer">
                <button class="btn-share">✉️ Share This Page</button>
                <button class="btn-download">⤓ Download Report</button>
            </div>
        </div>

        <div class="result-card warning" id="warningAdCard" style="display:none;">
            <div class="warning-header">
                <div><span>Impact on User:</span> Bad User Experience - All users will be impacted</div>
                <div><span>Recommended Action:</span> Be aware - act according to policy</div>
            </div>
            <div class="result-col">
                <div class="col-title">Ad on:</div>
                <div class="col-subtitle">Captured in: Atlanta, GA</div>
                <div class="ad-monitor">
                    <div class="monitor-screen no-ad">No ad identified in this capture.</div>
                    <div class="monitor-base"></div>
                </div>
                <div class="ad-code">&lt;span id="smart_js_99ca95f4628e006da2..."&gt;</div>
                <div class="ad-info">
                    <div class="info-item"><span class="label">Scan Status:</span> ⚠️ Violation Detected</div>
                    <div class="info-item"><span class="label">Violation Type:</span> Auto Redirect</div>
                </div>
            </div>
            <div class="result-col">
                <div style="margin-top:40px;font-size:14px;line-height:1.6;color:#fff;">
                    <span style="color:#ff3333;font-weight:600;">This ad triggered an auto-redirect, violating ad policies. The ad system will automatically take it down.</span>
                    <br><br>Common violation reasons:
                    <ul style="margin:10px 0 0 20px;">
                        <li>Auto Redirect</li>
                        <li>Malicious Hijacking</li>
                        <li>Illegal Landing Page</li>
                        <li>Malicious Elements (e.g. previously detected malicious JS)</li>
                    </ul>
                </div>
            </div>
            <div class="result-col">
                <div class="col-title">Leads to:</div>
                <div class="landing-monitor">
                    <div class="monitor-screen no-ad">Violation: No Valid Landing Page</div>
                    <div class="monitor-base"></div>
                </div>
            </div>
            <div class="result-footer">
                <button class="btn-share">✉️ Share This Page</button>
            </div>
        </div>

        <div class="footer">
            <div>GeoEdge Ad Security & Verification &copy; 2026 Five Media Marketing Ltd., d/b/a GeoEdge. All rights reserved.</div>
            <div><a href="#">Terms of Service</a></div>
        </div>
        <div class="help-btn">Show Me How..</div>
    </div>

    <script>
        const loginPage = document.getElementById('loginPage');
        const topNav = document.getElementById('topNav');
        const projectPage = document.getElementById('projectPage');
        const resultPage = document.getElementById('resultPage');
        const loginForm = document.getElementById('loginForm');
        const createBtn = document.getEementById('createBtn');
        const backToProjectBtn = document.getElementById('backToProjectBtn');
        const closeModal = document.getElementById('closeModal');
        const cancelBtn = document.getElementById('cancelBtn');
        const creativeRender = document.getElementById('creativeRender');
        const adCodeDisplay = document.getElementById('adCodeDisplay');
        const landingUrl = document.getElementById('landingUrl');
        const landingPreview = document.getElementById('landingPreview');
        const normalAdCard = document.getElementById('normalAdCard');
        const warningAdCard = document.getElementById('warningAdCard');
        const urlTag = document.getElementById('urlTag');
        const topUrl = document.getElementById('topUrl');

        loginForm.addEventListener('submit', function(e) {
            e.preventDefault();
            loginPage.style.display = 'none';
            topNav.style.display = 'flex';
            projectPage.style.display = 'block';
        });

        function backToLogin() {
            projectPage.style.display = 'none';
            topNav.style.display = 'none';
            loginPage.style.display = 'flex';
        }
        closeModal.addEventListener('click', backToLogin);
        cancelBtn.addEventListener('click', backToogin);

        createBtn.addEventListener('click', function() {
            projectPage.style.display = 'none';
           resultPage.style.display = 'block';

            // 模拟广告检测
            setTimeout(() => {
                const adTag = urlTag.value.trim();
                const lpUrl = topUrl.value.trim();

                if(adTag.includes('redirect') || adTag.includes('malicious')) {
                    normalAdCard.style.display = 'none';
                    warningAdCard.style.display = 'grid';
                } else {
                    normalAdCard.style.display = 'grid';
                    warningAdCard.style.display = 'none';
                    creativeRender.innerHTML = adTag;
                    adCodeDisplay.innerText = adTag.length > 60 ? adTag.substring(0,60)+'...' : adTag;
                    landingUrl.innerText = lpUrl;
                }
            }, 800);
        });

        backToProjectBtn.addEventListener('click', function() {
            resultPage.style.display = 'none';
            projectPage.style.display = 'block';
        });

        document.querySelectorAll('.expand-btn').forEach(btn => {
            btn.addEventListener('click', () => alert('Expand details'));
        });

        document.querySelector('.help-btn').addEventListener('click', () => alert('Help Center'));
    </script>
</body>
</html>"""

# ====================== 路由 ======================
@app.route('')
def index():
    return HTML_CONTENT

# ====================== 自动生成公网链接 ======================
def start_ngrok():
    public_url = ngrok.connect(0).public_url
    print(""*0)
    print("✅链（发何能")
    print(f"{public_url}")
    print(""*0)

# ====================== 启动 ======================
if __name__ == '':
    start_ngrok()
    app.run(host='', port=0, debug=True)