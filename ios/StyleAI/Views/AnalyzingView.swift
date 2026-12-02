import SwiftUI

struct AnalyzingView: View {
    @EnvironmentObject private var viewModel: StyleAppViewModel
    @State private var scanPosition: CGFloat = 0

    private var activeStepIndex: Int {
        switch viewModel.stage {
        case "queued": return 0
        case "analyzing": return 1
        case "matching": return 2
        case "generating_images", "ready": return 3
        default: return 1
        }
    }

    private var stageTitle: String {
        switch viewModel.stage {
        case "queued": return "正在准备图像"
        case "analyzing": return "正在提取面部与发质特征"
        case "matching": return "正在匹配 4 组差异化风格"
        case "generating_images": return "正在渲染专属造型效果图"
        case "ready": return "报告已就绪"
        default: return "正在分析你的风格特征"
        }
    }

    private var stageSubtitle: String {
        switch viewModel.stage {
        case "queued": return "检测光照与清晰度"
        case "analyzing": return "读取脸型轮廓、五官量感与对比度"
        case "matching": return "从 8 大风格体系与 77 项组件中动态组合"
        case "generating_images": return "保留你的真实五官，生成参考效果图"
        default: return "请稍候片刻"
        }
    }

    private let steps = ["画质检测", "骨相量感", "8选4匹配", "方案生成"]

    var body: some View {
        VStack(spacing: 28) {
            Spacer()

            ZStack {
                if let image = viewModel.selectedImage {
                    Image(uiImage: image)
                        .resizable()
                        .scaledToFill()
                        .frame(width: 220, height: 280)
                        .clipped()
                } else {
                    Rectangle()
                        .fill(StyleTheme.surface)
                        .frame(width: 220, height: 280)
                }

                // Animated scan beam
                GeometryReader { geo in
                    Rectangle()
                        .fill(
                            LinearGradient(
                                colors: [.clear, .white.opacity(0.85), .clear],
                                startPoint: .top,
                                endPoint: .bottom
                            )
                        )
                        .frame(height: 36)
                        .offset(y: scanPosition * (geo.size.height - 36))
                }
                .frame(width: 220, height: 280)
            }
            .clipShape(RoundedRectangle(cornerRadius: StyleTheme.cornerLarge, style: .continuous))
            .overlay(
                RoundedRectangle(cornerRadius: StyleTheme.cornerLarge, style: .continuous)
                    .stroke(StyleTheme.primaryText.opacity(0.18), lineWidth: 1)
            )
            .shadow(color: .black.opacity(0.1), radius: 24, y: 12)
            .onAppear {
                withAnimation(.easeInOut(duration: 1.8).repeatForever(autoreverses: true)) {
                    scanPosition = 1
                }
            }

            VStack(spacing: 10) {
                Text(stageTitle)
                    .font(.title3.weight(.bold))
                    .foregroundStyle(StyleTheme.primaryText)

                Text(stageSubtitle)
                    .font(.footnote)
                    .foregroundStyle(StyleTheme.secondaryText)
            }
            .multilineTextAlignment(.center)
            .padding(.horizontal, 24)

            VStack(spacing: 14) {
                ProgressView(value: Double(min(max(viewModel.progress, 0), 100)), total: 100)
                    .tint(StyleTheme.primaryText)
                    .scaleEffect(x: 1, y: 1.4, anchor: .center)

                HStack(spacing: 8) {
                    ForEach(Array(steps.enumerated()), id: \.offset) { index, label in
                        HStack(spacing: 4) {
                            Circle()
                                .fill(index <= activeStepIndex ? StyleTheme.primaryText : StyleTheme.separator)
                                .frame(width: 6, height: 6)
                            Text(label)
                                .font(.caption2.weight(index == activeStepIndex ? .semibold : .regular))
                                .foregroundStyle(index <= activeStepIndex ? StyleTheme.primaryText : StyleTheme.tertiaryText)
                        }
                        if index < steps.count - 1 {
                            Spacer(minLength: 0)
                        }
                    }
                }
            }
            .padding(.horizontal, 28)

            Spacer()

            Button {
                viewModel.cancelAnalysis()
            } label: {
                Text("取消分析")
                    .font(.subheadline.weight(.medium))
                    .foregroundStyle(StyleTheme.secondaryText)
                    .padding(.horizontal, 24)
                    .padding(.vertical, 12)
                    .background(StyleTheme.surface, in: Capsule())
            }
            .padding(.bottom, 24)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(StyleTheme.canvas.ignoresSafeArea())
    }
}
