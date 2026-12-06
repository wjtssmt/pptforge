---
name: pptforge
description: >
  根据用户提供的 Word(.docx) / PDF / 文本源文档与指定的 PPTX 模板，生成图文并茂、
  版式丰富且完全可编辑的 PowerPoint。所有标题、正文、图表数据、表格、图示形状都能在
  PowerPoint 里直接修改；图片里不承载需要改的文字。适用于汇报、答辩、培训、方案、
  研究立项、产品介绍，以及用户明确说"可编辑 PPT / 按模板做 PPT / 把 Word 转成 PPT"的场景。
version: 0.1.0
display_name: "文档转可编辑 PPT"
display_name_en: "PPTForge"
description_zh: "Word/PDF + 模板 → 完全可编辑 PPT"
description_en: "Turn Word/PDF documents and a PPTX template into fully editable slides"
visibility: "public"
license: "MIT"
dependencies: "pip install -e ."
metadata:
  openclaw:
    emoji: "\U0001F4CA"
    requires:
      bins:
        - python3
      env: []
---

# pptforge · 可编辑 PPT 生成器

## 交付契约

产物是 `.pptx`，且用户可以在 PowerPoint 中：

- 点击任意标题/正文直接改字；
- 右键图片「更改图片」替换素材；
- 用「编辑数据」修改原生图表；
- 移动、改色、删除任意形状而不破坏页面。

**红线：图片里不允许出现需要用户改的字。** 整页截图 + 无文本框 = 不合格。

## 何时使用

- 输入是 Word / PDF / Markdown / TXT，输出是可编辑 PPTX；
- 用户同时提供 PPTX 模板，要求「按这个模板的风格做」；
- 用户强调「可编辑」「交付稿」「能继续改」。

## 安装与调用入口

若尚未注册到 WorkBuddy，先运行 `scripts/install.sh`（Windows Git Bash / Linux / macOS）或 `scripts/install.bat`（Windows cmd）。脚本会安装依赖并在 `~/.workbuddy/skills/pptforge` 建立技能链接；重启会话后即可对话触发。

**`SKILL_DIR` 指本文件所在目录（即仓库根目录）。** 所有命令都通过统一入口脚本执行：

| 场景 | 入口脚本 |
|---|---|
| Git Bash / Linux / macOS | `bash "$SKILL_DIR/scripts/pptforge.sh" <子命令> [参数...]` |
| Windows cmd / PowerShell | `"$SKILL_DIR\scripts\pptforge.bat" <子命令> [参数...]` |

入口脚本自动完成三件事：定位仓库根目录、优先选用仓库内 `.venv` 的解释器、设置 `PYTHONPATH`。因此**不需要先 cd 到仓库**；源文档、模板、输出路径均按调用时的当前工作目录解析。

对话中可直接说：

> 把这份 Word 按这个模板做成可编辑 PPT，输出到桌面，控制在 16 页以内

## 执行流程

1. **确认输入**：源文档路径、模板路径（可选）、页数、语言、主题、是否必须保留的数字/引用。
   能从上下文推断的不重复询问；缺关键信息时一次问完。
2. **解析/规划**：`bash "$SKILL_DIR/scripts/pptforge.sh" plan --source <文档> --template <模板> --out plan.json`
   先查看 plan，确认章节、版式和证据落点。页数超过 8 页时把 plan 给用户确认。
3. **生成**：`bash "$SKILL_DIR/scripts/pptforge.sh" generate --source <文档> --template <模板> --out <成品>.pptx --plan-out plan.json`
   - 模板默认用 `theme` 模式：抽取模板主题色、字体、画布比例，用原生形状重排；
   - 需要严格保留模板外壳时加 `--template-mode fill`（实验性，适合占位符规范的模板）。
4. **质检**：生成命令自动输出 `.qa.json`。必须确认 `qa.passed == true`；
   如为 false，按 `qa.issues` 逐条修复 plan 后重跑，不允许只改报告。
5. **交付**：调用预览工具打开成品，并在回复中说明页数、版式种类、图片/图表数量与遗留问题。

## 硬规则

1. 每页一个观点、一个结论；正文页必须写 `takeaway`。
2. 无项目符号墙：每页最多 5 个要点、最多 2 层。
3. 禁止整页图片承载文字；位图只放画面，文字另建文本框。
4. 正文 ≥ 14 pt，注释 ≥ 10 pt，标题 ≥ 24 pt；中文字体必须显式声明 eastAsia。
5. 图表用原生图表对象，表格用原生表格，图示用原生形状，不导出为图片。
6. 颜色限定 primary / accent / neutral / background 四类。
7. 同类信息用同一版式；连续相同版式不超过 2 页；10 页以上至少 7 种版式。
8. 每个数字/结论必须能在 `evidence` 中指回源文档页码或章节；缺失时标「待补充」。
9. 不得编造原文没有的数字或引用。
10. 任何改稿后重跑质检。

## 四种调用方式

| 方式 | 入口 | 适用场景 |
|---|---|---|
| 对话触发 | 直接说「把这份 Word 按这个模板做成可编辑 PPT」 | 日常使用，Agent 按本文件流程自动执行 |
| 命令行 | `bash "$SKILL_DIR/scripts/pptforge.sh" generate ...` | 批处理、脚本集成 |
| HTTP API | `POST http://127.0.0.1:8000/generate` | 业务系统对接 |
| Python | `from pptforge import generate` | 代码内嵌 |

## 常用命令

```bash
# 首次安装依赖（在仓库根目录执行一次）
cd "$SKILL_DIR" && python -m venv .venv && .venv/Scripts/python.exe -m pip install -e .

# 只看模板画像
bash "$SKILL_DIR/scripts/pptforge.sh" inspect-template --template 模板.pptx

# 只出规划
bash "$SKILL_DIR/scripts/pptforge.sh" plan --source 材料.pdf --pages 14 --out plan.json

# 用已有 plan 生成
bash "$SKILL_DIR/scripts/pptforge.sh" generate --source 材料.docx --template 模板.pptx --planner plan.json --out 成品.pptx

# 启用 LLM 规划（可选，兼容 OpenAI 接口）
OPENAI_API_KEY=... OPENAI_BASE_URL=https://api.openai.com/v1 bash "$SKILL_DIR/scripts/pptforge.sh" \
  generate --source 材料.pdf --planner llm --out 成品.pptx

# 扫描已有 PPTX
bash "$SKILL_DIR/scripts/pptforge.sh" validate --pptx 成品.pptx --strict

# 启动 HTTP API
bash "$SKILL_DIR/scripts/pptforge.sh" serve --port 8000
```

HTTP API 示例：

```bash
curl -X POST http://127.0.0.1:8000/generate \
  -F "source=@材料.pdf" \
  -F "template=@模板.pptx" \
  -F 'options={"pages":14,"theme":"cn_red","title":"立项答辩"}' \
  -o 成品.pptx
```

## 失败处理

- 源文档解析失败 → 转成 .docx 或 .pdf 重试，最多 3 次；
- LLM 不可用 → 自动回退到确定性规划器，不影响交付；
- 质检不通过 → 按错误码修 plan：BODY_TOO_LONG 缩短文案，LAYOUT_REPEAT 换版式，
  FONT_TOO_SMALL 提高字号，PLACEHOLDER_RESIDUE 替换占位文字。
