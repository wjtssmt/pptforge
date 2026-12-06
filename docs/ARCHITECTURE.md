# 架构说明

## 分层

| 层 | 模块 | 输入 → 输出 |
|---|---|---|
| 解析 | `pptforge/ingest` | 文件路径 → `SourceDocument`（块、图片、证据、元数据） |
| 画像 | `pptforge/template` | PPTX → `TemplateProfile`（主题色、字体、画布、页面角色） |
| 规划 | `pptforge/plan` | `SourceDocument` → `SlidePlan`（强类型 JSON） |
| 渲染 | `pptforge/render` | `SlidePlan` + 画像 → `.pptx`（原生对象） |
| 质检 | `pptforge/qa` | plan + pptx → `QAReport` |
| 编排 | `pipeline.py` | 串起五层，输出统一 JSON |
| 接口 | `cli.py` / `api.py` / `SKILL.md` | 三种调用方式 |

## 数据契约

所有跨层数据使用 Pydantic 模型，定义于 `pptforge/schema.py`：

- `SourceDocument.blocks[]`：类型 h1/h2/h3/paragraph/list/quote/number/table/image，带 `order`、`evidence`。
- `TemplateProfile`：色板、字体、版式名、页面角色、素材清单。
- `SlidePlan.slides[]`：`layout`、`title`、`takeaway`、`evidence`、`blocks`、`visual`、`chart`、`table`、`budget`。
- `QAReport`：`passed`、issue 列表与统计。

## 设计取舍

1. **形状直出优先**：不把页面转成图片，换取可编辑性；视觉上限由 14 版式 + 7 种原生图示补足。
2. **主题抽取而非像素复制**：跨模板稳定，不会因模板形状拆字、组合关系复杂而破坏内容。
3. **规划与渲染解耦**：plan 可审、可缓存、可由 LLM 生成，渲染器只消费 JSON。
4. **离线优先**：LLM 是可选增强，失败自动回退，保证 CI 与内网可用。
5. **不截图验收**：用结构化扫描替代渲染截图，避免视觉幻觉导致的无效返工。

## 扩展点

- 新源格式：在 `ingest/` 增加 loader 并在 `__init__.py` 注册后缀。
- 新版式：在 `render/layouts.py` 实现函数并注册进 `LAYOUTS`。
- 新主题：在 `render/theme.py` 的 `_PRESETS` 增加色板。
- 新 LLM：替换 `plan/llm.py` 的请求构造，保持返回 `SlidePlan`。
- 新图片源：填充 `ImageAsset.blob` 并在 plan 的 `VisualSpec.image_id` 引用。
