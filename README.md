# 冷檬修图 · lengmeng-retouch

一个面向 AI Agent 的照片精修 Skill：上传一张照片，Agent 以资深修图师的方式分析光线、曝光、白平衡、肤质与场景，从内置风格图鉴中匹配 Look，拼合原片修复词与客片增强词，再调用图像编辑能力完成保持人物身份与构图的精修出片。

> 本仓库只包含 Skill 流程与检索代码，**不包含提示词库数据**（见下方[数据与版权](#数据与版权)）。

## 工作流

1. **照片诊断**：光线、曝光影调、色彩白平衡、人物肤质、场景题材、修复需求。
2. **检索 Look**：按关键词、大类、标签、适配/避开场景、是否客片适配打分排序。
3. **拼合提示词**：Look 主提示词 + 原片修复词（平光/灰片/欠曝/逆光/夜景染肤等 16 项）+ 客片增强模块（自然/精修 × 6 类人物 × 7 类拍摄场景）。
4. **图生图出片**：保持原图比例、人物身份与构图，交付成片并支持按方向迭代。

## 目录结构

```text
冷檬修图/
├── SKILL.md                    # Agent 触发与执行流程
├── scripts/
│   ├── update_library.py       # 从图鉴 HTML / 线上页面提取数据，生成索引
│   └── retouch.py              # 检索 Look、查看修复词、拼合最终提示词
└── assets/
    └── library.json            # 由 update_library.py 生成，不随仓库分发
```

## 安装

将本仓库克隆到 Agent 的用户技能目录（目录名可与 `SKILL.md` 中的 `name` 一致）：

```bash
git clone https://github.com/1162711644/lengmeng-retouch.git \
  ~/.doubao/agent_mode/workspace/.user_skills/冷檬修图
```

生成提示词索引（二选一）：

```bash
cd ~/.doubao/agent_mode/workspace/.user_skills/冷檬修图

# 从图鉴 HTML 原文件提取
python3 scripts/update_library.py --html /path/to/提示词库.html

# 或从已发布的静态页面提取（页面需内嵌 DEFAULT_SEED 数据）
python3 scripts/update_library.py --url https://example.com/your-atlas
```

脚本仅依赖 Python 3 标准库。生成成功后 `assets/library.json` 约含 1000 条 Look。

## 使用示例

作为 Agent Skill，直接用自然语言触发：

- “把这张照片精修一下，自然档。”
- “按胶片感的 Look 修，女性旅拍。”
- “对比一下暖金、胶片和通透三个方向。”

也可以直接使用命令行：

```bash
# 查看全部大类
python3 scripts/retouch.py categories

# 按诊断关键词检索
python3 scripts/retouch.py search 阴天 平光 灰片 街拍 旅拍 女性 自然肤色 --person

# 查看可用修复机制
python3 scripts/retouch.py aux-list

# 拼合最终出图提示词
python3 scripts/retouch.py prompt \
  --id look_porcelain_overcast_clear_001 \
  --level refined --person female --shoot travel \
  --aux flat,gray \
  --extra "保留咖啡杯上的文字不变"
```

## 数据与版权

- 本仓库**不分发** `assets/library.json` 及任何图鉴提示词原文；`.gitignore` 已忽略该文件。
- 使用者需自行提供合法持有或获授权的图鉴 HTML / 数据源，并自行承担数据使用与再分发责任。
- 图鉴中的风格提示词、色卡与相关内容版权归原作者或权利人所有；本项目代码以 MIT 协议开源，不代表对第三方数据的授权。

## 边界

- 默认锁定人物身份、五官、比例、姿态与构图，不换脸、不做夸张瘦身与塑料磨皮。
- 创意场景重构与 AI 写真类 Look 仅在用户明确要求改场景或创作时使用。
- 实际出图依赖宿主 Agent 的图像编辑工具，本仓库只负责分析、检索与提示词编排。

## License

[MIT](LICENSE)
