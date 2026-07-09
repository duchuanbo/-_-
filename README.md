# K1 实验室智能助手 — 主动感知边缘具身智能副驾系统

> 2026 全国大学生嵌入式芯片与系统设计竞赛 · 进迭时空赛题二（边缘AI应用）

基于进迭时空 K1 MUSE Pi Pro（RISC-V 8核 AI CPU），面向实验室工位巡检与操作辅助场景，实现"感知输入→本地推理→执行输出"完整端侧闭环的具身智能系统。

## 系统特色

- **端侧完整推理**：YOLOv8n 视觉检测 + Qwen2.5-0.5B 大模型 + SenseVoice/MatchTTS 语音，全部本地运行
- **安全审批门控**：Proposal → plan_hash + nonce → 人工确认 → Commit，物理操作不可绕过
- **确定性优先**：高频指令 0ms 正则匹配，LLM 承担开放域对话，兼顾实时性与智能
- **多模态具身输出**：LCD 显示 + TTS 播报 + LED 指示 + STM32 舵机 + 差速底盘
- **六场景全覆盖**：人脸打招呼、导航工位、任务拆解、巡检、跟随、舱门控制

## 硬件拓扑

```
K1 MUSE Pi Pro (Bianbu OS + ROS2 Humble)
├── USB Camera (Logitech C930c, 848×480)
├── USB Mic + Speaker (ES8326 + espeak-ng TTS)
├── LCD 800×480 (MIPI DSI)
├── LED×3 (GPIO 绿/黄/红)
├── STM32F405RGT6 (UART ttyS2, 115200 8N1)
│   ├── 差速电机×2 + 编码器 1560PPR
│   └── 舵机 (储物仓舱门)
└── 激光雷达 (USB LDS)
```

## 软件架构

```
Layer 6  度量层    → 实时指标采集 (FPS/TTFT/Token/s/CPU/内存)
Layer 5  具身层    → LCD/TTS/LED/舵机/底盘
Layer 4  决策层    → Agent API :18080 (session_loop + proposal_store)
Layer 3  桥接层    → Gateway :18081 (STM32/Camera/TTS/RAG)
Layer 2  推理层    → Ollama + OpenCV + espeak-ng + RAG
Layer 1  通信层    → ROS2 Humble DDS + FastAPI HTTP
```

## 目录结构

```
k1-lab-assistant/
├── README.md
├── .gitignore
├── lab_agent/                     # ROS2 核心包
│   ├── package.xml / setup.py     # 包元数据 + 入口点
│   ├── pytest.ini                 # 测试配置
│   ├── lab_agent/
│   │   ├── agent_api.py           # 对话/审批 API 服务 :18080
│   │   ├── ros_gateway.py         # 硬件控制网关 :18081
│   │   ├── session_loop.py        # LLM 工具调用 + 确定性匹配
│   │   ├── stm32_driver.py        # UART 二进制协议驱动
│   │   ├── llm_client.py          # Ollama API 封装
│   │   ├── tool_manifest.py       # 11 工具定义 + 审批矩阵
│   │   ├── proposal_store.py      # SQLite 审批门控
│   │   ├── models.py              # ToolKind / ToolSpec
│   │   ├── gateway_client.py      # Agent↔Gateway HTTP 桥接
│   │   ├── camera_node.py         # ROS2 摄像头节点
│   │   ├── yolo_node.py           # ROS2 视觉检测节点
│   │   ├── face_node.py           # ROS2 人脸识别节点
│   │   ├── follow_node.py         # ROS2 跟随控制节点
│   │   ├── servo_node.py          # ROS2 舵机节点
│   │   └── greet_node.py          # ROS2 主动问候节点
│   ├── launch/lab_agent.launch.py # ROS2 启动文件
│   ├── web/
│   │   ├── index.html             # Web 操作界面
│   │   └── assets/map_310_block.png
│   └── test/                      # 31 项 pytest 测试
│       ├── test_models.py
│       ├── test_llm_client.py
│       ├── test_session_loop.py
│       └── test_gateway.py
├── scripts/k1_start.sh            # 一键启动脚本
├── knowledge/                     # 本地 SOP 知识库
│   ├── sop_离心机.md
│   └── sop_安全守则.md
└── competition/                   # 竞赛文档
    └── technical_document_final.md
```

## 快速启动

```bash
# K1 上启动所有服务
bash scripts/k1_start.sh

# 运行测试 (31项)
cd lab_agent && python3 -m pytest test/ -v

# 浏览器打开 Web UI
http://<K1_IP>:8000/index.html
```

## 核心指标

| 指标 | 数值 | 环境 |
|------|------|------|
| YOLOv8n FPS | ≥15 | K1 CPU |
| LLM TTFT | 1.46s | Qwen2.5-0.5B q4_0 |
| LLM Token/s | 9.98 | Qwen2.5-0.5B q4_0 |
| 确定性指令 | <1ms | 正则匹配 |
| 内存占用 | ~2.1GB | 含 Ollama |
| 测试覆盖 | 31/31 | pytest |

## 许可

Apache-2.0
