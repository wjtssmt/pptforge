# HTTP API

启动：`python -m pptforge serve --host 127.0.0.1 --port 8000`

## GET /health

```json
{"status": "ok", "version": "0.1.0"}
```

## GET /templates

返回 `PPTFORGE_TEMPLATE_DIR`（默认 `./templates`）下的 PPTX 路径列表。

## POST /inspect-template

- `file`：PPTX 模板
- 返回 `TemplateProfile` JSON：主题色、字体、画布尺寸、页面角色、素材数量。

## POST /generate

multipart/form-data：

| 字段 | 类型 | 说明 |
|---|---|---|
| `source` | file | 必填，`.docx` / `.pdf` / `.txt` / `.md` |
| `template` | file | 可选，`.pptx` |
| `options` | form 文本 | JSON 字符串，见下 |

`options` 示例：

```json
{
  "pages": 14,
  "title": "灵巧手寿命预测立项答辩",
  "theme": "cn_red",
  "language": "zh",
  "planner": "rule",
  "template_mode": "theme",
  "font_cn": "微软雅黑"
}
```

成功时直接返回 PPTX 文件流，响应头：

- `X-PPTFORGE-Pages`：页数
- `X-PPTFORGE-QA`：`pass` 或 `review`

失败时返回 `{"error": "..."}` 与 400/422 状态码。

## 批量调用示例

```python
import requests

resp = requests.post(
    "http://127.0.0.1:8000/generate",
    files={"source": ("材料.pdf", open("材料.pdf", "rb")),
           "template": ("模板.pptx", open("模板.pptx", "rb"))},
    data={"options": '{"pages": 12, "theme": "academic_blue"}'},
)
resp.raise_for_status()
open("成品.pptx", "wb").write(resp.content)
```

## 生产部署建议

- 设置 `PPTFORGE_TEMPLATE_DIR` 指向只读模板目录；
- 放在反向代理后并限制上传大小；
- LLM 密钥通过环境变量注入，不写入 options；
- 需要异步任务时在外层加队列，API 本身保持同步以简化一致性。
