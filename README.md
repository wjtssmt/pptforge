# pptforge · 文档到可编辑 PPT 的生成器

**结论先行**：这是一个可独立部署、可被命令行 / HTTP API / WorkBuddy Skill 调用的 Python 项目。输入一份 Word（.docx）或 PDF，加上一份指定的 PPTX 模板，输出内容为原生文本框、表格、图表和形状组成的 `.pptx`——在 PowerPoint 里每一个字、每一张图、每一个数据点都能继续改。

设计依据来自《可编辑 PPTX Skill 搭建操作手册》与工作区内 11 份商业演示、70 套治愈系模板、5 套实践团队模板和 9 份具身智能讲座 PDF 的结构化分析（主题色、字体、版式角色；**不复制模板中的图片内容**）。

---

## 1. 能力边界

| 能力 | 实现 |
|---|---|
| 源文档 | `.docx` / `.pdf` / `.txt` / `.md`，抽取标题层级、正文、列表、表格、内嵌图片与页码证据 |
| 模板 | 读取 `theme1.xml` 主题色与字体、母版尺寸、版式名称、页面角色、素材清单 |
| 规划 | 确定性规划器（默认，离线可用）＋可选 OpenAI 兼容 LLM 规划器；输出可校验的 `SlidePlan` JSON |
| 版式 | 14 种原生可编辑版式：封面 / 目录 / 章节 / 观点 / 卡片 / 痛点 / 指标 / 图表 / 表格 / 时间线 / 图文 / 对比 / 引用 / 结尾 |
| 图示 | 流程、循环、矩阵、金字塔、漏斗、时间线、箭头——全部是 PowerPoint 形状，不是图片 |
| 图片 | 复用源文档图片并自动保持比例、加可编辑图注；模板素材可选复用 |
| 图表 | 原生 `c:chart` 部件，可在 PowerPoint 中「编辑数据」 |
| 质检 | 内容契约 + 文件结构 + 可编辑性 + 中文溢出预算，输出 `.qa.json` |
| 调用 | CLI、FastAPI HTTP、WorkBuddy `SKILL.md` |

**不做的事**：不输出网页演示、不输出整页图片、不把文字烘焙进图片、不编造原文没有的数字。

---

## 2. 快速开始

```bash
# Python 3.10+
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .

# 一键生成
python -m pptforge generate \
  --source 材料.docx \
  --template 模板.pptx \
  --out 成品.pptx \
  --pages 16 \
  --theme academic_blue

# 输出：成品.pptx + 成品.qa.json
```

若不想切换到仓库目录，可用统一入口脚本从任意位置调用（见 [7.2 命令行调用](#72-命令行调用任意工作目录)）。

Web API：

```bash
python -m pptforge serve --port 8000

curl -X POST http://127.0.0.1:8000/generate \
  -F "source=@材料.pdf" \
  -F "template=@模板.pptx" \
  -F 'options={"pages":14,"theme":"cn_red","title":"立项答辩"}' \
  -o 成品.pptx
```

Python 直接调用：

```python
from pptforge import generate

result = generate("材料.docx", "成品.pptx", template_path="模板.pptx",
                  options={"pages": 14, "theme": "cn_red"})
print(result["pages"], result["qa"]["passed"])
```

---

## 3. 工作原理

```
Word / PDF ──解析──┐
                  ├── SourceDocument ──规划── SlidePlan ──渲染── .pptx ──质检── .qa.json
PPTX 模板 ──画像──┘
```

1. **解析层**：DOCX 用段落样式识别标题层级，按 body 顺序保留表格与图片；PDF 用字号阈值重建层级并记录页码，用 xref 去重抽取图片。
2. **画像层**：直接读 OOXML 主题部件取 `accent1..6`、`dk1/lt1`、major/minor 字体；按文本密度与图片数把模板页分类为封面 / 章节 / 图文 / 正文 / 结束。
3. **规划层**：`SlidePlan` 是强类型 JSON 契约，每页强制 `title / takeaway / evidence`。页数、版式、图示、预算全部在渲染前确定。
4. **渲染层**：`python-pptx` 创建原生对象。文本框、形状、图表、表格独立添加；中文字体显式写 `a:ea`；阴影 `inherit=False` 避免跨版本变形。
5. **质检层**：扫描整页贴图、字号下限、文本框数量、出界、占位符残留、中文字体缺失；渲染前另做中文宽度估算。

### 模板的两种用法

| 模式 | 命令参数 | 行为 | 适用 |
|---|---|---|---|
| 主题抽取（默认） | `--template-mode theme` | 取模板主题色/字体/画布比例，用 14 种版式重新排布内容 | 任意模板，视觉稳定、编辑性最好 |
| 外壳填充（实验） | `--template-mode fill` | 复制模板页原生形状与背景，只替换占位文字 | 占位符规范、版式固定的企业模板 |

`fill` 模式保留模板页的原生形状与图片关系，不做像素级复制；模板若用大量组合图形或拆字标题，建议改用 `theme` 模式。

### 图片策略

- **源文档图片**：自动抽取，按比例缩放居中，配可编辑图注，避免拉伸变形。
- **原生图示**：列表型内容自动转成流程 / 循环 / 矩阵 / 金字塔 / 漏斗 / 时间线，全部是形状。
- **外部图片**：预留 `VisualSpec.image_id` 与 `ImageAsset` 契约，可接入自建图库或图像生成服务；生成图片时须保证图中无需要用户修改的文字。

---

## 4. 目录结构

```
pptforge/
├── SKILL.md                  # WorkBuddy 可调用入口
├── README.md
├── pyproject.toml
├── requirements.txt
├── pptforge/
│   ├── cli.py / api.py / pipeline.py / schema.py
│   ├── ingest/               # docx / pdf / txt 解析
│   ├── template/             # 主题画像 / 外壳填充
│   ├── plan/                 # 确定性 + LLM 规划器
│   ├── render/               # 栅格、主题、文本、形状、图表、图片、14 版式
│   └── qa/                   # 溢出预算 + 可编辑性扫描
├── scripts/                  # 统一入口：任意工作目录可调用
├── tools/catalog_templates.py# 批量分析模板目录，产出 catalog.json
├── tests/                    # 单元测试与端到端测试
├── examples/                 # plan 示例、模板画像示例
└── docs/                     # 架构、版式、API、模板指南
```

---

## 5. 质检门与错误码

生成后检查 `成品.qa.json`：

| 门 | 检查内容 | 关键错误码 |
|---|---|---|
| 内容 | 每页 takeaway、evidence、卡片字数预算 | `NO_TAKEAWAY` `BODY_TOO_LONG` |
| 文件 | 页数、页数与 plan 一致、图表/表格为原生部件 | `IMAGE_ONLY_SLIDE` |
| 视觉结构 | 出界、图片覆盖过大、文本框过多 | `OUT_OF_BOUNDS` `TOO_MANY_TEXTBOXES` |
| 可编辑 | 字号下限、占位残留、中文字体声明 | `FONT_TOO_SMALL` `PLACEHOLDER_RESIDUE` `EA_FONT_MISSING` |

`qa.passed == true` 表示没有 error 级问题；warning 需要在交付说明中披露。

---

## 6. 配置参考

`options` 支持字段：

| 字段 | 默认 | 说明 |
|---|---|---|
| `pages` | 自动 | 目标页数，自动时按章节与块数估算 |
| `title` / `subtitle` | 从文档推断 | 覆盖封面文案 |
| `theme` | `academic_blue` | `academic_blue` / `cn_red` / `tech_dark` / `healing`；有模板时主题色被模板覆盖 |
| `language` | `zh` | 语言标记 |
| `planner` | `rule` | `rule` / `llm` / plan.json 路径 |
| `template_mode` | `theme` | `theme` / `fill` |
| `font_cn` / `font_en` | 模板字体或微软雅黑 / Arial | 显式声明中英文字体 |

LLM 规划器使用 OpenAI 兼容的 `/chat/completions`，环境变量：`OPENAI_API_KEY`、`OPENAI_BASE_URL`、`PPTFORGE_LLM_MODEL`。网络不可用时自动回退到确定性规划器，并在结果的 `llm_error` 中说明。

---

## 7. 怎么调用

### 7.1 安装后对话调用（推荐）

下载或 clone 本仓库后，先执行一次安装脚本：

```bash
# Windows Git Bash / Linux / macOS
bash <仓库目录>/scripts/install.sh

# Windows cmd（建议以管理员身份运行）
<仓库目录>\scripts\install.bat
```

脚本会创建 `.venv` 并安装依赖，同时在 `~/.workbuddy/skills/pptforge` 建立指向仓库的链接，使技能出现在 WorkBuddy 中。重启会话后，对话中直接说：

> 把这份 PDF 按这个模板做成可编辑 PPT，输出到桌面，控制在 14 页以内

Agent 会按 `SKILL.md` 执行解析 → 规划 → 生成 → 质检 → 预览。若链接创建失败，可手动复制整个仓库到 `~/.workbuddy/skills/pptforge`，然后在该目录执行 `pip install -e .`。

### 7.2 命令行调用（任意工作目录）

`scripts/pptforge.sh` / `scripts/pptforge.bat` 会自动定位仓库根目录、优先使用 `.venv` 解释器、设置 `PYTHONPATH`，无需先 cd 到仓库：

```bash
# Windows Git Bash / Linux / macOS
bash "<仓库绝对路径>/scripts/pptforge.sh" generate \
  --source 材料.pdf --template 模板.pptx --out 成品.pptx --pages 14

# Windows cmd / PowerShell
"<仓库绝对路径>\scripts\pptforge.bat" generate --source 材料.pdf --template 模板.pptx --out 成品.pptx
```

源文档、模板、输出路径按**当前工作目录**解析。可用子命令：`generate` / `plan` / `inspect-template` / `validate` / `serve`。

### 7.3 HTTP API 调用

```bash
bash "<仓库绝对路径>/scripts/pptforge.sh" serve --port 8000

curl -X POST http://127.0.0.1:8000/generate \
  -F "source=@材料.pdf" -F "template=@模板.pptx" \
  -F 'options={"pages":14,"theme":"cn_red","title":"立项答辩"}' \
  -o 成品.pptx
```

响应头 `X-PPTFORGE-Pages` 给出页数，`X-PPTFORGE-QA` 为 `pass` 或 `review`。另有 `GET /health`、`GET /templates`、`POST /inspect-template`。

### 7.4 Python 直接调用

```python
from pptforge import generate

result = generate("材料.docx", "成品.pptx", template_path="模板.pptx",
                  options={"pages": 14, "theme": "cn_red"})
print(result["pages"], result["qa"]["passed"])
```

---

## 8. 限制与路线图

- PDF 表格目前以文本块形式解析，复杂跨页表格建议先转 DOCX；
- 整页图片型 PDF（扫描件）需先 OCR，本项目不内置 OCR；
- `fill` 模式不处理拆字标题、组合图形的重排；
- 视觉验收采用结构化扫描，不依赖截图；如需像素级校稿，请在 PowerPoint 中人工确认。

后续计划：OCR 接入、PPTX 母版页码写入、图片生成服务适配器、黄金样本回归集。

---

## 9. 许可

MIT。模板与源文档版权归各自所有者；本项目仅读取其结构信息，不重新分发素材。
