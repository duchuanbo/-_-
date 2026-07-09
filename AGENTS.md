# K1 EdgeCopilot Project Rules

本项目是 2026 全国大学生嵌入式芯片与系统设计竞赛进迭时空赛题二工作区，作品方向为 `基于 K1 MUSE Pi Pro 的主动感知边缘具身智能副驾系统`。

## 工作目标

- 保持 K1 MUSE Pi Pro 是本地智能主脑，而不是普通外设控制板。
- 任何核心能力必须能解释为端侧链路：感知输入 -> 本地推理 -> 场景状态 -> 本地知识/规则 -> 技能调度 -> 具身输出 -> 指标记录。
- 禁止把云端 API 包装成核心推理能力。若使用联网资料或云端工具，只能作为开发辅助或非核心对照，并在文档中明确标注。
- 参赛差异化必须持续突出：主动感知、本地知识增强、具身反馈、K1 端侧部署指标、稳定性。

## 目录结构

- `src/k1_copilot/`：Python 核心包，放硬件无关逻辑和后续可测试业务模块。
- `apps/demo/`：演示入口，包括 dry-run 和后续实机 demo。
- `tests/`：pytest 测试。
- `competition/`：报名材料、答辩材料、评审指标、最终交付清单。
- `hardware/`：K1/MUSE Pi Pro 外设、引脚、接口、云台、摄像头、音频、屏幕和安全说明。
- `deployment/k1/`：Bianbu OS、ONNX Runtime、SpaceMITExecutionProvider、上板脚本、性能基准和稳定性记录。
- `models/`：模型清单、下载说明、量化/转换记录。不要直接提交大模型权重。
- `knowledge/`：本地知识库、SOP、设备手册摘要和规则库。
- `references/official/`：官方 PDF、官方 demo 包、官方仓库镜像和下载状态。
- `research/`：论文、竞品、生态、路线评估等非官方调研。
- `reports/`：运行结果、指标、验收、实验记录。
- `docs/superpowers/`：设计 spec 与实施 plan。

## 常用命令

- 全量测试：`python -m pytest`
- dry-run 演示：`python apps/demo/run_copilot.py --dry-run --scenario warning`

## 开发规则

- Python 包使用 `src/` layout；测试通过 `pytest.ini` 的 `pythonpath = src` 导入。
- 修改核心逻辑时优先写或更新测试，运行 `python -m pytest` 后再声明完成。
- 演示入口不得硬编码旧路径；项目资源应从项目根解析，例如 `knowledge/kb/lab_sop.md`。
- 新增硬件代码前必须先在 `hardware/` 记录引脚、电压、接口协议、风险和回退方案。
- 上板运行记录必须写入 `reports/` 或 `deployment/k1/`，至少包含板卡、系统、模型、输入尺寸、量化格式、FPS/延迟/内存/CPU 或 NPU 占用、稳定性结论。

## 官方资料规则

- 官方资料进入 `references/official/`，并在 `references/official/download_status.md` 或 `references/official/README.md` 记录来源、日期、用途和限制。
- 研究资料进入 `research/`，不要与官方资料混放。
- 若下载失败，保留链接、失败原因和后续手工下载建议。
- 引用官方资料时优先引用本地归档路径，同时保留来源链接。

## OpenCode 工作流

- 涉及官方资料下载/归档/摘要时，加载 `official-source-intake` skill。
- 涉及 K1 端侧推理、性能、上板或硬件约束时，加载 `k1-edge-ai-constraints` skill。
- 涉及报名、答辩、演示验收或交付前检查时，加载 `competition-deliverable-review` skill。
- 可按任务使用项目 agents：`source-curator`、`k1-bench-runner`、`hardware-planner`、`competition-editor`、`test-maintainer`。

## 安全与交付边界

- 不提交密钥、账号、token、私有 Wi-Fi 信息或板卡远程连接凭据。
- 不把大模型权重、超大数据集、生成的视频成品直接放入源码区；只保留清单和下载/生成说明。
- 不执行破坏性 Git 或系统命令，除非用户明确要求。
- 本目录当前不是 Git 仓库；若后续初始化 Git，再按 OpenCode 和竞赛开源要求提交项目配置、代码、文档和轻量资料。
