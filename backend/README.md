# Style AI MVP 后端

## 启动

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# 修改 .env 中的 STYLE_AI_* 配置
uvicorn main:app --reload --port 8000
```

## 环境变量

- `STYLE_AI_BASE_URL`：包含 `/v1` 的 OpenAI 兼容接口地址
- `STYLE_AI_API_KEY`：接口密钥（不会返回给浏览器，异常信息自动脱敏）
- `STYLE_AI_VISION_MODEL`：支持图片输入与 JSON 输出的视觉模型
- `STYLE_AI_IMAGE_MODEL`：支持 `POST /images/edits` 的图像编辑模型（可选）
- `STYLE_AI_ENABLE_IMAGE_GEN`：是否开启生图链路（默认 `false`；设为 `true` 时启用）
- `STYLE_AI_MOCK_VISION`：本地离线调试开关（设为 `true` 时不请求外部视觉模型）
- `STYLE_AI_MAX_IMAGE_MB`：上传图片体积上限（默认 `10` MB，分块读取限流）
- `STYLE_AI_RETENTION_HOURS`：历史照片与结果自动清理时长（小时，默认 `0` 不自动清理；设为 `24` 则在启动与新建任务时自动清理超期数据）

## 接口

- `GET /api/health`：健康检查与能力开关状态
- `POST /api/jobs`：multipart 字段 `photo`、`goal`、`strength`（`1..5`）
- `GET /api/jobs/{job_id}`：查询任务状态与进度
- `POST /api/jobs/{job_id}/cancel`：取消执行中的任务
- `GET /api/results/{job_id}`：读取已完成任务的特征分析与 4 组动态推荐方案
- `DELETE /api/jobs/{job_id}`（兼容 `DELETE /api/results/{job_id}`）：删除指定任务记录及关联图片

## 运行工程测试

```bash
cd backend
.venv/bin/python -m unittest discover -s tests -v
```
