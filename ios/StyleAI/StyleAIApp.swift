import SwiftUI

@main
struct StyleAIApp: App {
    @StateObject private var viewModel = StyleAppViewModel()

    var body: some Scene {
        WindowGroup {
            RootView()
                .environmentObject(viewModel)
        }
    }
}
