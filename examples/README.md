# 示例目录

本目录用于存放生成产物与模板画像示例。发布版不包含实际生成文件，以避免携带本机路径与第三方素材。

跑一个最小示例（源文档与模板放在当前目录）：

```bash
bash ../scripts/pptforge.sh generate \
  --source 材料.pdf --template 模板.pptx --out 成品.pptx --pages 14
```

生成后同目录会出现 `成品.pptx` 与 `成品.qa.json`。检查 `qa.passed` 为 `true` 即可交付。

批量分析模板风格：

```bash
python ../tools/catalog_templates.py "<模板目录>" template_catalog.json
```
