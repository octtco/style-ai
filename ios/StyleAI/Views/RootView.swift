import SwiftUI

struct RootView: View {
    @EnvironmentObject private var viewModel: StyleAppViewModel

    var body: some View {
        ZStack {
            StyleTheme.canvas.ignoresSafeArea()

            switch viewModel.screen {
            case .home:
                HomeView()
                    .transition(.opacity)
            case .analyzing:
                AnalyzingView()
                    .transition(.opacity.combined(with: .scale(scale: 0.98)))
            case .results:
                if let result = viewModel.currentResult {
                    ResultsView(result: result)
                        .transition(.move(edge: .trailing).combined(with: .opacity))
                } else {
                    HomeView()
                }
            }

            if let toast = viewModel.toastMessage {
                VStack {
                    Spacer()
                    Text(toast)
                        .font(.subheadline.weight(.medium))
                        .foregroundStyle(StyleTheme.actionForeground)
                        .padding(.horizontal, 18)
                        .padding(.vertical, 11)
                        .background(StyleTheme.actionBackground.opacity(0.92), in: Capsule())
                        .shadow(color: .black.opacity(0.12), radius: 12, y: 6)
                        .padding(.bottom, 32)
                }
                .transition(.move(edge: .bottom).combined(with: .opacity))
                .zIndex(10)
            }
        }
        .sheet(isPresented: $viewModel.showHistorySheet) {
            HistorySheetView()
                .environmentObject(viewModel)
        }
        .sheet(isPresented: $viewModel.showSettingsSheet) {
            SettingsSheetView()
                .environmentObject(viewModel)
        }
    }
}
