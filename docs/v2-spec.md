# Style AI v2 施工规格（单一事实源）

> 基线提交：`544a4f6`（`main`）
> 开发分支：`feat/v2-mens-mvp`
> 状态：已合并全部 6 处红队修补，作为 v2 后端、前端与测试的唯一规格来源。

---

## 1. 产品范围与目标

Style AI v2 是面向男性用户的个人形象改造产品。通过一张单人正面或半身照片，输出：
- 当前造型痛点与潜力洞察（不做颜值打分、不做虚假科学适配度百分比）；
- 三套视觉跨度明确的整体方案（`daily` 日常升级、`advance` 气质进阶、`breakthrough` 潜力突破），由用户目标动态指定主推；
- 身份保持且展示条件统一的个人效果图；
- 现实可落地的理发师沟通卡（Tony 卡）与分步改造行动线；
- 前端 HTML5 Canvas 卡片导出与主观反馈 / 行为埋点分离记录。

首版明确**不做**：重型 CV / 脸型分类、标准化本人图（第 0 张）、二次局部编辑、侧后视图、支付/登录/会员、iOS 客户端改动。

---

## 2. 源码审查与兼容边界

- **冻结不改**：`backend/matcher.py`、`schemas/style-profile.schema.json`、`schemas/style-plan.schema.json`、`ios/`、`backend/tests/test_engineering.py`（所有旧断言必须保持通过）。
- **新增生产业务模块（3 个）**：
  - `backend/image_providers.py`：图像协议适配（`images_edits` / `chat_image`）、安全远程下载、PIL 校验转 PNG。
  - `backend/prompt_builder.py`：加载 `catalog/components_male.yaml`、3×3 眼镜状态机、`visual_intent` 安全派生、英文编辑指令拼装。
  - `backend/v2_pipeline.py`：单次强 VLM 诊断与规划、Schema + 业务校验、并发生图 + 单图硬伤 QC + 1 次重试、18 图模型盲测 CLI。
- **最小改造现有文件**：`backend/storage.py`、`backend/main.py`、`backend/.env.example`、`backend/requirements.txt`、`mvp/index.html`、`mvp/app.js`、`mvp/styles.css`。
- **新增测试**：`backend/tests/test_v2.py`。

---

## 3. API 契约

### 3.1 `POST /api/jobs`（`multipart/form-data`）

| 字段 | v1（默认，未传 `pipeline_version`） | v2（显式传 `pipeline_version=v2`） |
| --- | --- | --- |
| `photo` | 必填图片 | 必填图片 |
| `pipeline_version` | 默认 `v1` | 必须为 `v2`（其余值返回 422） |
| `goal` | 旧中文枚举（无效回退「让 AI 推荐」） | `clean` / `mature` / `breakthrough` / `discover`（无效返回 422） |
| `strength` | 整数 `1..5`（越界返回 422） | 忽略，前端不发送 |
| `cohort` | 不使用 | `active_makeover` / `style_explorer` / `unknown`（默认 `unknown`，非法返回 422） |
| `consent` | 保留旧行为 | 必须显式为 `true`（否则返回 422） |

- v1 成功返回：`{"job_id": "...", "status": "queued"}`。
- v2 成功返回：`{"job_id": "...", "status": "queued", "pipeline_version": "v2", "access_token": "<secrets.token_urlsafe(32)>"}`。
- 服务端仅持久化 `access_token` 的 SHA-256 摘要，不存明文。

### 3.2 v2 统一鉴权规则

以下 **8 个端点** 对服务端持久化记录为 `pipeline_version == "v2"` 的任务统一校验 `Authorization: Bearer <access_token>`（缺失或错误返回 `403`；版本判断严格以服务端落盘记录为准，不信任客户端参数；v1 任务继续免鉴权）：

- `GET /api/jobs/{job_id}`
- `GET /api/results/{job_id}`
- `GET /api/jobs/{job_id}/assets/{filename}`
- `POST /api/jobs/{job_id}/cancel`
- `DELETE /api/jobs/{job_id}`
- `DELETE /api/results/{job_id}`
- `POST /api/jobs/{job_id}/feedback`
- `POST /api/jobs/{job_id}/events`

### 3.3 `GET /api/jobs/{job_id}` 与 `GET /api/results/{job_id}`

- v1 响应字段保持不变。
- v2 轮询接口与最终结果接口返回**同一套公共投影结构**（严禁透出 `access_token_hash`、Prompt 文本、模型配置或内部 trace）：
  - 字段：`id`, `pipeline_version`, `status`, `stage`, `progress`, `goal`, `cohort`, `created_at`, `completed_at`, `expires_at`, `error`, `is_mock`, `original_image_url`, `diagnosis`, `recommended_plan_id`, `recommendation_reason`, `plans`。
  - 任务状态：`queued` / `processing` / `completed` / `partial` / `failed` / `cancelled`。
  - 不可用照片终态：`status="failed"`, `stage="photo_unusable"`, `progress=100`, 持久化通过校验的 `diagnosis`，`error` 取截断后的 `diagnosis.limitations[0]`（前端渲染换照引导卡，不发出生图请求）。
  - 单图状态 `image_status`：`pending` / `generating` / `checking` / `retrying` / `ready` / `failed` / `skipped` / `cancelled`。
  - QC 状态 `quality_status`：`pending` / `passed` / `rejected` / `unavailable` / `disabled`。
  - 渐进进度规则：创建 5% → 分析 15% → 三套规划落盘 40% → 每张图进入终态 +20% → 终态 100%（不因重试倒退）。
  - `GET /api/results/{job_id}` 在 v2 下对 `completed` 与 `partial` 返回 `200`，对 `queued` / `processing` / `failed` / `cancelled` 返回 `409`，已删/不存在返回 `404`。

### 3.4 私有资产端点 `GET /api/jobs/{job_id}/assets/{filename}`

- 仅允许白名单文件名：`original.jpg`、`daily.png`、`advance.png`、`breakthrough.png`。
- 返回 `FileResponse`，附 `Cache-Control: private, no-store`。
- v2 原图与效果图绝不写入公开 `/files/uploads`。

### 3.5 主观反馈与行为埋点分离

- `POST /api/jobs/{job_id}/feedback`：仅 `completed` / `partial` 接受；校验 `submission_id`（UUID 幂等去重，单任务上限 10 条）、`cohort`、`identity`（`same_person` / `some_difference` / `not_me`）、`favorite_plan_id` / `try_plan_id`（`daily` / `advance` / `breakthrough` / `none`，选择具体方案时该方案必须已 `ready`）、`surprise`（`strong` / `some` / `none`）、`issues` 枚举数组、`comment`（≤500 字）、`price_intent`（默认 `not_asked`）。
- `POST /api/jobs/{job_id}/events`：校验 `event_id`（UUID 幂等去重，单任务上限 200 条）、`event` 白名单（`report_viewed` / `plan_viewed` / `image_downloaded` / `comparison_downloaded` / `decision_card_downloaded` / `barber_card_downloaded`）与合法 `plan_id`（按事件要求为空或具体方案 ID）。

### 3.6 `GET /api/health`

保留既有字段（`ok`, `configured`, `image_generation_enabled`, `mock_vision`），追加实际生效的 v2 运行配置（绝不返回 Key 或完整 URL）：
`v2_configured`, `v2_vision_model`, `image_model`, `image_protocol`, `qc_enabled`。

---

## 4. 存储、并发事务与保留清理

- 目录结构：v1 继续使用 `uploads/` 与 `results/`；v2 新增 `private_assets/{job_id}/(original.jpg|{plan_id}.png|staging/)`、`feedback/{job_id}.jsonl`、`events/{job_id}.jsonl`、`traces/{job_id}.jsonl`。
- **单任务线程锁**：`JobStore` 维护受 `_locks_guard` 保护的按 `job_id` 索引的 `threading.RLock`（兼容 FastAPI 同步路由线程池与异步后台任务；单进程 `--workers 1` 部署）。
- **防删除后复活**：`update_job(job_id, mutator)` 在锁内首行检查 `if not path.exists(): return None`；删除、发布图片、`update_job` 及 JSONL 追加均共用同一任务锁。所有后台协程必须处理 `None` 返回并立即终止清理暂存图。
- **原子发布图片**：模型返回字节先校验格式/像素并转码 PNG 写入 `staging/{plan_id}-{attempt}.png` → 单图 QC → 通过后在任务锁内复核任务仍为 `processing` 再 `os.replace` 至 `{plan_id}.png` 并更新 `plans[*].image_url`。
- **保留与启动恢复**：v2 保留期无效或 ≤0 时强制回退 24 小时，`expires_at = terminal_at + retention_hours * 3600`。`lifespan()` 启动时将无活跃协程的 v2 `queued`/`processing` 任务标记 `failed` 并清理暂存图，同时启动每 10 分钟定时清理协程并在 shutdown 阶段显式 `cancel()` 与 `await`。

---

## 5. 模型配置与 `image_providers.py`

- 环境变量回退优先级：
  - `STYLE_AI_V2_VISION_BASE_URL` → `STYLE_AI_BASE_URL`
  - `STYLE_AI_V2_VISION_API_KEY` → `STYLE_AI_API_KEY`
  - `STYLE_AI_V2_VISION_MODEL` → `STYLE_AI_VISION_MODEL`（默认 `"gpt-4o-mini"`，启动日志明确提示回退）
  - `STYLE_AI_IMAGE_BASE_URL` → `STYLE_AI_BASE_URL`
  - `STYLE_AI_IMAGE_API_KEY` → `STYLE_AI_API_KEY`
  - `STYLE_AI_QC_BASE_URL` → `STYLE_AI_V2_VISION_BASE_URL` → `STYLE_AI_BASE_URL`
  - `STYLE_AI_QC_API_KEY` → `STYLE_AI_V2_VISION_API_KEY` → `STYLE_AI_API_KEY`
  - `STYLE_AI_QC_MODEL` → `STYLE_AI_V2_VISION_MODEL` → `STYLE_AI_VISION_MODEL`
- 支持生图候选：`image-2`、`image-2.55`、`image-2.6`（任意用户配置模型 ID），与 `STYLE_AI_IMAGE_PROTOCOL`（`images_edits` / `chat_image`）完全解耦。
- **计费安全**：已发出请求后的超时 / 502 / 503 / 504 不自动重试；仅确定性的连接前失败（`httpx.ConnectError`）或单图 QC 明确 `reject` 允许消耗总计最多 2 次的生成预算。
- **外部 URL 下载安全**：仅允许 HTTPS、显式配置域名白名单（`STYLE_AI_IMAGE_ALLOWED_DOWNLOAD_HOSTS`）、拒绝私有/回环 IP、禁止自动重定向、不转发 API Key、限制字节大小与像素上限、重新解码转存 PNG。

---

## 6. 核心 Prompt 与 3×3 眼镜状态机

- **单次强 VLM 规划**：按 `schemas/v2-plan.schema.json` 输出 `diagnosis` + `plans[3]` + `recommended_plan_id` + `recommendation_reason`；遵循观察诚实原则、鼓励保留协调原镜框、`wears_glasses == "no"` 时 `daily` 优先不塞平光镜、禁止编造精确推剪毫米数。
- **业务校验与纠偏**：验证 3 套 `plan_id` 集合为 `{"daily", "advance", "breakthrough"}` 并排序；校验组件 ID 存在性、观察引用存在性、三套组合不全重复、`no + keep_original` 拦截、`HAIR_LENGTH_ORDER` 确定性更新 `needs_growth` / `needs_confirmation` 并同步纠偏矛盾文案；首次结构非法允许携带原图做最多 1 次修复调用，绝不静默回退旧 `matcher.py`。
- **3×3 眼镜动作机（`prompt_builder.py`）**：
  - `yes + none` → Remove completely
  - `yes + keep_original` → Preserve original glasses exactly as worn
  - `yes + frame` → Replace completely (`Final eyewear: a single pair matching this description: ...`)
  - `no + none` → Keep without glasses
  - `no + keep_original` → 业务校验拦截（非法组合）
  - `no + frame` → Add single pair (`Final eyewear: ...`)
  - `unknown + none` → Ensure without glasses
  - `unknown + keep_original` → Preserve original eyewear appearance (including absence if none)
  - `unknown + frame` → Ensure exactly one pair (`Final eyewear: ...`)
- **统一展示条件（Presentation Contract）**：三套方案完全一致（`Keep the original camera viewpoint, head angle and natural expression. Use soft neutral daylight, an uncluttered neutral background, realistic hair texture and natural skin detail. Present a believable head-and-shoulders portrait with consistent framing and photographic realism.`）。
- **`visual_intent` 安全派生**：最终生图指令中的审美修饰词从所选组件词典的 `visual_intents` 交集/并集中派生，防止 VLM 通过 `visual_intent` 夹带冲突编辑指令。
- **单图红线 QC**：对比原图与暂存图，仅拦截 `identity_drift` / `appearance_drift` / `eyewear_artifact` / `severe_artifact`；超时或 `uncertain` 标为 `unavailable` 且不额外重生成收费图片。

---

## 7. 18 图盲测 CLI

通过 `python -m v2_pipeline benchmark --cases <cases.json> --models <M1> <M2> [--protocols p1 p2] --output <dir>` 执行：
- 3 张授权高难样照 × 3 套固定规划 × 2 个模型 = 18 次无重试生成；
- 随机盲化输出 `blinded_manifest.json`、`private_model_mapping.json`、`metrics.jsonl`（无真实单价数据时 `cost=null`）。

---

## 8. 前端改造（`mvp/`）

- 保留既有 Editorial 视觉体系，入口移除 `#strength` 滑块，改为 4 项改造目标（`clean`/`mature`/`breakthrough`/`discover`）+ 招募自述分组（可选）+ 显式隐私处理同意勾选。
- 轮询 `MAX_POLL_DURATION_MS = 330000`，复用 `GET /api/jobs/{job_id}` 渐进展示诊断、三套方案文字与逐张 `ready` 的受保护图片（`fetch` + `Authorization: Bearer` → `Blob URL` 缓存与及时 `revokeObjectURL`）；`stage === "photo_unusable"` 显示换照引导卡；`openDemoReport()` 独立加载静态示例资源。
- 历史记录升级为 `HISTORY_KEY = "style-ai-history-v4"`，仅保存 `{id, pipeline_version, access_token, created_at, expires_at}` 索引，彻底隔离旧版 `v3` 缓存。
- HTML5 Canvas 纯前端导出 3 类 PNG（高清对比图、清爽私聊好友决策卡、理发师 Tony 沟通卡），按文本动态测高并统一标注 AI 模拟声明，导出成功后发送对应行为事件。
- 轻量反馈表单与事件埋点严格分离。

---

## 9. 验收标准

1. `backend/tests/test_engineering.py` 未经修改全部通过。
2. `backend/tests/test_v2.py` 覆盖：Schema 与业务校验（含 `unusable` 放开观测字段与乱序方案重排）、Provider 协议与 3×3 眼镜动作及 SSRF 域名拦截、渐进展示与部分成功（`partial`）、单图 QC 硬伤重试与 `unavailable` 降级、并发锁防复活/取消/删除零残留/全接口 Bearer 鉴权、`lifespan` 清理协程无 pending 泄漏、`/api/health` 生效配置及 18 图盲测 CLI。
