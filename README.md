# 冷檬修图 · lengmeng-retouch

一个面向 AI Agent 的照片精修 Skill：上传一张照片，Agent 以资深修图师的方式分析光线、曝光、白平衡、肤质与场景，从内置风格图鉴中匹配 Look，拼合原片修复词与客片增强词，再调用图像编辑能力完成保持人物身份与构图的精修出片。

> 提示词库已随仓库一并开源：**内置完整 `assets/library.json`（1000 条 Look + 16 条原片修复词 + 客片增强模块），克隆即用，无需额外配置。**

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
│   ├── update_library.py       # 从图鉴 HTML / 线上页面同步更新索引
│   └── retouch.py              # 检索 Look、查看修复词、拼合最终提示词
└── assets/
    └── library.json            # 内置提示词库索引（1000 条 Look），随仓库分发
```

## 安装

将本仓库克隆到 Agent 的用户技能目录（目录名可与 `SKILL.md` 中的 `name` 一致），克隆后自带完整词库，直接可用：

```bash
git clone https://github.com/1162711644/lengmeng-retouch.git \
  ~/.doubao/agent_mode/workspace/.user_skills/冷檬修图
```

### 同步更新词库（可选）

日常修图无需运行以下命令；只有图鉴发布新版本、需要更新 `assets/library.json` 时才执行：

```bash
cd ~/.doubao/agent_mode/workspace/.user_skills/冷檬修图

# 从图鉴 HTML 原文件提取
python3 scripts/update_library.py --html /path/to/提示词库.html

# 或从已发布的线上静态页面同步（当前官方图鉴地址）
python3 scripts/update_library.py --url https://ncn6nldsoooq.doubao.link/app/app_17m0f0mdz69
```

脚本仅依赖 Python 3 标准库。也可以在 GitHub 仓库的 **Actions → 同步提示词库索引** 中手动触发自动同步并提交。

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

- 仓库内置并分发 `assets/library.json` 提示词库数据（1000 条 Look 提示词、色卡、适配/避开场景、客片增强词与 16 条修复词），供使用本 Skill 的 AI Agent 检索与参考。
- 线上图鉴地址：https://ncn6nldsoooq.doubao.link/app/app_17m0f0mdz69
- 欢迎基于本词库进行二次创作与改进；转载请注明来源。

## 边界

- 默认锁定人物身份、五官、比例、姿态与构图，不换脸、不做夸张瘦身与塑料磨皮。
- 创意场景重构与 AI 写真类 Look 仅在用户明确要求改场景或创作时使用。
- 实际出图依赖宿主 Agent 的图像编辑工具，本仓库只负责分析、检索与提示词编排。

## License

[MIT](LICENSE)
