# -*- coding: utf-8 -*-
"""
ByteDance / Douyin Android Live Test Web Server (v40.5.0)
=========================================================
Local test server with premium web frontend for third-party demonstration & ngrok tunneling:
- Visualizes Android hardware environment fingerprints in detail (HUAWEI Mate 60 Pro, Pixel 4, Xiaomi 14)
- Real-time Seven-God signature calculation (X-Gorgon, X-Khronos, X-Helios, X-Medusa, X-Argus, X-Ladon, X-SS-STUB)
- Detailed HTTP request & response breakdown with millisecond-precision timings
- Interactive video detail preview (cover, author, stats, direct play URL)
- One-click online switching & registration of fresh Android hardware profiles
- Zero external web framework dependencies (built on Python's ThreadingHTTPServer)
"""

import argparse
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import logging
import os
from pathlib import Path
import sys
import time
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

from client.douyin_client import DouyinClient
from core.unified_dispatcher import UnifiedDispatcher

# Global Android Client Instance (defaults to Huawei Mate 60 Pro)
client = DouyinClient(device_name="default")

HTML_PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>字节跳动 / 抖音 Android v40.5.0 七神签名与设备指纹测试平台</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700&family=PingFang+SC:wght@400;500;600;700&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg-primary: #0b0f19;
      --bg-secondary: #111827;
      --bg-card: #162032;
      --bg-card-hover: #1c283f;
      --border: rgba(255, 255, 255, 0.08);
      --border-accent: rgba(16, 185, 129, 0.4);
      --accent-emerald: #10b981;
      --accent-cyan: #06b6d4;
      --accent-blue: #3b82f6;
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
      background: linear-gradient(180deg, rgba(16, 185, 129, 0.08) 0%, rgba(15, 23, 42, 0.6) 100%);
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
      gap: 14px;
    }
    .logo-badge {
      width: 42px;
      height: 42px;
      border-radius: 10px;
      background: linear-gradient(135deg, #10b981 0%, #06b6d4 100%);
      display: flex;
      align-items: center;
      justify-content: center;
      font-weight: 800;
      font-size: 20px;
      box-shadow: 0 0 20px rgba(16, 185, 129, 0.4);
      color: #fff;
    }
    .brand-info h1 {
      font-size: 20px;
      font-weight: 700;
      letter-spacing: -0.5px;
      display: flex;
      align-items: center;
      gap: 10px;
    }
    .brand-info p {
      font-size: 13px;
      color: var(--text-secondary);
    }
    .version-tag {
      font-size: 11px;
      font-weight: 700;
      padding: 2px 8px;
      border-radius: 6px;
      background: rgba(16, 185, 129, 0.15);
      border: 1px solid rgba(16, 185, 129, 0.35);
      color: #34d399;
      letter-spacing: 0.5px;
    }
    .header-status {
      display: flex;
      align-items: center;
      gap: 12px;
    }
    .status-pill {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 6px 14px;
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 20px;
      font-size: 12px;
      font-family: var(--font-mono);
      color: var(--accent-emerald);
    }
    .status-dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--accent-emerald);
      box-shadow: 0 0 10px var(--accent-emerald);
      animation: pulse 2s infinite;
    }
    @keyframes pulse {
      0%, 100% { opacity: 1; transform: scale(1); }
      50% { opacity: 0.4; transform: scale(0.85); }
    }

    .container {
      max-width: 1440px;
      margin: 0 auto;
      padding: 28px 24px;
    }

    /* 顶部控制栏 */
    .control-panel {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 20px 24px;
      margin-bottom: 24px;
      box-shadow: 0 8px 30px rgba(0, 0, 0, 0.25);
    }
    .control-form {
      display: flex;
      align-items: center;
      gap: 14px;
      flex-wrap: wrap;
    }
    .input-group {
      flex: 1;
      min-width: 280px;
      position: relative;
    }
    .input-group label {
      position: absolute;
      top: -9px;
      left: 12px;
      background: var(--bg-card);
      padding: 0 6px;
      font-size: 11px;
      font-weight: 600;
      color: var(--accent-emerald);
      text-transform: uppercase;
      letter-spacing: 0.5px;
    }
    .styled-input {
      width: 100%;
      background: var(--bg-secondary);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 12px 16px;
      color: var(--text-primary);
      font-size: 14px;
      font-family: var(--font-mono);
      outline: none;
      transition: all 0.2s ease;
    }
    .styled-input:focus {
      border-color: var(--accent-emerald);
      box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.15);
    }
    .styled-select {
      background: var(--bg-secondary);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 12px 16px;
      color: var(--text-primary);
      font-size: 13px;
      font-weight: 500;
      outline: none;
      cursor: pointer;
    }
    .styled-select:focus {
      border-color: var(--accent-emerald);
    }

    .btn {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 12px 22px;
      border-radius: 8px;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.2s ease;
      border: none;
      white-space: nowrap;
    }
    .btn-primary {
      background: linear-gradient(135deg, #10b981 0%, #059669 100%);
      color: #fff;
      box-shadow: 0 4px 15px rgba(16, 185, 129, 0.3);
    }
    .btn-primary:hover {
      opacity: 0.92;
      transform: translateY(-1px);
    }
    .btn-secondary {
      background: rgba(255, 255, 255, 0.05);
      border: 1px solid var(--border);
      color: var(--text-secondary);
    }
    .btn-secondary:hover {
      background: rgba(255, 255, 255, 0.09);
      color: var(--text-primary);
    }
    .spinner {
      display: none;
      width: 14px;
      height: 14px;
      border: 2px solid rgba(255, 255, 255, 0.2);
      border-top-color: #fff;
      border-radius: 50%;
      animation: spin 0.8s linear infinite;
    }
    @keyframes spin {
      to { transform: rotate(360deg); }
    }

    /* 耗时与状态指标行 */
    .timing-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 16px;
      margin-bottom: 24px;
    }
    .timing-card {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 16px 20px;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    .timing-card.highlight {
      border-color: var(--border-accent);
      background: linear-gradient(180deg, rgba(16, 185, 129, 0.08) 0%, rgba(22, 32, 50, 1) 100%);
    }
    .timing-label {
      font-size: 12px;
      color: var(--text-muted);
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.5px;
    }
    .timing-value {
      font-size: 26px;
      font-weight: 700;
      font-family: var(--font-mono);
      display: flex;
      align-items: baseline;
      gap: 4px;
    }
    .timing-unit {
      font-size: 13px;
      font-weight: 500;
      color: var(--text-secondary);
    }

    /* 主内容两栏网格 */
    .content-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 24px;
    }
    @media (max-width: 1024px) {
      .content-grid { grid-template-columns: 1fr; }
    }

    .card {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      overflow: hidden;
      display: flex;
      flex-direction: column;
    }
    .card-header {
      padding: 16px 20px;
      border-bottom: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      background: rgba(0, 0, 0, 0.15);
    }
    .card-title {
      font-size: 14px;
      font-weight: 700;
      display: flex;
      align-items: center;
      gap: 8px;
    }

    /* 属性键值列表 */
    .prop-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 12.5px;
    }
    .prop-table tr {
      border-bottom: 1px solid rgba(255, 255, 255, 0.04);
    }
    .prop-table tr:last-child {
      border-bottom: none;
    }
    .prop-table tr:hover {
      background: rgba(255, 255, 255, 0.02);
    }
    .prop-key {
      padding: 10px 16px;
      color: var(--text-secondary);
      font-weight: 500;
      width: 160px;
      white-space: nowrap;
    }
    .prop-val {
      padding: 10px 16px;
      font-family: var(--font-mono);
      color: var(--text-primary);
      word-break: break-all;
    }
    .copyable {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }
    .copy-btn {
      background: transparent;
      border: 1px solid var(--border);
      border-radius: 4px;
      color: var(--text-muted);
      padding: 2px 6px;
      font-size: 11px;
      cursor: pointer;
    }
    .copy-btn:hover {
      color: var(--text-primary);
      border-color: var(--accent-emerald);
    }

    /* 视频展示区 */
    .video-hero {
      padding: 20px;
      display: flex;
      gap: 20px;
      background: rgba(0, 0, 0, 0.2);
    }
    .video-cover-wrap {
      width: 140px;
      height: 186px;
      border-radius: 8px;
      overflow: hidden;
      background: #000;
      position: relative;
      flex-shrink: 0;
      border: 1px solid var(--border);
    }
    .video-cover {
      width: 100%;
      height: 100%;
      object-fit: cover;
    }
    .video-meta {
      display: flex;
      flex-direction: column;
      gap: 10px;
      flex: 1;
    }
    .video-desc {
      font-size: 15px;
      font-weight: 600;
      line-height: 1.4;
      display: -webkit-box;
      -webkit-line-clamp: 3;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }
    .author-badge {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 13px;
      color: var(--text-secondary);
    }
    .stats-row {
      display: flex;
      gap: 16px;
      margin-top: auto;
      font-family: var(--font-mono);
      font-size: 12px;
    }
    .stat-item {
      display: flex;
      align-items: center;
      gap: 6px;
    }
    .stat-num {
      color: var(--accent-cyan);
      font-weight: 700;
    }

    /* 报文标签页 */
    .tabs-nav {
      display: flex;
      background: rgba(0, 0, 0, 0.2);
      border-bottom: 1px solid var(--border);
    }
    .tab-btn {
      padding: 10px 18px;
      background: transparent;
      border: none;
      color: var(--text-secondary);
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      border-bottom: 2px solid transparent;
      transition: all 0.2s ease;
    }
    .tab-btn.active {
      color: var(--accent-emerald);
      border-bottom-color: var(--accent-emerald);
      background: rgba(16, 185, 129, 0.05);
    }
    .code-viewer {
      padding: 16px;
      background: #0d131f;
      font-family: var(--font-mono);
      font-size: 12px;
      line-height: 1.6;
      color: #cbd5e1;
      overflow: auto;
      max-height: 380px;
      white-space: pre-wrap;
      word-break: break-all;
    }
  </style>
</head>
<body>

  <!-- 顶部导航栏 -->
  <header class="header">
    <div class="brand-title">
      <div class="logo-badge">🤖</div>
      <div class="brand-info">
        <h1>字节跳动 / 抖音 Android 七神签名与指纹控制台 <span class="version-tag">v40.5.0</span></h1>
        <p>支持 ngrok 穿透 · 真实 Android / 鸿蒙硬件环境 · 160位 odin_tt 与七神安全算法</p>
      </div>
    </div>
    <div class="header-status">
      <div class="status-pill">
        <span class="status-dot"></span>
        <span id="headerDevText">HUAWEI Mate 60 Pro (Android 12)</span>
      </div>
    </div>
  </header>

  <main class="container">
    <!-- 测试控制栏 -->
    <section class="control-panel">
      <form class="control-form" onsubmit="event.preventDefault(); triggerTest();">
        <div class="input-group">
          <label for="awemeIdInput">测试视频作品 ID (Aweme ID)</label>
          <input type="text" id="awemeIdInput" class="styled-input" value="7512447087637417251" placeholder="输入抖音视频作品 ID">
        </div>
        <select id="modelSelect" class="styled-select" onchange="triggerSwitchModel(this.value);">
          <option value="huawei_mate60" selected>华为 Mate 60 Pro (鸿蒙 4.0 / 麒麟9000S)</option>
          <option value="pixel_4">Google Pixel 4 (Android 13 / 骁龙855)</option>
          <option value="default">默认已激活真机 (Default Pool)</option>
        </select>
        <button type="submit" id="runBtn" class="btn btn-primary">
          <span class="spinner" id="btnSpinner"></span>
          <span>⚡ 发起全链路测试</span>
        </button>
        <button type="button" id="regBtn" class="btn btn-secondary" onclick="triggerRegister();">
          <span>🔄 注册全新真机</span>
        </button>
        <button type="button" id="resetBtn" class="btn btn-secondary" onclick="triggerReset();" style="border-color: rgba(16, 185, 129, 0.4); color: #34d399;">
          <span>🛡️ 一键重置官方高信誉设备</span>
        </button>
      </form>
    </section>

    <!-- 性能与耗时仪表盘 -->
    <section class="timing-grid">
      <div class="timing-card">
        <div class="timing-label">⚡ 七神算法加签耗时</div>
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
          <div class="card-title">📱 Android 设备硬件与冷启动凭据</div>
          <span class="version-tag" id="badgeModel">HUAWEI Mate 60 Pro</span>
        </div>
        <table class="prop-table">
          <tr>
            <td class="prop-key">机型品牌 / 型号</td>
            <td class="prop-val" id="valDevice">HUAWEI ALN-AL00 (HUAWEI Mate 60 Pro)</td>
          </tr>
          <tr>
            <td class="prop-key">系统 / API Level</td>
            <td class="prop-val" id="valOS">Android 12 (API 31 / HarmonyOS 4.0)</td>
          </tr>
          <tr>
            <td class="prop-key">芯片架构 / ABI</td>
            <td class="prop-val" id="valCPU">kirin9000s (arm64-v8a)</td>
          </tr>
          <tr>
            <td class="prop-key">屏幕分辨率 / DPI</td>
            <td class="prop-val" id="valRes">1260*2720 (480 DPI / xxhdpi)</td>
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
            <td class="prop-key">开源UDID (openudid)</td>
            <td class="prop-val" id="valOpenudid">--</td>
          </tr>
          <tr>
            <td class="prop-key">客户端UDID (clientudid)</td>
            <td class="prop-val" id="valClientudid">--</td>
          </tr>
          <tr>
            <td class="prop-key">网关通行凭证 (odin_tt)</td>
            <td class="prop-val">
              <div class="copyable" style="color: var(--accent-emerald);">
                <span id="valOdin">--</span>
                <button class="copy-btn" onclick="copyText('valOdin')">复制</button>
              </div>
            </td>
          </tr>
          <tr>
            <td class="prop-key">设备硬件令牌 (x-tt-dt)</td>
            <td class="prop-val" id="valDt">--</td>
          </tr>
          <tr>
            <td class="prop-key">用户代理 (User-Agent)</td>
            <td class="prop-val" id="valUA" style="font-size: 11px;">--</td>
          </tr>
        </table>

        <div class="card-header" style="border-top: 1px solid var(--border); margin-top: 12px;">
          <div class="card-title">🛡️ 字节跳动“七神”安全算法特征 (实时加签)</div>
          <span class="version-tag" style="color: var(--accent-cyan); border-color: rgba(6,182,212,0.3); background: rgba(6,182,212,0.1);">LIVE HASH</span>
        </div>
        <table class="prop-table">
          <tr>
            <td class="prop-key">X-Gorgon (8404流密码)</td>
            <td class="prop-val" style="color: #6ee7b7;"><span id="sigGorgon">--</span></td>
          </tr>
          <tr>
            <td class="prop-key">X-Khronos (时钟防重放)</td>
            <td class="prop-val"><span id="sigKhronos">--</span></td>
          </tr>
          <tr>
            <td class="prop-key">X-Helios (34轮Feistel散列)</td>
            <td class="prop-val" style="color: #93c5fd;"><span id="sigHelios">--</span></td>
          </tr>
          <tr>
            <td class="prop-key">X-Medusa (Protobuf环境质询)</td>
            <td class="prop-val" style="color: #fca5a5;"><span id="sigMedusa">--</span></td>
          </tr>
          <tr>
            <td class="prop-key">X-Argus (SDK证书鉴权)</td>
            <td class="prop-val"><span id="sigArgus">--</span></td>
          </tr>
          <tr>
            <td class="prop-key">X-Ladon (激活许可证)</td>
            <td class="prop-val"><span id="sigLadon">--</span></td>
          </tr>
          <tr>
            <td class="prop-key">X-SS-STUB (Body MD5摘要)</td>
            <td class="prop-val"><span id="sigStub">--</span></td>
          </tr>
          <tr>
            <td class="prop-key">X-TT-Trace-Id (链路追踪)</td>
            <td class="prop-val"><span id="sigTrace">--</span></td>
          </tr>
        </table>
      </div>

      <!-- 右栏：视频解析成果展示与报文控制台 -->
      <div class="card">
        <div class="card-header">
          <div class="card-title">🎬 接口解析视频成果 (真实网关回包)</div>
          <span class="version-tag" id="videoStatusTag" style="color: var(--text-muted); border-color: var(--border);">等待测试</span>
        </div>

        <!-- 视频内容卡片 -->
        <div class="video-hero" id="videoHeroBox" style="display: none;">
          <div class="video-cover-wrap">
            <img id="videoCover" class="video-cover" src="" alt="Video Cover">
          </div>
          <div class="video-meta">
            <div class="video-desc" id="videoTitle">视频文案获取中...</div>
            <div class="author-badge">
              <span>👤 作者: <strong id="videoAuthor" style="color: var(--text-primary);">--</strong></span>
              <span>· UID: <span id="videoAuthorId">--</span></span>
            </div>
            <div class="stats-row">
              <div class="stat-item">❤️ 点赞 <span class="stat-num" id="statDigg">--</span></div>
              <div class="stat-item">💬 评论 <span class="stat-num" id="statComment">--</span></div>
              <div class="stat-item">⭐ 收藏 <span class="stat-num" id="statCollect">--</span></div>
            </div>
            <div style="margin-top: 10px;">
              <a id="playLink" href="#" target="_blank" class="btn btn-primary" style="padding: 6px 14px; font-size: 12px; display: none;">
                ▶ 播放 1080P 高清无水印视频
              </a>
            </div>
          </div>
        </div>

        <div id="videoEmptyPlaceholder" style="padding: 40px 20px; text-align: center; color: var(--text-muted);">
          点击上方「⚡ 发起全链路测试」即可实时调用官方接口解析视频、作者与直链数据
        </div>

        <!-- 报文调试控制台 -->
        <div class="card-header" style="border-top: 1px solid var(--border);">
          <div class="card-title">💻 报文调试控制台 (Request / Response)</div>
        </div>
        <div class="tabs-nav">
          <button class="tab-btn active" onclick="switchTab('tabHeaders', this)">Signed Headers</button>
          <button class="tab-btn" onclick="switchTab('tabUrl', this)">Signed URL</button>
          <button class="tab-btn" onclick="switchTab('tabRaw', this)">Raw Response JSON</button>
        </div>
        <div class="code-viewer" id="tabHeaders">等待发起请求...</div>
        <div class="code-viewer" id="tabUrl" style="display: none;">等待发起请求...</div>
        <div class="code-viewer" id="tabRaw" style="display: none;">等待发起请求...</div>
      </div>
    </div>
  </main>

  <script>
    function copyText(elemId) {
      const text = document.getElementById(elemId).innerText;
      navigator.clipboard.writeText(text).then(() => {
        alert('已复制到剪贴板: ' + text.slice(0, 40) + '...');
      });
    }

    function switchTab(tabId, btn) {
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      document.getElementById('tabHeaders').style.display = 'none';
      document.getElementById('tabUrl').style.display = 'none';
      document.getElementById('tabRaw').style.display = 'none';
      document.getElementById(tabId).style.display = 'block';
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
      const brand = d.device_brand || prof.device_brand || 'HUAWEI';
      const model = d.device_type || prof.device_type || 'HUAWEI Mate 60 Pro';
      const osVer = d.os_version || prof.os_version || '12';

      document.getElementById('headerDevText').innerText = `${brand} ${model} (Android ${osVer})`;
      document.getElementById('badgeModel').innerText = `${brand} ${model}`;
      document.getElementById('valDevice').innerText = `${brand} ${model} (${prof.device_model || 'N/A'})`;
      document.getElementById('valOS').innerText = `Android ${osVer} (API ${prof.os_api || '31'} / ${prof.rom_version || 'HarmonyOS'})`;
      document.getElementById('valCPU').innerText = `${prof.hardware || 'kirin9000s'} (${prof.cpu_abi || 'arm64-v8a'})`;
      document.getElementById('valRes').innerText = `${prof.resolution || '1260*2720'} (${prof.dpi || 480} DPI / ${prof.display_density || 'xxhdpi'})`;
      document.getElementById('valDID').innerText = d.device_id || '--';
      document.getElementById('valIID').innerText = d.install_id || d.iid || '--';
      document.getElementById('valOpenudid').innerText = prof.openudid || '--';
      document.getElementById('valClientudid').innerText = prof.clientudid || '--';

      if (d.odin_tt && d.odin_tt.length > 20) {
        document.getElementById('valOdin').innerText = d.odin_tt;
        document.getElementById('valOdin').style.color = 'var(--accent-emerald)';
      } else {
        document.getElementById('valOdin').innerText = '未激活 (点击上方“一键重置官方高信誉设备”即可激活)';
        document.getElementById('valOdin').style.color = 'var(--accent-amber)';
      }
      document.getElementById('valDt').innerText = d.device_token ? (d.device_token.slice(0, 40) + '...') : '--';
      document.getElementById('valUA').innerText = d.user_agent || prof.user_agent || '--';
    }

    async function triggerSwitchModel(modelName) {
      try {
        const res = await fetch('/api/switch_device', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ model: modelName })
        });
        const d = await res.json();
        renderDevice(d);
      } catch (e) {
        alert('切换机型异常: ' + e);
      }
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
        regBtn.innerText = '🔄 注册全新真机';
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

      // 七神数值
      const sigs = data.signatures || {};
      document.getElementById('sigGorgon').innerText = sigs.x_gorgon || '--';
      document.getElementById('sigKhronos').innerText = sigs.x_khronos || '--';
      document.getElementById('sigHelios').innerText = sigs.x_helios || '--';
      document.getElementById('sigMedusa').innerText = sigs.x_medusa ? (sigs.x_medusa.slice(0, 60) + '...') : '--';
      document.getElementById('sigArgus').innerText = sigs.x_argus ? (sigs.x_argus.slice(0, 50) + '...') : '--';
      document.getElementById('sigLadon').innerText = sigs.x_ladon || '--';
      document.getElementById('sigStub').innerText = sigs.x_ss_stub || '--';
      document.getElementById('sigTrace').innerText = sigs.x_tt_trace_id || '--';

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
      document.getElementById('tabUrl').innerText = data.request ? data.request.url : '--';
      document.getElementById('tabRaw').innerText = JSON.stringify(resJson, null, 2);
    }

    // 页面初次载入
    window.onload = loadDeviceInfo;
  </script>
</body>
</html>
"""


class AndroidTestServerHandler(BaseHTTPRequestHandler):
    """Threading HTTP request handler for Android live testing and ngrok support."""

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
        if parsed.path in ("/", "/index.html"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self._set_cors()
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode("utf-8"))
        elif parsed.path == "/api/device_info":
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self._set_cors()
            self.end_headers()
            rec = client.dispatcher.device_record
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

        if parsed.path == "/api/switch_device":
            model = req_data.get("model", "huawei_mate60")
            client.switch_device(model)
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self._set_cors()
            self.end_headers()
            self.wfile.write(json.dumps(client.dispatcher.device_record, ensure_ascii=False).encode("utf-8"))

        elif parsed.path == "/api/register_device":
            model = req_data.get("model", "huawei_mate60")
            rec = client.register_device(model_name=model)
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self._set_cors()
            self.end_headers()
            self.wfile.write(json.dumps(client.dispatcher.device_record, ensure_ascii=False).encode("utf-8"))

        elif parsed.path == "/api/reset_device":
            fallback = client.dispatcher.registrar.get_verified_fallback()
            client.dispatcher.device_record = fallback
            client.dispatcher.registrar.save_device("default", fallback)
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self._set_cors()
            self.end_headers()
            self.wfile.write(json.dumps(client.dispatcher.device_record, ensure_ascii=False).encode("utf-8"))

        elif parsed.path == "/api/test_aweme":
            aweme_id = str(req_data.get("aweme_id", "7512447087637417251")).strip()
            model = req_data.get("model")
            if model and model != client.dispatcher.device_name:
                client.switch_device(model)

            endpoint = "https://aweme.snssdk.com/aweme/v1/aweme/detail/"
            params = {"aweme_id": aweme_id}

            # 1. Measure Signature Timing
            t0 = time.perf_counter()
            prep = client.dispatcher.prepare_request(method="GET", url=endpoint, params=params)
            t1 = time.perf_counter()

            # 2. Measure Network Timing
            resp = client.dispatcher.session.get(
                prep["signed_url"],
                headers=prep["headers"],
                timeout=client.dispatcher.timeout
            )
            t2 = time.perf_counter()

            sig_ms = round((t1 - t0) * 1000, 2)
            net_ms = round((t2 - t1) * 1000, 2)
            total_ms = round((t2 - t0) * 1000, 2)

            try:
                res_data = resp.json()
            except Exception:
                res_data = {"raw_text": resp.text[:500]}

            # Format Seven-God signatures
            sigs_obj = prep.get("signatures")
            if sigs_obj:
                sigs_dict = asdict(sigs_obj)
            else:
                sigs_dict = {}

            result = {
                "timing": {
                    "signature_ms": sig_ms,
                    "network_ms": net_ms,
                    "total_ms": total_ms
                },
                "device": client.dispatcher.device_record,
                "signatures": sigs_dict,
                "request": {
                    "url": prep["signed_url"],
                    "headers": prep["headers"],
                    "params": params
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


def run_android_server(port: int = 8889):
    server_address = ("0.0.0.0", port)
    httpd = ThreadingHTTPServer(server_address, AndroidTestServerHandler)
    print("=" * 86)
    print(f"  [+] 字节跳动 / 抖音 Android v40.5.0 七神签名测试服务器已启动")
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
    parser = argparse.ArgumentParser(description="Run Android Douyin Live Test Server")
    parser.add_argument("--port", type=int, default=8889, help="Listening port (default: 8889)")
    args = parser.parse_args()
    run_android_server(port=args.port)
