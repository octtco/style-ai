import Foundation
import SwiftUI
import UIKit

enum AppScreen: Equatable {
    case home
    case analyzing
    case results
}

@MainActor
final class StyleAppViewModel: ObservableObject {
    private static let apiBaseKey = "style_ai_api_base_url"
    private static let defaultAPIBase = "http://127.0.0.1:8000"

    // Navigation
    @Published var screen: AppScreen = .home
    @Published var showHistorySheet = false
    @Published var showSettingsSheet = false

    // Home Studio State
    @Published var selectedImage: UIImage?
    @Published var selectedGoal: StyleGoal = .aiRecommend
    @Published var strength: Int = 3
    @Published var errorMessage: String?

    // Analyzing State
    @Published var activeJobId: String?
    @Published var progress: Int = 5
    @Published var stage: String = "queued"

    // Results State
    @Published var currentResult: StyleResult?
    @Published var selectedPlanIndex: Int = 0
    @Published var toastMessage: String?

    // History & Settings
    @Published var history: [HistoryRecord] = []
    @Published var apiBaseURL: String {
        didSet {
            UserDefaults.standard.set(apiBaseURL, forKey: Self.apiBaseKey)
        }
    }
    @Published var lastHealth: HealthResponse?
    @Published var healthError: String?
    @Published var isCheckingHealth = false

    private let historyStore = HistoryStore()
    private var pollingTask: Task<Void, Never>?
    private var toastTask: Task<Void, Never>?

    var apiClient: StyleAPIClient {
        StyleAPIClient(baseURLString: apiBaseURL)
    }

    init() {
        self.apiBaseURL = UserDefaults.standard.string(forKey: Self.apiBaseKey) ?? Self.defaultAPIBase
        self.history = historyStore.load()
    }

    // MARK: - Actions

    func selectImage(_ image: UIImage) {
        selectedImage = normalizedImage(image)
        errorMessage = nil
        Haptics.tap()
    }

    func clearSelectedImage() {
        selectedImage = nil
        errorMessage = nil
        Haptics.tap()
    }

    func openDemoReport() {
        Haptics.tap()
        errorMessage = nil
        currentResult = StyleCatalog.demoResult
        selectedPlanIndex = 0
        withAnimation(.snappy(duration: 0.35)) {
            screen = .results
        }
    }

    func openHistoryRecord(_ record: HistoryRecord) {
        Haptics.tap()
        currentResult = record.result
        selectedPlanIndex = 0
        showHistorySheet = false
        withAnimation(.snappy(duration: 0.35)) {
            screen = .results
        }
    }

    func returnHome(resetPhoto: Bool = false) {
        Haptics.tap()
        if resetPhoto {
            selectedImage = nil
        }
        errorMessage = nil
        withAnimation(.snappy(duration: 0.32)) {
            screen = .home
        }
    }

    func startAnalysis() {
        guard let image = selectedImage else {
            errorMessage = "请先拍摄或选择一张正脸照"
            Haptics.error()
            return
        }
        guard let jpegData = prepareUploadJPEG(image) else {
            errorMessage = "照片处理失败，请更换一张图片重试"
            Haptics.error()
            return
        }

        Haptics.medium()
        errorMessage = nil
        progress = 6
        stage = "queued"
        activeJobId = nil

        withAnimation(.snappy(duration: 0.35)) {
            screen = .analyzing
        }

        pollingTask?.cancel()
        let goal = selectedGoal
        let currentStrength = strength
        let client = apiClient
        let thumbData = makeThumbnailJPEG(image)

        pollingTask = Task { [weak self] in
            guard let self else { return }
            do {
                let created = try await client.createJob(imageData: jpegData, goal: goal, strength: currentStrength)
                try Task.checkCancellation()
                self.activeJobId = created.jobId
                self.progress = 12
                self.stage = "analyzing"

                var transientErrors = 0
                let startTime = Date()

                while !Task.isCancelled {
                    if Date().timeIntervalSince(startTime) > 180 {
                        throw StyleAPIError.serverError(statusCode: 408, message: "分析超时，请稍后重试。")
                    }

                    try await Task.sleep(nanoseconds: 1_100_000_000)
                    try Task.checkCancellation()

                    do {
                        let status = try await client.jobStatus(jobId: created.jobId)
                        transientErrors = 0
                        if let p = status.progress {
                            self.progress = max(self.progress, p)
                        }
                        if let s = status.stage {
                            self.stage = s
                        }

                        switch status.status {
                        case "completed":
                            let result = try await client.fetchResult(jobId: created.jobId)
                            self.progress = 100
                            self.stage = "ready"
                            self.currentResult = result
                            self.selectedPlanIndex = 0
                            self.saveToHistory(result: result, goal: goal, strength: currentStrength, thumbnailData: thumbData)
                            Haptics.success()
                            withAnimation(.snappy(duration: 0.38)) {
                                self.screen = .results
                            }
                            return

                        case "failed":
                            throw StyleAPIError.serverError(statusCode: 500, message: status.error ?? "分析失败，请重试。")

                        case "cancelled":
                            self.returnHome()
                            return

                        default:
                            continue
                        }
                    } catch is CancellationError {
                        return
                    } catch {
                        transientErrors += 1
                        if transientErrors >= 3 {
                            throw error
                        }
                    }
                }
            } catch is CancellationError {
                return
            } catch {
                self.errorMessage = error.localizedDescription
                Haptics.error()
                withAnimation(.snappy(duration: 0.3)) {
                    self.screen = .home
                }
            }
        }
    }

    func cancelAnalysis() {
        Haptics.tap()
        pollingTask?.cancel()
        pollingTask = nil
        if let jobId = activeJobId {
            let client = apiClient
            Task {
                try? await client.cancelJob(jobId: jobId)
            }
        }
        activeJobId = nil
        withAnimation(.snappy(duration: 0.3)) {
            screen = .home
        }
    }

    func deleteCurrentResult() {
        guard let result = currentResult else { return }
        Haptics.medium()
        let id = result.id
        if !result.isDemoResult {
            let client = apiClient
            Task {
                try? await client.deleteResult(jobId: id)
            }
        }
        history.removeAll { $0.id == id }
        historyStore.save(history)
        currentResult = nil
        showToast("已删除本次报告")
        withAnimation(.snappy(duration: 0.3)) {
            screen = .home
        }
    }

    func deleteHistoryRecord(_ record: HistoryRecord) {
        Haptics.tap()
        history.removeAll { $0.id == record.id }
        historyStore.save(history)
        if !record.result.isDemoResult {
            let client = apiClient
            let id = record.id
            Task {
                try? await client.deleteResult(jobId: id)
            }
        }
    }

    func checkHealth() {
        isCheckingHealth = true
        healthError = nil
        let client = apiClient
        Task { [weak self] in
            guard let self else { return }
            do {
                let res = try await client.health()
                self.lastHealth = res
                self.healthError = nil
                Haptics.success()
            } catch {
                self.lastHealth = nil
                self.healthError = error.localizedDescription
                Haptics.error()
            }
            self.isCheckingHealth = false
        }
    }

    func showToast(_ message: String) {
        toastTask?.cancel()
        withAnimation(.snappy(duration: 0.25)) {
            toastMessage = message
        }
        toastTask = Task { [weak self] in
            try? await Task.sleep(nanoseconds: 2_000_000_000)
            guard !Task.isCancelled else { return }
            await MainActor.run {
                withAnimation(.easeOut(duration: 0.25)) {
                    self?.toastMessage = nil
                }
            }
        }
    }

    func buildSummaryText(for result: StyleResult) -> String {
        var lines: [String] = []
        lines.append("StyleAI 个人风格诊断报告")
        let face = StyleCatalog.translateFaceShape(result.profile.face.shape)
        let weight = StyleCatalog.translateLevel(result.profile.features.visualWeight)
        let contrast = StyleCatalog.translateLevel(result.profile.features.contrast)
        lines.append("面部特征：\(face) · 五官量感\(weight) · 对比度\(contrast)")
        lines.append("")
        for (idx, plan) in result.plans.enumerated() {
            let pos = StyleCatalog.translatePosition(plan.position)
            lines.append("\(idx + 1). \(plan.name)（\(pos) · \(plan.scorePercent)%）")
            lines.append("   发型：\(StyleCatalog.translateComponent(plan.components.hairstyle))")
            lines.append("   发色：\(StyleCatalog.translateComponent(plan.components.hairColor))")
            lines.append("   镜框：\(StyleCatalog.translateComponent(plan.components.eyewear))")
            lines.append("   穿搭：\(StyleCatalog.translateComponent(plan.components.outfit))")
            lines.append("   建议：\(plan.reason)")
            lines.append("")
        }
        return lines.joined(separator: "\n")
    }

    // MARK: - Helpers

    private func saveToHistory(result: StyleResult, goal: StyleGoal, strength: Int, thumbnailData: Data?) {
        let primaryName = result.plans.first?.name ?? "个人风格方案"
        let record = HistoryRecord(
            id: result.id,
            savedAt: Date(),
            primaryStyleName: primaryName,
            goal: goal.rawValue,
            strength: strength,
            thumbnailData: thumbnailData,
            result: result
        )
        history.removeAll { $0.id == record.id }
        history.insert(record, at: 0)
        historyStore.save(history)
    }

    private func normalizedImage(_ image: UIImage) -> UIImage {
        if image.imageOrientation == .up { return image }
        UIGraphicsBeginImageContextWithOptions(image.size, false, image.scale)
        image.draw(in: CGRect(origin: .zero, size: image.size))
        let rendered = UIGraphicsGetImageFromCurrentImageContext() ?? image
        UIGraphicsEndImageContext()
        return rendered
    }

    private func prepareUploadJPEG(_ image: UIImage) -> Data? {
        let maxSide: CGFloat = 1600
        let size = image.size
        let scale = min(1.0, maxSide / max(size.width, size.height))
        let targetSize = CGSize(width: size.width * scale, height: size.height * scale)

        let renderer = UIGraphicsImageRenderer(size: targetSize)
        let resized = renderer.image { _ in
            image.draw(in: CGRect(origin: .zero, size: targetSize))
        }
        return resized.jpegData(compressionQuality: 0.88)
    }

    private func makeThumbnailJPEG(_ image: UIImage) -> Data? {
        let maxSide: CGFloat = 240
        let size = image.size
        let scale = min(1.0, maxSide / max(size.width, size.height))
        let targetSize = CGSize(width: size.width * scale, height: size.height * scale)
        let renderer = UIGraphicsImageRenderer(size: targetSize)
        let resized = renderer.image { _ in
            image.draw(in: CGRect(origin: .zero, size: targetSize))
        }
        return resized.jpegData(compressionQuality: 0.72)
    }
}
