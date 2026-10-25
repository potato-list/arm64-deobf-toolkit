# 像素风机甲对战小游戏 - 技术架构文档

## 1. 技术选型

- **渲染引擎**: HTML5 Canvas 2D Context
- **游戏框架**: 原生JavaScript (无外部依赖)
- **字体**: 位图字体渲染 + Google Fonts (Press Start 2P)
- **分辨率**: 800x600 像素
- **目标帧率**: 60 FPS

## 2. 架构设计

```
┌─────────────────────────────────────┐
│           Game Manager              │
│  - 游戏状态管理                      │
│  - 主循环控制                        │
│  - 场景切换                         │
└─────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────┐
│         Input Handler               │
│  - 键盘事件监听                      │
│  - 玩家输入映射                      │
└─────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────┐
│         Game Objects                │
│  ┌─────────┐  ┌─────────┐          │
│  │ Player1 │  │ Player2 │          │
│  │  机甲1   │  │  机甲2   │          │
│  └─────────┘  └─────────┘          │
│  ┌─────────┐  ┌─────────┐          │
│  │ Effect  │  │  UI     │          │
│  │ 特效    │  │ 界面    │          │
│  └─────────┘  └─────────┘          │
└─────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────┐
│         Renderer                    │
│  - Canvas绘制                       │
│  - 像素艺术渲染                      │
│  - 动画帧播放                        │
└─────────────────────────────────────┘
```

## 3. 核心模块

### 3.1 游戏状态机
```javascript
STATES: {
  MENU: 'menu',           // 主菜单
  PLAYING: 'playing',     // 战斗中
  PAUSED: 'paused',       // 暂停
  GAME_OVER: 'game_over'  // 游戏结束
}
```

### 3.2 角色状态
```javascript
PLAYER_STATES: {
  IDLE: 'idle',           // 待机
  WALKING: 'walking',     // 移动
  JUMPING: 'jumping',     // 跳跃
  ATTACKING: 'attacking', // 攻击
  DEFENDING: 'defending', // 防御
  HURT: 'hurt',           // 受伤
  VICTORY: 'victory',     // 胜利
  DEFEATED: 'defeated'    // 失败
}
```

### 3.3 物理系统
- 重力加速度: 0.5 px/frame²
- 跳跃初速度: -12 px/frame
- 移动速度: 5 px/frame
- 地面高度: 480px

### 3.4 碰撞检测
- AABB矩形碰撞检测
- 攻击判定框
- 防御判定框

## 4. 文件结构

```
index.html      - 单文件完整游戏
├── 样式表       - 内联CSS (像素风格)
├── 游戏逻辑     - 内联JavaScript
│   ├── 游戏引擎
│   ├── 角色类
│   ├── 特效类
│   └── UI类
└── Canvas渲染   - 像素画绘制
```

## 5. 渲染策略

### 5.1 像素化渲染
```javascript
ctx.imageSmoothingEnabled = false;  // 禁用抗锯齿
ctx.mozImageSmoothingEnabled = false;
ctx.webkitImageSmoothingEnabled = false;
ctx.msImageSmoothingEnabled = false;
```

### 5.2 层次渲染顺序
1. 背景层 (静态/动态)
2. 平台层
3. 角色层
4. 特效层
5. UI层
6. 扫描线效果层

## 6. 性能优化

- 使用 requestAnimationFrame
- 对象池复用
- 脏矩形渲染 (可选)
- 离屏Canvas预渲染

## 7. 基础素材方案

### 7.1 角色素材 (Canvas程序化生成)
- 机甲方块造型 (使用几何图形绘制)
- 不同颜色区分阵营
- 简单但辨识度高的轮廓

### 7.2 背景素材
- 渐变背景 + 网格线
- 工业风格装饰元素
- 动态烟雾/蒸汽效果

### 7.3 UI素材
- 像素风格血量条
- 能量条
- 按钮和提示文字

### 7.4 音效方案
- Web Audio API生成基础音效
- 程序化生成8-bit风格声音
