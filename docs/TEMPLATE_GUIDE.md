# 模板适配指南

## 主题抽取模式（默认）

读取顺序：

1. `ppt/theme/theme*.xml` 的 `clrScheme`：`dk1/lt1/dk2/lt2/accent1..6/hlink`；
2. `fontScheme` 的 `majorFont/minorFont` 拉丁与东亚字体；
3. 画布尺寸决定 16:9 或 4:3（渲染器按 16:9 栅格，建议只传 16:9 模板）；
4. 逐页统计文本框数、图片数、最大字号，分类为封面 / 章节 / 图文 / 正文 / 结束。

映射规则：

- `primary` ← `accent1` 或 `dk2`
- `accent` ← `accent2` / `accent3`
- `bg` ← `lt1`
- `neutral` ← `dk2`
- `text` ← `dk1`

模板主题色缺失时回退到预设色板。背景色过暗时自动提高正文对比度。

## 外壳填充模式（实验）

`TemplateFiller` 的步骤：

1. 选择与目标角色匹配的模板页；
2. 新建页并清空自动占位符；
3. 深拷贝源页 `spTree` 中的原生形状与页面背景；
4. 重映射图片、图表、超链接等关系 ID；
5. 按占位符原文替换文字，保留首个 run 的字号/颜色/字体；
6. 删除原始页，保存成品。

适用：占位符文字规范、卡片数量固定、无拆字标题的企业模板。

不适用：文字被拆成多个单字框、组合图形嵌套很深、内容依赖 SmartArt 或外部插件的模板。此类模板请用 `theme` 模式。

## 从模板目录生成风格目录

```bash
python tools/catalog_templates.py "<模板目录>" examples/template_catalog.json
```

输出每套模板的页数、主题色、字体、页面角色分布、图片密度，可用于选型。脚本只读，不复制模板素材。
