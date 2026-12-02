# StyleAI iOS (SwiftUI)

极简单主流程的原生 SwiftUI iOS 应用，直接对接 `backend/` 的 FastAPI 服务，并内置离线示例报告。

## 快速运行

1. **启动后端**（可选，若只想体验界面可直接点首页底部「先看示例报告 →」）：
   ```bash
   cd backend
   source .venv/bin/activate
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```
2. **用 Xcode 打开工程**：
   ```bash
   open ios/StyleAI.xcodeproj
   ```
3. 选择任意 iPhone 模拟器或真机，按 `⌘R` 运行。
   - **模拟器**：默认已指向 `http://127.0.0.1:8000`，开箱即用。
   - **真机调试**：点首页右上角齿轮「设置」，把地址改为 Mac 的局域网 IP（如 `http://192.168.1.10:8000`），点「测试后端连接」确认连通。
