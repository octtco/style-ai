import SwiftUI

struct SettingsSheetView: View {
    @EnvironmentObject private var viewModel: StyleAppViewModel
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    TextField("http://127.0.0.1:8000", text: $viewModel.apiBaseURL)
                        .keyboardType(.URL)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                        .font(.system(.subheadline, design: .monospaced))

                    Button {
                        viewModel.checkHealth()
                    } label: {
                        HStack {
                            Text("测试后端连接")
                            Spacer()
                            if viewModel.isCheckingHealth {
                                ProgressView()
                            } else {
                                Image(systemName: "bolt.horizontal.circle")
                            }
                        }
                    }
                    .disabled(viewModel.isCheckingHealth)
                } header: {
                    Text("FastAPI 后端地址")
                } footer: {
                    Text("在 iOS 模拟器上可直接填 http://127.0.0.1:8000；在真机上请填写 Mac 的局域网 IP（例如 http://192.168.1.10:8000），并确保后端以 --host 0.0.0.0 启动。")
                }

                if let health = viewModel.lastHealth {
                    Section("后端状态") {
                        statusRow("服务连通", isOn: health.ok)
                        statusRow("视觉模型已配置", isOn: health.configured)
                        statusRow("离线模拟模式 (Mock)", isOn: health.mockVision)
                        statusRow("效果图生成已开启", isOn: health.imageGenerationEnabled)
                    }
                } else if let error = viewModel.healthError {
                    Section("连接失败") {
                        Text(error)
                            .font(.footnote)
                            .foregroundStyle(.red)
                    }
                }

                Section("快捷预设") {
                    Button("恢复模拟器默认地址 (127.0.0.1:8000)") {
                        viewModel.apiBaseURL = "http://127.0.0.1:8000"
                        viewModel.checkHealth()
                    }

                    Button("直接预览内置示例报告") {
                        dismiss()
                        viewModel.openDemoReport()
                    }
                }
            }
            .navigationTitle("设置")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("完成") {
                        dismiss()
                    }
                }
            }
            .onAppear {
                if viewModel.lastHealth == nil && viewModel.healthError == nil {
                    viewModel.checkHealth()
                }
            }
        }
    }

    private func statusRow(_ title: String, isOn: Bool) -> some View {
        HStack {
            Text(title)
            Spacer()
            Text(isOn ? "已开启" : "未开启")
                .font(.footnote.weight(.medium))
                .foregroundStyle(isOn ? .green : StyleTheme.secondaryText)
        }
    }
}
