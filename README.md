# 智行泊导智能停车管理系统 V1.0

基于 YOLOv8 计算机视觉的智能停车管理与导航系统。

## 技术栈

- **桌面端**: Python 3.9 + PyQt5 + Flask + OpenCV
- **小程序端**: TypeScript + 微信小程序原生框架
- **模型**: YOLOv8 目标检测
- **算法**: Dijkstra / A* 路径规划

## 项目结构

```
src/
├── run.py                  # 主入口
├── common/                 # 公共模块 (图算法/区域解析/文件工具)
├── config/                 # 配置 (settings.py + 车位+路网JSON)
├── data/                   # 数据目录
├── desktop/                # PyQt5 管理端 GUI
│   └── widgets/            # UI 组件 (监控/统计/车位标注/路网编辑)
├── detection/              # 检测引擎 (YOLOv8/车位状态/视频读取)
├── server/                 # Flask API (推荐/导航/地图)
├── models/                 # YOLOv8 模型文件
├── tools/                  # 辅助工具 (模型训练/车位标注)
└── app/                    # 微信小程序
    └── miniprogram/
        ├── pages/          # 首页/分区/导航
        ├── components/     # 导航栏组件
        └── utils/          # API/地图渲染
```

## 快速启动

```bash
# 1. 创建虚拟环境
conda create -n parking_env python=3.9
conda activate parking_env

# 2. 安装依赖
pip install ultralytics opencv-python flask PyQt5 numpy

# 3. 准备模型和视频（放在 src/models/ 和 src/data/videos/）

# 4. 启动
cd src
python run.py
```

## API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/parking/summary` | GET | 全局统计 |
| `/api/parking/slots` | GET | 车位列表 |
| `/api/parking/regions` | GET | 区域汇总 |
| `/api/parking/map` | GET | 地图数据 |
| `/api/parking/recommend` | GET | 推荐车位 |
| `/api/parking/navigation` | GET | 路径规划 |

## 许可证

仅供学习和竞赛使用。
