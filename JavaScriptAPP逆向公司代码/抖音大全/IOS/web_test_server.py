# -*- coding: utf-8 -*-
"""
ByteDance / Douyin iOS Live Test Web Server (v40.5.0)
=====================================================
Local test server with premium web frontend for third-party demonstration & ngrok tunneling:
- Visualizes Apple iOS hardware environment fingerprints in detail
- Real-time Six-God signature calculation (X-Gorgon, X-Khronos, X-Helios, X-Medusa, X-Argus, X-Ladon, X-SS-STUB)
- Detailed HTTP request & response breakdown with millisecond-precision timings
- Interactive video detail preview (cover, author, stats, direct play URL)
- One-click online registration of fresh iPhone hardware profiles (iPhone 15 Pro, 14 Pro, 13, 11)
- Zero external web framework dependencies (built on Python's ThreadingHTTPServer)
"""

import argparse
import json
import logging
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict
from urllib.parse import parse_qs, urlparse

# Force UTF-8 on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Add current directory to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ios_client import IOSDouyinClient

# Global iOS Client Instance
client = IOSDouyinClient(device_name="default", auto_register_if_missing=True)

# HTML Template embedded for 100% portability
HTML_PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>字节跳动 / 抖音 iOS v40.5.0 签名与设备指纹测试平台</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&family=PingFang+SC:wght@400;500;600;700&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg-primary: #0b0f19;
      --bg-secondary: #111827;
      --bg-card: #162032;
      --bg-card-hover: #1c283f;
      --border: rgba(255, 255, 255, 0.08);
      --border-accent: rgba(59, 130, 246, 0.4);
      --accent-blue: #3b82f6;
      --accent-cyan: #06b6d4;
      --accent-emerald: #10b981;
      --accent-amber: #f59e0b;
      --accent-rose: #f43f5e;
      --text-primary: #f8fafc;
      --text-secondary: #94a3b8;
      --text-muted: #64748b;
      --font-mono: 'JetBrains Mono', monospace;
      --radius: 12px;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      background: var(--bg-primary);
      color: var(--text-primary);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", "Helvetica Neue", sans-serif;
      min-height: 100vh;
      line-height: 1.5;
      padding-bottom: 60px;
    }
    .header {
      background: linear-gradient(180deg, rgba(30, 41, 59, 0.7) 0%, rgba(15, 23, 42, 0.5) 100%);
      border-bottom: 1px solid var(--border);
      backdrop-filter: blur(12px);
      padding: 20px 32px;
      position: sticky;
      top: 0;
      z-index: 50;
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 16px;
    }
    .brand-title {
      display: flex;
      align-items: center;
      gap: 12px;
    }
    .logo-badge {
      width: 40px;
      height: 40px;
      border-radius: 10px;
      background: linear-gradient(135deg, #2563eb, #06b6d4);
      display: flex;
      align-items: center;
      justify-content: center;
      font-weight: 800;
      font-size: 20px;
      color: #fff;
      box-shadow: 0 4px 14px rgba(37, 99, 235, 0.4);
    }
    .brand-text h1 {
      font-size: 18px;
      font-weight: 700;
      letter-spacing: -0.5px;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .version-tag {
      font-size: 11px;
      background: rgba(59, 130, 246, 0.15);
      border: 1px solid rgba(59, 130, 246, 0.3);
      color: var(--accent-cyan);
      padding: 2px 8px;
      border-radius: 999px;
      font-family: var(--font-mono);
      font-weight: 600;
    }
    .brand-text p {
      font-size: 12px;
      color: var(--text-secondary);
    }
    .header-status {
      display: flex;
      align-items: center;
      gap: 12px;
    }
    .status-pill {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 12px;
      color: var(--accent-emerald);
      background: rgba(16, 185, 129, 0.1);
      border: 1px solid rgba(16, 185, 129, 0.25);
      padding: 5px 12px;
      border-radius: 999px;
      font-weight: 500;
    }
    .status-dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--accent-emerald);
      box-shadow: 0 0 8px var(--accent-emerald);
    }
    .container {
      max-width: 1280px;
      margin: 28px auto;
      padding: 0 24px;
    }
    .search-panel {
      background: var(--bg-secondary);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 24px;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
      margin-bottom: 24px;
    }
    .search-form {
      display: flex;
      gap: 12px;
      align-items: center;
      flex-wrap: wrap;
    }
    .input-wrapper {
      flex: 1;
      min-width: 280px;
      position: relative;
    }
    .input-label {
      position: absolute;
      top: -9px;
      left: 12px;
      background: var(--bg-secondary);
      padding: 0 6px;
      font-size: 11px;
      font-weight: 600;
      color: var(--accent-blue);
      text-transform: uppercase;
      letter-spacing: 0.5px;
    }
    .styled-input {
      width: 100%;
      background: var(--bg-primary);
      border: 1px solid rgba(255, 255, 255, 0.15);
      padding: 12px 16px;
      border-radius: 8px;
      color: var(--text-primary);
      font-family: var(--font-mono);
      font-size: 15px;
      outline: none;
      transition: all 0.2s;
    }
    .styled-input:focus {
      border-color: var(--accent-blue);
      box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.2);
    }
    .styled-select {
      background: var(--bg-primary);
      border: 1px solid rgba(255, 255, 255, 0.15);
      padding: 12px 16px;
      border-radius: 8px;
      color: var(--text-primary);
      font-size: 14px;
      outline: none;
      cursor: pointer;
    }
    .btn {
      padding: 12px 24px;
      border-radius: 8px;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 8px;
      border: none;
      transition: all 0.2s;
    }
    .btn-primary {
      background: linear-gradient(135deg, #2563eb, #1d4ed8);
      color: #fff;
      box-shadow: 0 4px 12px rgba(37, 99, 235, 0.3);
    }
    .btn-primary:hover {
      background: linear-gradient(135deg, #3b82f6, #2563eb);
      transform: translateY(-1px);
    }
    .btn-secondary {
      background: rgba(255, 255, 255, 0.06);
      border: 1px solid var(--border);
      color: var(--text-secondary);
    }
    .btn-secondary:hover {
      background: rgba(255, 255, 255, 0.12);
      color: var(--text-primary);
    }
    .timing-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 16px;
      margin-bottom: 24px;
    }
    .timing-card {
      background: var(--bg-secondary);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 16px 20px;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    .timing-card.highlight {
      border-color: rgba(16, 185, 129, 0.35);
      background: linear-gradient(135deg, rgba(16, 185, 129, 0.05) 0%, rgba(17, 24, 39, 0.8) 100%);
    }
    .timing-label {
      font-size: 12px;
      color: var(--text-secondary);
      display: flex;
      align-items: center;
      gap: 6px;
    }
    .timing-value {
      font-size: 24px;
      font-weight: 700;
      font-family: var(--font-mono);
      color: var(--text-primary);
    }
    .timing-unit {
      font-size: 13px;
      color: var(--text-muted);
      font-weight: 400;
    }
    .content-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 24px;
    }
    @media (max-width: 980px) {
      .content-grid { grid-template-columns: 1fr; }
    }
    .card {
      background: var(--bg-secondary);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 24px;
      box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2);
    }
    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 20px;
      padding-bottom: 12px;
      border-bottom: 1px solid var(--border);
    }
    .card-title {
      font-size: 16px;
      font-weight: 700;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .prop-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }
    .prop-table tr {
      border-bottom: 1px solid rgba(255, 255, 255, 0.04);
    }
    .prop-table td {
      padding: 10px 6px;
      vertical-align: top;
    }
    .prop-key {
      color: var(--text-secondary);
      width: 150px;
      font-weight: 500;
    }
    .prop-val {
      font-family: var(--font-mono);
      color: var(--text-primary);
      word-break: break-all;
    }
    .copyable {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      background: rgba(0, 0, 0, 0.25);
      padding: 4px 8px;
      border-radius: 6px;
      border: 1px solid rgba(255, 255, 255, 0.05);
    }
    .copy-btn {
      background: none;
      border: none;
      color: var(--text-muted);
      cursor: pointer;
      font-size: 12px;
      padding: 2px 6px;
      border-radius: 4px;
    }
    .copy-btn:hover {
      color: var(--accent-blue);
      background: rgba(59, 130, 246, 0.1);
    }
    .sig-badge {
      display: inline-block;
      font-size: 11px;
      font-family: var(--font-mono);
      font-weight: 600;
      color: #93c5fd;
      background: rgba(59, 130, 246, 0.15);
      border: 1px solid rgba(59, 130, 246, 0.3);
      padding: 2px 6px;
      border-radius: 4px;
      margin-right: 6px;
    }
    .video-hero {
      display: flex;
      gap: 20px;
      align-items: flex-start;
      margin-bottom: 20px;
    }
    .video-cover {
      width: 120px;
      height: 160px;
      border-radius: 8px;
      object-fit: cover;
      border: 1px solid var(--border);
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4);
      background: #1e293b;
    }
    .video-meta h3 {
      font-size: 16px;
      font-weight: 600;
      margin-bottom: 8px;
      line-height: 1.4;
    }
    .author-pill {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      background: rgba(255, 255, 255, 0.06);
      padding: 4px 12px;
      border-radius: 999px;
      font-size: 13px;
      margin-bottom: 12px;
    }
    .stats-row {
      display: flex;
      gap: 16px;
      flex-wrap: wrap;
    }
    .stat-item {
      font-size: 12px;
      color: var(--text-secondary);
      display: flex;
      align-items: center;
      gap: 4px;
    }
    .stat-num {
      font-weight: 700;
      color: var(--text-primary);
      font-family: var(--font-mono);
    }
    .json-box {
      background: #090d16;
      border: 1px solid rgba(255, 255, 255, 0.06);
      border-radius: 8px;
      padding: 14px;
      font-family: var(--font-mono);
      font-size: 12px;
      color: #cbd5e1;
      max-height: 420px;
      overflow: auto;
      white-space: pre-wrap;
      word-break: break-all;
    }
    .tab-bar {
      display: flex;
      gap: 8px;
      margin-bottom: 14px;
    }
    .tab-btn {
      background: none;
      border: 1px solid transparent;
      color: var(--text-secondary);
      padding: 6px 14px;
      border-radius: 6px;
      font-size: 13px;
      cursor: pointer;
      font-weight: 500;
    }
    .tab-btn.active {
      background: rgba(59, 130, 246, 0.15);
      border-color: rgba(59, 130, 246, 0.3);
      color: #fff;
    }
    .spinner {
      width: 16px;
      height: 16px;
      border: 2px solid rgba(255, 255, 255, 0.3);
      border-radius: 50%;
      border-top-color: #fff;
      animation: spin 0.8s linear infinite;
      display: none;
    }
    @keyframes spin { to { transform: rotate(360deg); } }
  </style>
</head>
<body>
  <header class="header">
    <div class="brand-title">
      <div class="logo-badge">iOS</div>
      <div class="brand-text">
        <h1>抖音 iOS 六神签名与设备指纹测试台 <span class="version-tag">v40.5.0</span></h1>
        <p>支持 ngrok 公网转发 · 真实 iPhone 硬件环境 · 160位 odin_tt 激活凭据</p>
      </div>
    </div>
    <div class="header-status">
      <div class="status-pill">
        <span class="status-dot"></span>
        <span id="headerDevText">iPhone 15 Pro (iOS 17.4)</span>
      </div>
    </div>
  </header>

  <main class="container">
    <!-- 控制面板 -->
    <section class="search-panel">
      <form class="search-form" onsubmit="event.preventDefault(); triggerTest();">
        <div class="input-wrapper">
          <span class="input-label">视频 作品 ID (Aweme ID)</span>
          <input type="text" id="awemeIdInput" class="styled-input" value="7512447087637417251" placeholder="输入抖音作品 ID">
        </div>
        <select id="modelSelect" class="styled-select">
          <option value="iphone_15_pro" selected>iPhone 15 Pro (iOS 17.4)</option>
          <option value="iphone_14_pro">iPhone 14 Pro (iOS 16.5)</option>
          <option value="iphone_13">iPhone 13 (iOS 16.0)</option>
          <option value="iphone_11">iPhone 11 (iOS 14.8)</option>
        </select>
        <button type="submit" id="runBtn" class="btn btn-primary">
          <span class="spinner" id="btnSpinner"></span>
          <span>⚡ 发起全链路测试</span>
        </button>
        <button type="button" id="regBtn" class="btn btn-secondary" onclick="triggerRegister();">
          <span>🔄 注册换一台新真机</span>
        </button>
        <button type="button" id="resetBtn" class="btn btn-secondary" onclick="triggerReset();" style="border-color: rgba(16, 185, 129, 0.4); color: #34d399;">
          <span>🛡️ 一键重置官方高信誉设备</span>
        </button>
      </form>
    </section>

    <!-- 性能与耗时仪表盘 -->
    <section class="timing-grid">
      <div class="timing-card">
        <div class="timing-label">⚡ 六神算法加签耗时</div>
        <div class="timing-value"><span id="timeSig">--</span> <span class="timing-unit">ms</span></div>
      </div>
      <div class="timing-card">
        <div class="timing-label">🌐 网关网络传输耗时</div>
        <div class="timing-value"><span id="timeNet">--</span> <span class="timing-unit">ms</span></div>
      </div>
      <div class="timing-card highlight">
        <div class="timing-label">🚀 全链路端到端总耗时</div>
        <div class="timing-value" style="color: var(--accent-emerald);"><span id="timeTotal">--</span> <span class="timing-unit">ms</span></div>
      </div>
      <div class="timing-card">
        <div class="timing-label">📡 接口响应状态码</div>
        <div class="timing-value" id="resStatus" style="font-size: 20px;">READY</div>
      </div>
    </section>

    <!-- 主展示面板 -->
    <div class="content-grid">
      <!-- 左栏：设备硬件与冷启动凭据 -->
      <div class="card">
        <div class="card-header">
          <div class="card-title">📱 iOS 设备硬件与冷启动凭据</div>
          <span class="version-tag" id="badgeModel">iPhone 15 Pro</span>
        </div>
        <table class="prop-table">
          <tr>
            <td class="prop-key">机型 / 架构</td>
            <td class="prop-val" id="valDevice">Apple iPhone 15 Pro (arm64e)</td>
          </tr>
          <tr>
            <td class="prop-key">系统 / API</td>
            <td class="prop-val" id="valOS">iOS 17.4 (API 18)</td>
          </tr>
          <tr>
            <td class="prop-key">设备标识 (DID)</td>
            <td class="prop-val">
              <div class="copyable"><span id="valDID">--</span><button class="copy-btn" onclick="copyText('valDID')">复制</button></div>
            </td>
          </tr>
          <tr>
            <td class="prop-key">安装标识 (IID)</td>
            <td class="prop-val">
              <div class="copyable"><span id="valIID">--</span><button class="copy-btn" onclick="copyText('valIID')">复制</button></div>
            </td>
          </tr>
          <tr>
            <td class="prop-key">客户端 CDID</td>
            <td class="prop-val"><span id="valCDID">--</span></td>
          </tr>
          <tr>
            <td class="prop-key">网关通行凭证 (odin_tt)</td>
            <td class="prop-val">
              <div class="copyable"><span id="valOdin">--</span><button class="copy-btn" onclick="copyText('valOdin')">复制</button></div>
            </td>
          </tr>
          <tr>
            <td class="prop-key">设备令牌 (x-tt-dt)</td>
            <td class="prop-val">
              <div class="copyable"><span id="valDt">--</span><button class="copy-btn" onclick="copyText('valDt')">复制</button></div>
            </td>
          </tr>
          <tr>
            <td class="prop-key">用户代理 (User-Agent)</td>
            <td class="prop-val" style="font-size: 11px;" id="valUA">--</td>
          </tr>
        </table>
      </div>

      <!-- 右栏：六神验签数值 -->
      <div class="card">
        <div class="card-header">
          <div class="card-title">🛡️ 字节跳动“六神”安全验签数值</div>
          <span class="version-tag" style="color: var(--accent-emerald); border-color: rgba(16,185,129,0.3); background: rgba(16,185,129,0.1);">Verified</span>
        </div>
        <table class="prop-table">
          <tr>
            <td class="prop-key"><span class="sig-badge">X-Gorgon</span></td>
            <td class="prop-val"><div class="copyable"><span id="sigGorgon">--</span><button class="copy-btn" onclick="copyText('sigGorgon')">复制</button></div></td>
          </tr>
          <tr>
            <td class="prop-key"><span class="sig-badge">X-Khronos</span></td>
            <td class="prop-val"><span id="sigKhronos">--</span></td>
          </tr>
          <tr>
            <td class="prop-key"><span class="sig-badge">X-Helios</span></td>
            <td class="prop-val"><div class="copyable"><span id="sigHelios">--</span><button class="copy-btn" onclick="copyText('sigHelios')">复制</button></div></td>
          </tr>
          <tr>
            <td class="prop-key"><span class="sig-badge">X-Medusa</span></td>
            <td class="prop-val"><div class="copyable"><span id="sigMedusa">--</span><button class="copy-btn" onclick="copyText('sigMedusa')">复制</button></div></td>
          </tr>
          <tr>
            <td class="prop-key"><span class="sig-badge">X-Argus</span></td>
            <td class="prop-val"><span id="sigArgus">--</span></td>
          </tr>
          <tr>
            <td class="prop-key"><span class="sig-badge">X-Ladon</span></td>
            <td class="prop-val"><span id="sigLadon">--</span></td>
          </tr>
          <tr>
            <td class="prop-key"><span class="sig-badge">X-SS-STUB</span></td>
            <td class="prop-val"><span id="sigStub">--</span></td>
          </tr>
        </table>
      </div>
    </div>

    <!-- 视频预览卡片 -->
    <div class="card" style="margin-top: 24px;">
      <div class="card-header">
        <div class="card-title">🎬 接口解析视频成果</div>
        <span class="version-tag" id="videoStatusTag">等待测试</span>
      </div>
      <div class="video-hero" id="videoHeroBox" style="display: none;">
        <img id="videoCover" class="video-cover" src="" alt="封面">
        <div class="video-meta" style="flex: 1;">
          <h3 id="videoTitle">--</h3>
          <div class="author-pill">
            <span>👤 作者: <strong id="videoAuthor">--</strong></span>
            <span style="color: var(--text-muted);">|</span>
            <span>抖音号: <span id="videoAuthorId">--</span></span>
          </div>
          <div class="stats-row" style="margin-bottom: 16px;">
            <div class="stat-item">👍 点赞: <span class="stat-num" id="statDigg">0</span></div>
            <div class="stat-item">💬 评论: <span class="stat-num" id="statComment">0</span></div>
            <div class="stat-item">⭐ 收藏: <span class="stat-num" id="statCollect">0</span></div>
          </div>
          <div>
            <a id="playLink" href="#" target="_blank" class="btn btn-primary" style="padding: 8px 16px; font-size: 13px;">▶️ 点击打开官方无水印播放直链</a>
          </div>
        </div>
      </div>
      <div id="videoEmptyPlaceholder" style="padding: 30px; text-align: center; color: var(--text-muted); font-size: 14px;">
        点击上方“发起全链路测试”，将实时请求字节跳动网关并渲染此作品解析详情
      </div>
    </div>

    <!-- 详细报文检查器 -->
    <div class="card" style="margin-top: 24px;">
      <div class="card-header">
        <div class="card-title">🔍 HTTP 传输全量报文透视 (Request & Response)</div>
        <div class="tab-bar">
          <button class="tab-btn active" onclick="switchTab('headers', this)">Request Headers</button>
          <button class="tab-btn" onclick="switchTab('raw', this)">Raw Response JSON</button>
        </div>
      </div>
      <div id="tabHeaders" class="json-box">-- 点击测试后自动装填请求头与 Cookie 链 --</div>
      <div id="tabRaw" class="json-box" style="display: none;">-- 点击测试后自动装填字节跳动网关返回的真实 JSON --</div>
    </div>
  </main>

  <script>
    function copyText(elemId) {
      const text = document.getElementById(elemId).innerText;
      navigator.clipboard.writeText(text).then(() => {
        alert('已复制到剪贴板！');
      });
    }

    function switchTab(tab, btn) {
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      if (tab === 'headers') {
        document.getElementById('tabHeaders').style.display = 'block';
        document.getElementById('tabRaw').style.display = 'none';
      } else {
        document.getElementById('tabHeaders').style.display = 'none';
        document.getElementById('tabRaw').style.display = 'block';
      }
    }

    async function loadDeviceInfo() {
      try {
        const res = await fetch('/api/device_info');
        const d = await res.json();
        renderDevice(d);
      } catch (e) {
        console.error('Failed to load device:', e);
      }
    }

    function renderDevice(d) {
      const prof = d.profile || {};
      document.getElementById('headerDevText').innerText = `${prof.device_model || 'iPhone 15 Pro'} (${prof.os || 'iOS'} ${prof.os_version || '17.4'})`;
      document.getElementById('badgeModel').innerText = prof.device_model || 'iPhone 15 Pro';
      document.getElementById('valDevice').innerText = `Apple ${prof.device_model || 'iPhone 15 Pro'} (${prof.device_type || 'iPhone15,2'})`;
      document.getElementById('valOS').innerText = `iOS ${prof.os_version || '17.4'} (API ${prof.os_api || '18'})`;
      document.getElementById('valDID').innerText = d.device_id || '--';
      document.getElementById('valIID').innerText = d.install_id || '--';
      document.getElementById('valCDID').innerText = prof.cdid || '--';
      if (d.odin_tt && d.odin_tt.length > 20) {
        document.getElementById('valOdin').innerText = d.odin_tt;
        document.getElementById('valOdin').style.color = 'var(--accent-emerald)';
      } else {
        document.getElementById('valOdin').innerText = '未激活 (点击上方“一键重置官方高信誉设备”即可激活)';
        document.getElementById('valOdin').style.color = 'var(--accent-amber)';
      }
      document.getElementById('valDt').innerText = d.device_token ? (d.device_token.slice(0, 40) + '...') : '--';
      document.getElementById('valUA').innerText = prof.user_agent || '--';
    }

    async function triggerReset() {
      const resetBtn = document.getElementById('resetBtn');
      resetBtn.disabled = true;
      resetBtn.innerText = '⏳ 正在重置为官方真机...';
      try {
        const res = await fetch('/api/reset_device', { method: 'POST' });
        const d = await res.json();
        renderDevice(d);
        alert(`已成功重置为官方高信誉激活真机！\\nDID: ${d.device_id}\\nIID: ${d.install_id}\\nodin_tt: 160 位网关通行凭证已就绪！`);
      } catch (e) {
        alert('重置异常: ' + e);
      } finally {
        resetBtn.disabled = false;
        resetBtn.innerHTML = '<span>🛡️ 一键重置官方高信誉设备</span>';
      }
    }

    async function triggerTest() {
      const awemeId = document.getElementById('awemeIdInput').value.trim();
      if (!awemeId) {
        alert('请输入有效的作品 ID');
        return;
      }
      const model = document.getElementById('modelSelect').value;
      const btn = document.getElementById('runBtn');
      const spinner = document.getElementById('btnSpinner');
      btn.disabled = true;
      spinner.style.display = 'inline-block';

      try {
        const res = await fetch('/api/test_aweme', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ aweme_id: awemeId, model: model })
        });
        const data = await res.json();
        renderResults(data);
      } catch (e) {
        alert('测试请求异常: ' + e);
      } finally {
        btn.disabled = false;
        spinner.style.display = 'none';
      }
    }

    async function triggerRegister() {
      const model = document.getElementById('modelSelect').value;
      const regBtn = document.getElementById('regBtn');
      regBtn.disabled = true;
      regBtn.innerText = '⏳ 正在向网关注册...';
      try {
        const res = await fetch('/api/register_device', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ model: model })
        });
        const d = await res.json();
        renderDevice(d);
        alert(`真机注册与激活完成！\\nDID: ${d.device_id}\\nIID: ${d.install_id}\\nodin_tt: ${d.odin_tt ? d.odin_tt.slice(0, 32) + '...' : '已继承高信誉凭据'}`);
      } catch (e) {
        alert('注册异常: ' + e);
      } finally {
        regBtn.disabled = false;
        regBtn.innerText = '🔄 注册换一台新真机';
      }
    }

    function renderResults(data) {
      if (data.device) renderDevice(data.device);

      // 耗时渲染
      if (data.timing) {
        document.getElementById('timeSig').innerText = data.timing.signature_ms;
        document.getElementById('timeNet').innerText = data.timing.network_ms;
        document.getElementById('timeTotal').innerText = data.timing.total_ms;
      }

      const httpCode = data.response ? data.response.status_code : 500;
      const rStatus = document.getElementById('resStatus');
      if (httpCode === 200) {
        rStatus.innerText = 'HTTP 200 (OK)';
        rStatus.style.color = 'var(--accent-emerald)';
      } else {
        rStatus.innerText = `HTTP ${httpCode}`;
        rStatus.style.color = 'var(--accent-rose)';
      }

      // 六神数值
      const sigs = data.signatures || {};
      document.getElementById('sigGorgon').innerText = sigs.x_gorgon || '--';
      document.getElementById('sigKhronos').innerText = sigs.x_khronos || '--';
      document.getElementById('sigHelios').innerText = sigs.x_helios || '--';
      document.getElementById('sigMedusa').innerText = sigs.x_medusa ? (sigs.x_medusa.slice(0, 60) + '...') : '--';
      document.getElementById('sigArgus').innerText = sigs.x_argus || '--';
      document.getElementById('sigLadon').innerText = sigs.x_ladon || '--';
      document.getElementById('sigStub').innerText = sigs.x_ss_stub || '--';

      // 视频信息渲染
      const resJson = (data.response && data.response.data) || {};
      const detail = resJson.aweme_detail || {};
      if (detail && (detail.desc || detail.aweme_id)) {
        document.getElementById('videoEmptyPlaceholder').style.display = 'none';
        document.getElementById('videoHeroBox').style.display = 'flex';
        document.getElementById('videoStatusTag').innerText = '解析成功';
        document.getElementById('videoStatusTag').style.color = 'var(--accent-emerald)';

        document.getElementById('videoTitle').innerText = detail.desc || '(该视频无文案)';
        const author = detail.author || {};
        document.getElementById('videoAuthor').innerText = author.nickname || '未知';
        document.getElementById('videoAuthorId').innerText = author.unique_id || author.short_id || '--';

        const stats = detail.statistics || {};
        document.getElementById('statDigg').innerText = (stats.digg_count || 0).toLocaleString();
        document.getElementById('statComment').innerText = (stats.comment_count || 0).toLocaleString();
        document.getElementById('statCollect').innerText = (stats.collect_count || 0).toLocaleString();

        const video = detail.video || {};
        const covers = (video.cover && video.cover.url_list) || [];
        if (covers.length > 0) {
          document.getElementById('videoCover').src = covers[0];
        }
        const plays = (video.play_addr && video.play_addr.url_list) || [];
        if (plays.length > 0) {
          document.getElementById('playLink').href = plays[0];
          document.getElementById('playLink').style.display = 'inline-flex';
        } else {
          document.getElementById('playLink').style.display = 'none';
        }
      } else {
        document.getElementById('videoEmptyPlaceholder').style.display = 'block';
        document.getElementById('videoHeroBox').style.display = 'none';
        const rawHint = resJson.status_msg || (data.response && data.response.status_code !== 200 ? `HTTP ${data.response.status_code}` : '空响应或受限（请点击上方“一键重置官方高信誉设备”）');
        document.getElementById('videoStatusTag').innerText = rawHint;
        document.getElementById('videoStatusTag').style.color = 'var(--accent-rose)';
      }

      // 报文面板
      document.getElementById('tabHeaders').innerText = JSON.stringify(data.request ? data.request.headers : {}, null, 2);
      document.getElementById('tabRaw').innerText = JSON.stringify(resJson, null, 2);
    }

    // 页面初次载入
    window.onload = loadDeviceInfo;
  </script>
</body>
</html>
"""


class TestServerHandler(BaseHTTPRequestHandler):
    """Threading HTTP request handler for live testing and ngrok support."""

    def _set_cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(200)
        self._set_cors()
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/" or parsed.path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self._set_cors()
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode("utf-8"))
        elif parsed.path == "/api/device_info":
            client.ensure_active_session()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self._set_cors()
            self.end_headers()
            rec = client.device_record
            self.wfile.write(json.dumps(rec, ensure_ascii=False).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        parsed = urlparse(self.path)
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
        try:
            req_data = json.loads(body)
        except Exception:
            req_data = {}

        if parsed.path == "/api/register_device":
            model = req_data.get("model", "iphone_15_pro")
            rec = client.register_device(model_name=model)
            client.ensure_active_session()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self._set_cors()
            self.end_headers()
            self.wfile.write(json.dumps(client.device_record, ensure_ascii=False).encode("utf-8"))

        elif parsed.path == "/api/reset_device":
            fallback = client.registrar.get_verified_fallback()
            client.apply_device_record(fallback)
            client.registrar.save_device("default", client.device_record)
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self._set_cors()
            self.end_headers()
            self.wfile.write(json.dumps(client.device_record, ensure_ascii=False).encode("utf-8"))

        elif parsed.path == "/api/test_aweme":
            client.ensure_active_session()
            aweme_id = str(req_data.get("aweme_id", "7512447087637417251")).strip()
            url = "https://aweme.snssdk.com/aweme/v1/aweme/detail/"
            post_data = {
                "aweme_id": aweme_id,
                "aweme_type": "0",
                "link_id": "",
                "location_permission": "1",
                "request_source": "140",
                "sec_user_id": "",
                "share_source": "copy"
            }

            # 1. Measure Signature Timing
            t0 = time.perf_counter()
            signed = client.sign_request(method="POST", url=url, data=post_data)
            t1 = time.perf_counter()

            # 2. Measure Network Timing
            resp = client.session.post(
                signed["url"],
                headers=signed["header"],
                data=post_data,
                timeout=12
            )
            t2 = time.perf_counter()

            sig_ms = round((t1 - t0) * 1000, 2)
            net_ms = round((t2 - t1) * 1000, 2)
            total_ms = round((t2 - t0) * 1000, 2)

            try:
                res_data = resp.json()
            except Exception:
                res_data = {"raw_text": resp.text[:500]}

            result = {
                "timing": {
                    "signature_ms": sig_ms,
                    "network_ms": net_ms,
                    "total_ms": total_ms
                },
                "device": client.device_record,
                "signatures": signed.get("signatures", {}),
                "request": {
                    "url": signed["url"],
                    "headers": signed["header"],
                    "data": post_data
                },
                "response": {
                    "status_code": resp.status_code,
                    "data": res_data
                }
            }

            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self._set_cors()
            self.end_headers()
            self.wfile.write(json.dumps(result, ensure_ascii=False).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()


def run_server(port: int = 8888):
    server_address = ("0.0.0.0", port)
    httpd = ThreadingHTTPServer(server_address, TestServerHandler)
    print("=" * 86)
    print(f"  [+] 字节跳动 / 抖音 iOS v40.5.0 六神签名测试服务器已启动")
    print(f"  [+] 本地访问地址  : http://127.0.0.1:{port}")
    print(f"  [+] 局域网访问地址: http://0.0.0.0:{port}")
    print(f"  [+] ngrok 映射命令: ngrok http {port}")
    print("=" * 86)
    print("等待外部请求测试中 (按 Ctrl+C 可停止)...")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[+] 服务器正常停止。")
        httpd.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run iOS Douyin Live Test Server")
    parser.add_argument("--port", type=int, default=8888, help="Listening port (default: 8888)")
    args = parser.parse_args()
    run_server(port=args.port)
