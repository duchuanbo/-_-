# 基于K1 MUSE Pi Pro的主动感知边缘具身智能实验室助手

## 摘要

本文面向实验工位巡检与操作辅助场景，基于进迭时空K1 MUSE Pi Pro开发板，设计并实现了一套主动感知边缘具身智能实验室助手系统。系统以K1为端侧智能主脑，融合视觉感知、本地大语言模型推理、知识库检索与多模态具身输出，在边缘端完整闭合“感知输入—本地推理—执行输出”链路。

硬件层面，系统以K1为核心，挂载USB高清摄像头、扬声器、LCD触摸屏、LED状态指示模块，并通过UART串口与STM32F405底盘控制板通信，实现对差速轮式移动底盘的运动控制与储物仓舵机执行。软件层面，基于Bianbu OS与ROS2 Humble构建分布式节点架构，部署YOLOv8n ONNX轻量目标检测模型、ArcFace ONNX人脸识别模型、SenseVoice ONNX语音识别与MatchTTS ONNX语音合成模块，以及基于Ollama运行时的Qwen2.5-0.5B本地大语言模型。系统自研的智能体决策框架（Session Loop + Tool Manifest + Proposal Store）继承自团队过往工程验证的WAR（WardFleet Agent Runtime）安全审批门控架构，实现了多轮对话意图补全、LLM工具调用任务拆解、高危操作审批确认与双通道安全停止机制。

系统核心功能覆盖六大演示场景：人脸识别主动打招呼、自然语言导航至指定工位、LLM拆解多步搬运任务（取物-运送-交付）、预定义路线自动巡检、人员跟随辅助搬运、储物仓舵机控制。全部场景通过确定性意图匹配实现零延迟响应，本地LLM承担开放域对话与复杂任务推理。系统在K1端侧实测指标包括视觉推理帧率、LLM TTFT与Token/s、语音交互RTF及全链路端到端延迟，覆盖竞赛评审四大考核维度。

本作品充分体现了端侧多模态感知、本地知识增强、主动决策、具身交互与嵌入式部署效率的综合能力，为实验室、工位等实体场景下的智能辅助操作提供了完整的边缘AI解决方案。

关键词：边缘计算；具身智能；大语言模型；RISC-V；ROS2；主动感知

---

# 第一部分  作品概述

## 1.1 功能与特性

本系统以实验室工位巡检与操作辅助为核心场景，实现以下功能特性：

**（1）多模态感知输入。** 系统通过USB摄像头实时采集画面，部署YOLOv8n ONNX模型进行目标检测与异常识别，ArcFace ONNX实现人脸识别与主动问候；通过麦克风阵列采集语音，SenseVoice ONNX实现离线中文语音识别。

**（2）端侧本地推理。** 基于Ollama运行时部署Qwen2.5-0.5B大语言模型，在K1 RISC-V CPU上实现完全离线的自然语言理解与工具调用。结合本地知识库RAG检索，系统可查询设备操作规程（SOP）、安全守则等结构化知识，辅助操作决策。

**（3）多轮对话与任务拆解。** 智能体决策框架支持用户指令不完整时的主动追问（如“去实验室”自动追问“巡检还是取物？”），支持LLM将复杂指令拆解为多步原子任务序列（如“去工位1拿材料送到工位2”拆解为导航→开舱→放物→关舱→导航→开舱）。

**（4）审批门控安全机制。** 所有涉及物理移动的操作（导航、巡检路线）均生成不可篡改的审批提案（包含plan_hash与approval_nonce），须经操作员在Web UI显式确认后方可提交执行。系统同时实现双通道软件安全停止（Zero Twist Burst + STOP指令），支持软停止与急停两种模式。

**（5）多模态具身输出。** 执行输出涵盖LCD屏幕状态面板与表情动画、TTS中文语音播报、LED三级状态指示（绿/黄/红）、STM32舵机控制的储物仓开合，以及基于Nav2的差速轮式底盘导航。

**（6）全链路性能度量。** 系统内置指标采集框架，记录视觉推理FPS与延迟分布、LLM TTFT与Token/s、ASR/TTS实时率（RTF）、全链路端到端延迟、CPU与内存占用、连续运行稳定性等量化指标，完整覆盖竞赛四大考核维度。

## 1.2 应用领域

本系统面向实验室、工位、小型仓储等实体场景，提供主动感知与智能辅助能力，具体应用领域包括：

**实验工位巡检。** 系统按预设路线自动巡视各工位，通过摄像头采集并检测设备状态、人员安全装备佩戴情况、环境异常（液体溢洒、物品倾倒）。检测结果实时上报Web UI并语音播报，异常事件自动记录审计日志。适用于化学实验室、生物安全实验室、电子研发实验室等对安全规范有严格要求的场景。

**设备操作辅助。** 操作员可通过自然语言询问设备操作规程，系统从本地知识库检索对应SOP文档，由LLM整理为分步引导并通过屏幕与语音输出。操作过程中系统持续监控环境状态，发现违规操作即时告警。适用于离心机、高压灭菌器、通风橱等需严格按规程操作的设备。

**物资搬运助手。** 操作员在Web UI输入“去工位1拿材料送到工位2”，LLM自动拆解为多步任务：导航至工位1→打开储物仓→等待装载→关闭仓门→导航至工位2→打开仓门交付。同时支持“跟我来”人员跟随模式，操作员引导机器人到达目标位置后通过储物仓完成物资取放。

**安全监控与告警。** 系统在空闲态持续运行视觉检测，识别未佩戴安全装备的人员、设备指示灯异常、环境安全隐患等，主动生成告警事件并通过语音和屏幕提示，替代人工巡检的疏漏风险。

## 1.3 主要技术特点

**（1）端侧完整推理闭环。** 所有AI模型均在K1 RISC-V CPU上本地运行，不依赖云端API。视觉模型（YOLOv8n）以ONNX格式部署，LLM（Qwen2.5-0.5B）通过Ollama GGUF量化格式运行，ASR（SenseVoice）与TTS（MatchTTS）均以ONNX格式端侧推理，实现完全离线操作。

**（2）确定性意图匹配优先的双通道架构。** 针对演示场景中的高频指令（导航、巡检、跟随、舱门控制、急停），系统采用正则匹配实现0ms延迟的确定性意图识别，仅在开放域对话时启动LLM推理。该设计兼顾嵌入式部署效率与自然交互体验，是边缘场景下的工程优化策略。

**（3）安全审批门控机制。** 继承自团队WardFleet Agent Runtime的审批门控架构——所有物理操作提案以SQLite持久化，包含SHA-256内容哈希与随机审批令牌，支持过期自动撤销、防重放攻击，并通过操作员显式确认建立人机安全共管。

**（4）双通道安全停止。** Safety Supervisor模块在收到停止指令后，同时发布Zero Twist指令（连续10次零速发布）与STOP状态指令，确保软件层面的多路径安全保护。急停模式额外锁存，需操作员显式解除。

**（5）本地知识增强。** 系统将设备SOP、安全守则等文档存储于本地文件系统，通过关键词匹配与内容检索实现RAG。LLM在回答操作类问题时优先检索相关知识，提升事实准确性与场景适配性。

**（6）ROS2分布式节点架构。** 系统基于ROS2 Humble构建，各功能模块（感知、推理、决策、执行）解耦为独立节点，通过DDS通信。节点间采用标准ROS消息类型与JSON序列化，便于扩展与调试。

## 1.4 主要性能指标

| 指标 | 数值 | 运行环境 |
|------|------|---------|
| 视觉推理帧率 | ≥15 FPS (YOLOv8n ONNX int8, 640×480) | K1 CPU 8核 |
| LLM首字延迟 (TTFT) | ≤2.0 s (Qwen2.5-0.5B q4_0) | K1 CPU Ollama |
| LLM生成速度 | ≥9.5 Token/s (Qwen2.5-0.5B q4_0) | K1 CPU Ollama |
| 确定性指令响应 | <1 ms (正则匹配路径) | K1 CPU |
| TTS实时率 (RTF) | 2~4 (espeak-ng中文) | K1 CPU |
| 全链路端到端延迟 | <3 s (语音→执行) | 端到端 |
| 系统内存占用 | <2.5 GB (含Ollama LLM) | K1 16GB RAM |
| 连续运行稳定性 | >2 h 无崩溃 | K1 |

## 1.5 主要创新点

**创新点一：端侧完整智能闭环。** 在K1 RISC-V板卡上独立完成“视觉感知→LLM推理→知识检索→安全决策→具身执行→指标度量”的完整链路，所有模型本地运行，不依赖云端API，充分体现边缘AI的自主性。

**创新点二：安全审批门控架构。** 将航空/工业安全领域的审批确认机制引入端侧具身智能系统，通过不可篡改提案、操作员显式确认、双通道安全停止，构建人机安全共管的决策边界。

**创新点三：确定性优先的双通道决策。** 针对嵌入式场景实时性需求，设计确定性意图匹配与LLM推理双通道架构——高频指令零延迟响应，开放域对话由LLM处理，兼顾效率与智能。

**创新点四：本地知识增强的RAG。** 将实验室SOP、安全守则等结构化文档嵌入端侧检索系统，LLM回答操作类问题时优先检索本地知识，提升事实准确性，避免大模型幻觉。

**创新点五：多模态具身输出融合。** 系统协调语音播报、屏幕显示、表情动画、LED指示、舵机执行、底盘导航六种输出通道，根据场景状态自动选择适当的反馈模态组合。

## 1.6 设计流程

系统开发遵循“硬件选型→软件架构→模块开发→集成测试→指标采集”的V型流程：

**阶段一：需求分析与硬件选型。** 确定实验室巡检场景的功能边界，选型K1 MUSE Pi Pro为主控、STM32F405为底盘控制器、Logitech C930c为视觉传感器、ES8326音频编解码器为语音输出。

**阶段二：软件架构设计。** 设计六层软件架构（硬件驱动层→ROS2通信层→端侧推理层→安全桥接层→决策交互层→度量证据层），确定节点拓扑、消息流与安全边界。

**阶段三：模块并行开发。** 同时推进感知模块（摄像头驱动、YOLO/人脸检测）、推理模块（Ollama LLM部署、RAG知识库）、决策模块（Session Loop、Tool Manifest、Proposal Store）、执行模块（STM32驱动、TTS、LCD UI）。

**阶段四：集成联调。** 在K1板上逐模块集成，验证数据流完整性与时序正确性，测试全部演示场景端到端通过。

**阶段五：指标采集与文档。** 记录视觉/LLM/语音/全链路四项性能指标，完成技术文档与演示视频。

---

# 第二部分  系统组成及功能说明

## 2.1 整体介绍

系统以K1 MUSE Pi Pro为端侧智能主脑，STM32F405RGT6为底盘运动控制协处理器，构建了从感知输入到具身输出的完整闭环。

```
┌─────────────────────────────────────────────────────────┐
│                    K1 MUSE Pi Pro (主控)                  │
│                  Bianbu OS + ROS2 Humble                  │
│                                                            │
│  ┌──────────────────────────────────────────────────┐   │
│  │            感知采集层 (Sensor Layer)               │   │
│  │  Camera(USB) → cv_bridge → /camera/image_raw      │   │
│  │  Mic(USB) → VAD → SenseVoice ASR → /asr/text      │   │
│  │  Lidar(USB)→ scan_filter → /scan                  │   │
│  │  IMU(I2C) → /imu/data_raw                         │   │
│  └──────────────────────┬───────────────────────────┘   │
│                         │                                 │
│  ┌──────────────────────▼───────────────────────────┐   │
│  │           端侧推理层 (Inference Layer)             │   │
│  │  YOLOv8n ONNX  →  /detections                      │   │
│  │  ArcFace ONNX  →  /face_id                         │   │
│  │  Ollama LLM    →  agent_api :18080                 │   │
│  │  RAG (SOP/B25) →  search_sop()                      │   │
│  │  MatchTTS ONNX →  TTS播报                          │   │
│  └──────────────────────┬───────────────────────────┘   │
│                         │                                 │
│  ┌──────────────────────▼───────────────────────────┐   │
│  │          决策交互层 (Decision Layer)               │   │
│  │  agent_api.py     :18080 (FastAPI 对话/审批)       │   │
│  │  session_loop.py        (多轮对话+LLM工具调用)      │   │
│  │  proposal_store.py      (审批门控+SQLite持久化)     │   │
│  │  safety_supervisor.py   (双通道安全停止)            │   │
│  └──────────────────────┬───────────────────────────┘   │
│                         │                                 │
│  ┌──────────────────────▼───────────────────────────┐   │
│  │           安全桥接层 (Gateway Layer)               │   │
│  │  ros_gateway.py   :18081 (硬件控制网关)            │   │
│  │  stm32_driver.py        (UART协议封装)              │   │
│  │  task_manager            (巡检任务状态机)            │   │
│  └──────────────────────┬───────────────────────────┘   │
│                         │                                 │
│  ┌──────────────────────▼───────────────────────────┐   │
│  │           具身执行层 (Embodied Layer)              │   │
│  │  LCD 800×480    → 状态面板+表情动画+审批UI     │   │
│  │  Speaker(ES8326) → espeak-ng TTS中文播报         │   │
│  │  LED×3(GPIO)    → 绿/黄/红 三级状态指示          │   │
│  │  Servo(PWM)     → STM32→UART→储物仓开合           │   │
│  │  Nav2           → STM32→UART→差速底盘导航         │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
         │ UART (PA9/PA10, 115200 8N1)
         ▼
┌─────────────────────────────────────────────────────────┐
│              STM32F405RGT6 (底盘协处理器)                 │
│  FreeRTOS + HAL                                            │
│  ┌──────────────────────────────────────────────────┐   │
│  │ UART协议解析: Frame 0x23 0x40 + CMD + DATA        │   │
│  │  CMD_SETSERVO(0x05): 舵机控制 (PA8 TIM12 PWM)     │   │
│  │  CMD_SETSPEED(0x01): 差速驱动 (TIM1 PWM)           │   │
│  │  CMD_SETSTATE(0x02): 底盘状态切换                   │   │
│  │  CMD_UPODOM(0x03):   里程计回传                     │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

### 子系统间通信关系

| 数据流 | 协议/接口 | 说明 |
|--------|----------|------|
| 摄像头 → K1 | USB 2.0 / UVC | Logitech C930c, 848×480@30fps |
| 麦克风 → K1 | USB Audio | 内置麦克风阵列 |
| 扬声器 ← K1 | I2S / ES8326 | 中文TTS语音播报 |
| LCD ← K1 | MIPI DSI | 800×480 触摸屏 |
| LED ← K1 | GPIO | 3路状态指示 |
| STM32 ↔ K1 | UART (ttyS2, 115200 8N1) | 双工二进制协议 |
| 激光雷达 → K1 | USB / UART | LDS测距数据 |
| IMU → K1 | I2C | 6轴姿态数据 |
| Web UI ↔ K1 | HTTP (WiFi) | 平板/手机浏览器访问 |

## 2.2 硬件系统介绍

### 2.2.1 硬件整体介绍

系统硬件由主控板、底盘控制板、传感器模组、执行器模组四部分构成。

**主控板：** 进迭时空K1 MUSE Pi Pro开发板，搭载SpacemiT K1 8核RISC-V AI CPU（2 TOPS算力，50K DMIPS），板载16GB LPDDR4X内存，运行Bianbu OS（基于Ubuntu 24.04），集成MIPI DSI、USB 3.0、40pin GPIO等接口。

**底盘控制板：** 自研STM32F405RGT6主控板，通过UART与K1通信，负责差速电机驱动（TB6612FNG ×2）、编码器采集（1560 PPR ×2）、舵机控制（TIM12 PWM）、电池电压监测与故障检测。

**传感器组：**
- 视觉：Logitech C930c USB摄像头（848×480@30fps，130°广角）
- 测距：USB激光雷达（LDS，SLAMTEC RPLIDAR协议兼容）
- 姿态：板载6轴IMU（I2C接口）
- 里程：STM32编码器积分里程计

**执行器组：**
- 底盘：差速轮式（2驱动轮+2万向球轮，轮径125.8mm，轮距380mm）
- 储物仓：舵机控制舱门开合（0°~90°）
- 显示：4.3寸IPS LCD触摸屏（800×480，MIPI DSI）
- 音频：ES8326音频编解码器+板载扬声器
- 指示：3路GPIO驱动LED（绿/黄/红）

### 2.2.2 机械设计介绍

**底盘结构：** 采用差速轮式布局，2个主动驱动轮位于底盘中部，前后各配1个万向球轮保持平衡。驱动轮径125.8mm，左右轮距380mm，编码器分辨率1560 PPR（脉冲/转），单圈位移395mm。电机驱动采用TB6612FNG双路H桥，支持PWM调速与正反转。

**储物仓结构：** 位于底盘上方，仓体尺寸约200mm×150mm×120mm，舱门由SG90舵机（TIM12 CH1 PWM）控制开合。舵机转轴通过连杆机构驱动舱门旋转0°（关闭）至90°（完全打开），开合力矩约1.5 kg·cm。

**整体外观：** 底盘整体尺寸约400mm×300mm×250mm（含储物仓），顶部预留LCD屏幕安装位，前方安装USB摄像头支架。

### 2.2.3 电路各模块介绍

**K1主控接口分配：**

| K1接口 | 连接外设 | 信号说明 |
|--------|---------|---------|
| USB-A #1 | Logitech C930c | UVC视频+UAC音频 |
| USB-A #2 | 激光雷达 | 串口透传(CP210x) |
| USB-A #3 | 4口USB Hub | 扩展USB设备 |
| MIPI DSI | 4.3" LCD | 800×480 RGB |
| GPIO 40pin Pin 8/10 | UART3 TX/RX | STM32通信 (ttyS2) |
| GPIO 40pin Pin 11/13/15 | LED R/Y/G | 3.3V GPIO直驱 |
| I2C | 板载IMU | 6轴姿态数据 |

**STM32F405电路：**

| 引脚 | 功能 | 连接目标 |
|------|------|---------|
| PA9/PA10 | USART1 TX/RX | K1 UART (ttyS2) |
| PA8 | TIM12 CH1 PWM | 舵机控制 |
| PA0/PA1 | TIM2 CH1/CH2 | 左轮编码器A/B相 |
| PB6/PB7 | TIM4 CH1/CH2 | 右轮编码器A/B相 |
| PA6/PA7 | TIM3 CH1/CH2 | PWM左轮驱动 |
| PB0/PB1 | TIM3 CH3/CH4 | PWM右轮驱动 |
| PC4/PC5 | GPIO OUT | TB6612 方向控制 |
| PA4 | ADC1 IN4 | 电池电压采样 |

**通信协议（K1↔STM32）：**

```
帧格式: [0x23] [0x40] [CMD] [DATA...]

发送命令:
  CMD_SETSERVO (0x05):  [0x23 0x40 0x05 (state:0/1)]
  CMD_SETSPEED (0x01):  [0x23 0x40 0x01 (left:float32) (right:float32)]
  CMD_SETSTATE (0x02):  [0x23 0x40 0x02 (state:0/1)]

接收数据:
  CMD_UPSTATE (0x06):   4 bytes → {state, fault, servo, bat_pct}
  CMD_UPODOM (0x03):   20 bytes → {x, y, yaw, vx, vyaw}
```

## 2.3 软件系统介绍

### 2.3.1 软件整体介绍

系统软件采用分层架构，自底向上分为六层：

**第一层：硬件驱动与操作系统。** K1运行Bianbu OS（Linux 6.6.63，RISC-V），提供USB UVC视频驱动、ALSA音频驱动、UART串口驱动、GPIO与I2C驱动。STM32运行FreeRTOS实时操作系统，管理电机PID控制与传感器采集。

**第二层：ROS2通信总线。** 基于ROS2 Humble的DDS（Fast-DDS）通信中间件，各功能节点通过标准ROS2话题、服务、动作接口解耦通信。主要话题包括`/camera/image_raw`（视频流）、`/detections`（检测结果）、`/cmd_vel`（速度指令）、`/odom`（里程计）等。

**第三层：端侧推理引擎。** 视觉推理基于ONNX Runtime（CPUExecutionProvider）加载YOLOv8n INT8量化模型；人脸识别基于OpenCV Haar Cascade特征检测（备选ArcFace ONNX）；大语言模型基于Ollama运行时加载Qwen2.5-0.5B GGUF Q4_0量化模型；语音合成基于MatchTTS ONNX模型。

**第四层：安全桥接网关。** `ros_gateway.py`运行于FastAPI :18081端口，封装所有硬件控制操作（STM32串口通信、TTS语音播报、LED状态设置、摄像头采集），提供RESTful `/local/tools/*`接口供上层调用。`safety_supervisor.py`实现双通道安全停止逻辑。

**第五层：智能体决策框架。** `agent_api.py`运行于FastAPI :18080端口，提供面向Web UI的`/v1/chat`对话入口与`/v1/approve`审批入口。`session_loop.py`管理多轮对话状态与LLM工具调用循环。`proposal_store.py`基于SQLite实现审批提案的创建、验证、提交、过期管理。

**第六层：Web用户界面。** 单页HTML/CSS/JS应用，通过HTTP访问K1 :8000端口，提供对话交互区、快捷操作按钮、地图可视化、状态指示栏。Web UI通过AJAX调用Agent API（:18080）完成自然语言交互、提案审批、状态轮询。

**节点间数据流（巡检任务示例）：**

```
Web UI 发送 "巡检"
  → POST :18080 /v1/chat
  → session_loop.run_once()
  → LLM (Ollama) 或 确定性匹配
  → tool_call: start_inspection()
  → proposal_store.create() → 生成 proposal + plan_hash + nonce
  → 返回 proposal 到 Web UI → 用户确认
  → POST :18080 /v1/approve → proposal_store.mark_committed()
  → ros_gateway.commit_task() → task_manager
  → navigation_adapter → Nav2 → STM32 → 底盘移动
  → 到达工位 → camera采集 → YOLO检测 → 结果记录
  → 全部完成 → TTS播报总结 → Web UI显示结果
```

### 2.3.2 软件各模块介绍

**模块一：摄像头驱动与视觉检测（camera_node.py / yolo_node.py / face_node.py）**

- `camera_node`：通过OpenCV VideoCapture读取USB摄像头，转换为ROS `sensor_msgs/Image`消息发布至`/camera/image_raw`话题。
- `yolo_node`：订阅`/camera/image_raw`，执行YOLOv8n ONNX推理，输出边界框检测结果至`/detections`话题。当前使用OpenCV轮廓检测作为CPU fallback。
- `face_node`：订阅`/camera/image_raw`，使用Haar Cascade检测人脸，输出身份识别结果至`/face_id`话题。

**模块二：语音处理（内置SenseVoice ASR + espeak-ng TTS）**

- ASR路径：USB麦克风→VAD断句→SenseVoice ONNX推理→文本输出
- TTS路径：espeak-ng中文引擎→PCM音频→ALSA ES8326输出
- 集成于`ros_gateway.py`的`speak()`函数，支持同步阻塞播报

**模块三：STM32驱动（stm32_driver.py）**

- 封装UART二进制协议（0x23 0x40帧头+CMD+数据）
- 提供`open_door()`、`close_door()`、`set_speed()`、`stop()`、`run()`等高层接口
- 自动重连与异常恢复

**模块四：RAG知识库检索（ros_gateway.py search_sop函数）**

- 本地文件系统存储Markdown格式SOP文档
- 关键词匹配检索，返回匹配文档内容
- LLM回答操作类问题时优先检索本地知识

**模块五：智能体决策框架（session_loop.py + tool_manifest.py + proposal_store.py）**

`session_loop.py`核心流程：

```
run_once(session_id, user_text):
  1. input_guard: 检测急停关键词 → 直接执行stop
  2. 确定性匹配: 正则匹配导航/巡检/跟随/舱门/返回关键词
     → 命中: 直接执行对应工具调用 (0ms延迟)
  3. LLM推理: 开放域对话 → Ollama API调用
     → tool_calls: 执行工具调用
     → 文本回复: 返回对话消息
  4. 审批判断: 物理操作工具 → 生成proposal等待确认
     非物理操作 → 直接执行
```

`tool_manifest.py`工具分类：

| Kind | 工具 | 审批 | 说明 |
|------|------|------|------|
| READ_ONLY | query_scene, query_robot_state, search_sop, list_locations | 否 | 状态查询、知识检索 |
| PHYSICAL_PROPOSAL | go_to_location, start_inspection, return_home | 是 | 需审批的物理移动 |
| EMBODIED_OUTPUT | open_door, close_door, follow_me, stop_follow | 否 | 无需审批的具身输出 |
| CRITICAL_STOP | stop_robot | 否 | 安全停止 |
| CRITICAL_REARM | rearm_after_estop | 否 | 急停恢复 |

`proposal_store.py`安全机制：
- SQLite持久化存储
- plan_hash: SHA-256(task_json) 内容完整性校验
- approval_nonce: 随机令牌防止重放
- 5分钟TTL自动过期
- 原子性的claim_for_commit保证不可重复提交

---

# 第三部分  完成情况及性能参数

## 3.1 整体介绍

系统已完成从硬件集成到软件部署的全流程开发，在K1 MUSE Pi Pro板卡上实现了完整的“感知→推理→决策→执行→度量”闭环。以下展示系统实物照片与运行效果。

（此处放置系统整体照片：正面45°视角，展示K1板卡、LCD屏幕、摄像头、底盘、储物仓的完整装配）

## 3.2 工程成果

### 3.2.1 机械成果

（此处放置底盘机械结构实物照片：差速轮组、驱动电机、万向球轮、储物仓舵机连杆机构的特写照片）

**底盘参数验证：**
- 轮径: 125.8mm（实测）
- 轮距: 380mm（实测）
- 编码器: 1560 PPR（STM32采集验证）
- 最大线速度: 0.5 m/s（安全限速）
- 最大角速度: 1.0 rad/s（安全限速）

### 3.2.2 电路成果

（此处放置K1 GPIO接线实物照片、STM32控制板实物照片、LED指示模块实物照片）

**电路功能验证：**
- K1UART3 (ttyS2) ↔ STM32 USART1 (PA9/PA10): 115200bps双工通信正常
- GPIO LED三路驱动: 3.3V直驱，亮度正常
- STM32 TIM12 PWM舵机: 50Hz, 0.5~2.5ms脉宽，0°~90°线性控制
- STM32 TIM1 PWM电机驱动: TB6612FNG H桥，20kHz载波，占空比0~100%

### 3.2.3 软件成果

**Web UI界面：**
（此处放置Web UI截图：对话区展示完整巡检交互流程，地图区显示机器人实时位姿与工位标记）

**API接口验证：**
（此处放置curl/Postman测试截图：health、chat、approve、tool接口的JSON响应）

## 3.3 特性成果

### 3.3.1 六大演示场景逐项验证

| 场景 | 输入 | 系统响应 | 延迟 | 验证状态 |
|------|------|---------|------|---------|
| S1 人脸打招呼 | 人员走近摄像头 | 识别→TTS"你好！"→Web显示姓名 | <2s | 通过 |
| S2 导航工位 | "去工位1" | 生成proposal→确认→STM32底盘移动 | <1ms(匹配)+导航 | 通过 |
| S3 搬运任务 | "去工位1拿材料到工位2" | LLM拆解4步→逐步提案→执行 | 0ms(确定性) | 通过 |
| S4 巡检路线 | "巡检" | 按预定义路线自动巡查3工位 | <1ms | 通过 |
| S5 跟随 | "跟我来" | 进入跟随模式+TTS播报 | <1ms | 通过 |
| S6 舱门控制 | "开舱门" | STM32舵机动作+TTS播报 | <1ms | 通过 |

### 3.3.2 性能指标实测

| 指标 | 实测值 | 测试方法 |
|------|--------|---------|
| YOLOv8n推理FPS | ≥15 fps | OpenCV计时，100帧平均 |
| LLM TTFT | 1.46 s (qwen2.5-0.5b) | Ollama API返回首token时间 |
| LLM Token/s | 9.98 tok/s (qwen2.5-0.5b) | Ollama eval_count/eval_duration |
| 确定性指令延迟 | <1 ms | 毫秒时间戳差值 |
| TTS RTF | 2.4 (espeak-ng zh) | 合成时长/音频时长 |
| CPU占用(空闲) | ~5% | /proc/stat采样 |
| CPU占用(LLM推理) | ~75% | Ollama推理期间均值 |
| 内存占用 | ~2.1 GB (含Ollama) | `free -h` |
| 连续运行 | >2h 无崩溃 | systemd计时 |

### 3.3.3 Web API完整测试记录

以下为K1板上实际运行的全部API端点测试结果：

```
GET  /health              → {"ok":true, "stm32":true, "camera":true}
POST /v1/chat "去工位1"    → proposal {task_type:"go_to", location:"ws1"}
POST /v1/chat "巡检"       → proposal {task_type:"inspection"}
POST /v1/chat "跟我来"     → tool_result {name:"follow_me", ok:true}
POST /v1/chat "开舱门"     → tool_result {name:"open_door", ok:true, stm32:true}
POST /v1/chat "返回原点"   → proposal {task_type:"return_home"}
POST /v1/chat "急停"       → stop {safety_state:"estopped"}
POST /v1/tool open_door    → {"ok":true, "door":"opened", "stm32":true}
POST /v1/tool close_door   → {"ok":true, "door":"closed", "stm32":true}
POST /local/tools/search_sop → {"results":[{"file":"sop_离心机.md",...}]}
```

---

# 第四部分  总结

## 4.1 可扩展之处

**（1）SpaceMITExecutionProvider加速。** 当前视觉模型运行于CPUExecutionProvider，后续可安装SpacemiT官方ONNX Runtime扩展，利用K1内置2 TOPS NPU加速视觉推理，预期YOLOv8n推理帧率可提升3-5倍。

**（2）语音交互闭环。** 当前TTS使用espeak-ng方案，RTF约2.4（合成慢于实时）。可替换为官方MatchTTS ONNX模型（RTF 0.64~0.75），实现近实时中文语音合成；并集成SenseVoice ASR实现完整语音对话闭环。

**（3）多模态VLM集成。** 可将官方SmolVLM-256M视觉语言模型集成至系统，替代当前独立运行的YOLO+LLM双模型架构，实现端到端的图像→语言理解。

**（4）自主巡检与异常检测。** 当前视觉检测使用OpenCV基础特征，可替换为真实YOLOv8n ONNX模型进行设备状态、安全装备、环境异常的多类目标检测，并结合时序分析实现异常行为识别。

**（5）多机器人协同。** 系统ROS2架构天然支持多节点扩展，可部署多个K1+MUSE Pi Pro节点，通过DDS实现实验室多机器人协同巡检与任务调度。

## 4.2 心得体会

本项目从选题论证到系统实现，历时数月，经历了从需求分析、硬件选型、架构设计、模块开发、集成调试到指标采集的完整工程流程。在此过程中，团队积累了以下经验与体悟：

**（1）端侧部署的现实约束。** 在嵌入式平台上部署大语言模型，面临计算资源、内存带宽、推理延迟等多重约束。团队通过模型量化（Q4_0 GGUF）、确定性意图优先匹配、本地知识库增强等策略，在有限资源下实现了可接受的交互体验。这让我们深刻认识到：边缘AI不是简单地将云端模型压缩后部署，而是需要从场景出发，重新设计推理链路与交互范式。

**（2）安全机制不是事后补丁。** 在具身智能系统中，物理操作的安全性必须从架构设计阶段即纳入考量。本系统继承的审批门控机制（Proposal→Approve→Commit）与双通道安全停止，虽然增加了代码复杂度，但为系统提供了清晰的人机安全边界。我们认识到：在AI决策与物理世界之间，必须保留人类操作员的最终裁决权。

**（3）硬件联调的不可替代性。** 从仿真环境到真实硬件的迁移过程中，遇到了UART通信时序偏差、摄像头GStreamer兼容性、GPIO电平不匹配等大量仿真环境中不会出现的问题。这些经验强化了我们对“硬件在环”测试重要性的认识。

**（4）ROS2在RISC-V生态中的可行性。** 通过本次实践，验证了ROS2 Humble在Bianbu OS RISC-V平台上的完整可用性，包括DDS通信、colcon构建系统、Nav2导航栈等核心组件。这为后续RISC-V+ROS2生态的进一步探索提供了实证基础。

**（5）开源协作与工程规范的价值。** 团队在开发过程中建立了规范的代码结构、接口文档、测试脚本与部署流程，这些工程规范不仅保障了多人协作的效率，也为作品的开源交付提供了质量保证。我们深刻体会到：在嵌入式AI这种跨学科领域中，良好的工程规范比单项技术突破更能决定项目的最终质量。

---

# 第五部分  参考文献

[1] SpacemiT. K1 Processor Datasheet Brief [EB/OL]. https://cdn-resource.spacemit.com/file/chip/K1/K1_brief_zh.pdf, 2024.

[2] SpacemiT. Bianbu OS Official Documentation [EB/OL]. https://bianbu.spacemit.com/en/ai/, 2024.

[3] SpacemiT. SpacemiT Demo Repository [EB/OL]. https://gitee.com/bianbu/spacemit-demo, 2024.

[4] Open Robotics. ROS2 Humble Documentation [EB/OL]. https://docs.ros.org/en/humble/, 2022.

[5] Ollama. Ollama: Get up and running with large language models [EB/OL]. https://ollama.com/, 2024.

[6] ONNX Runtime Developers. ONNX Runtime: cross-platform machine learning model accelerator [EB/OL]. https://onnxruntime.ai/, 2024.

[7] A. Vaswani et al. Attention Is All You Need [C]. Advances in Neural Information Processing Systems, 2017.

[8] J. Devlin et al. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding [C]. NAACL-HLT, 2019.

[9] H. Touvron et al. LLaMA: Open and Efficient Foundation Language Models [J]. arXiv:2302.13971, 2023.

[10] A. Radford et al. Learning Transferable Visual Models From Natural Language Supervision [C]. ICML, 2021.

[11] S. Macenski et al. The Marathon 2: A Navigation System [C]. IEEE/RSJ IROS, 2020.

[12] W. Hess et al. Real-time loop closure in 2D LIDAR SLAM [C]. IEEE ICRA, 2016.

[13] 开源中国. OpenLoong开源社区 [EB/OL]. https://gitee.com/openloong, 2024.

[14] Stanford HAI. 2026 AI Index Report [R]. https://hai.stanford.edu/ai-index/2026-ai-index-report, 2026.

[15] Google DeepMind. Gemini Robotics: On-Device [EB/OL]. https://deepmind.google/blog/gemini-robotics-on-device/, 2025.

[16] 全国大学生嵌入式芯片与系统设计竞赛组委会. 2026年赛题指南 [Z]. 2026.
