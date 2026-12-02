import SwiftUI
import UIKit

struct ResultsView: View {
    @EnvironmentObject private var viewModel: StyleAppViewModel
    let result: StyleResult

    @State private var showDeleteConfirm = false

    private var activePlan: StylePlan? {
        guard !result.plans.isEmpty else { return nil }
        let idx = min(max(viewModel.selectedPlanIndex, 0), result.plans.count - 1)
        return result.plans[idx]
    }

    var body: some View {
        VStack(spacing: 0) {
            topBar

            ScrollView(showsIndicators: false) {
                VStack(spacing: 22) {
                    if result.isDemoResult {
                        demoNoticeBanner
                    }

                    if !result.plans.isEmpty {
                        planSelectorStrip
                        planCarousel
                    }

                    if let plan = activePlan {
                        paletteSection(for: plan)
                        componentsGrid(for: plan)
                    }

                    profileSection

                    footerSection
                }
                .padding(.top, 8)
                .padding(.bottom, 36)
            }
        }
        .background(StyleTheme.canvas.ignoresSafeArea())
        .confirmationDialog(
            "删除本次诊断报告？",
            isPresented: $showDeleteConfirm,
            titleVisibility: .visible
        ) {
            Button("删除本地与服务端数据", role: .destructive) {
                viewModel.deleteCurrentResult()
            }
            Button("取消", role: .cancel) {}
        } message: {
            Text(result.isDemoResult ? "将返回首页。" : "将同时删除本地历史记录以及服务端保存的原始照片和结果。")
        }
    }

    // MARK: - Top Bar

    private var topBar: some View {
        HStack(spacing: 12) {
            Button {
                viewModel.returnHome(resetPhoto: false)
            } label: {
                HStack(spacing: 4) {
                    Image(systemName: "chevron.left")
                        .font(.subheadline.weight(.semibold))
                    Text("返回")
                        .font(.subheadline.weight(.medium))
                }
                .foregroundStyle(StyleTheme.primaryText)
                .padding(.horizontal, 12)
                .padding(.vertical, 8)
                .background(StyleTheme.surface, in: Capsule())
            }

            Spacer()

            Text("风格报告")
                .font(.headline)
                .foregroundStyle(StyleTheme.primaryText)

            Spacer()

            HStack(spacing: 8) {
                ShareLink(item: viewModel.buildSummaryText(for: result)) {
                    Image(systemName: "square.and.arrow.up")
                        .font(.system(size: 15, weight: .medium))
                        .foregroundStyle(StyleTheme.primaryText)
                        .frame(width: 36, height: 36)
                        .background(StyleTheme.surface, in: Circle())
                }

                Menu {
                    Button {
                        UIPasteboard.general.string = viewModel.buildSummaryText(for: result)
                        Haptics.success()
                        viewModel.showToast("已复制报告摘要")
                    } label: {
                        Label("复制摘要文本", systemImage: "doc.on.doc")
                    }

                    Button {
                        viewModel.returnHome(resetPhoto: true)
                    } label: {
                        Label("重新上传照片", systemImage: "camera")
                    }

                    Divider()

                    Button(role: .destructive) {
                        showDeleteConfirm = true
                    } label: {
                        Label("删除本次报告", systemImage: "trash")
                    }
                } label: {
                    Image(systemName: "ellipsis")
                        .font(.system(size: 15, weight: .semibold))
                        .foregroundStyle(StyleTheme.primaryText)
                        .frame(width: 36, height: 36)
                        .background(StyleTheme.surface, in: Circle())
                }
            }
        }
        .padding(.horizontal, 20)
        .padding(.vertical, 10)
    }

    // MARK: - Demo Notice

    private var demoNoticeBanner: some View {
        HStack(spacing: 8) {
            Image(systemName: "sparkles")
                .font(.caption.weight(.semibold))
            Text("当前为示例报告 · 上传你的照片即可生成专属诊断")
                .font(.caption.weight(.medium))
            Spacer(minLength: 0)
        }
        .foregroundStyle(StyleTheme.secondaryText)
        .padding(.horizontal, 14)
        .padding(.vertical, 10)
        .background(StyleTheme.surface, in: RoundedRectangle(cornerRadius: StyleTheme.cornerSmall, style: .continuous))
        .padding(.horizontal, 20)
    }

    // MARK: - 4-Plan Pill Switcher

    private var planSelectorStrip: some View {
        ScrollView(.horizontal, showsIndicators: false) {
            HStack(spacing: 8) {
                ForEach(Array(result.plans.enumerated()), id: \.element.id) { index, plan in
                    let isSelected = index == viewModel.selectedPlanIndex
                    Button {
                        Haptics.tap()
                        withAnimation(.snappy(duration: 0.25)) {
                            viewModel.selectedPlanIndex = index
                        }
                    } label: {
                        HStack(spacing: 6) {
                            Text(plan.name)
                                .font(.subheadline.weight(isSelected ? .semibold : .medium))
                            Text("\(plan.scorePercent)%")
                                .font(.caption2.weight(.bold))
                                .opacity(isSelected ? 0.85 : 0.6)
                        }
                        .padding(.horizontal, 14)
                        .padding(.vertical, 9)
                        .foregroundStyle(isSelected ? StyleTheme.actionForeground : StyleTheme.primaryText)
                        .background(
                            isSelected ? StyleTheme.actionBackground : StyleTheme.surface,
                            in: Capsule()
                        )
                    }
                }
            }
            .padding(.horizontal, 20)
        }
    }

    // MARK: - Swipeable Style Plan Cards

    private var planCarousel: some View {
        TabView(selection: $viewModel.selectedPlanIndex) {
            ForEach(Array(result.plans.enumerated()), id: \.element.id) { index, plan in
                planHeroCard(plan: plan, index: index)
                    .padding(.horizontal, 20)
                    .tag(index)
            }
        }
        .tabViewStyle(.page(indexDisplayMode: .never))
        .frame(height: 300)
        .onChange(of: viewModel.selectedPlanIndex) { _, _ in
            Haptics.tap()
        }
    }

    private func planHeroCard(plan: StylePlan, index: Int) -> some View {
        let swatches = StyleCatalog.palette(for: plan.styleId)
        let accentColor = swatches.count > 2 ? Color(hex: swatches[2].hex) : Color.primary

        return VStack(alignment: .leading, spacing: 14) {
            if let imageURL = viewModel.apiClient.resolveAssetURL(plan.imageUrl) {
                AsyncImage(url: imageURL) { phase in
                    switch phase {
                    case let .success(image):
                        image
                            .resizable()
                            .scaledToFill()
                            .frame(maxWidth: .infinity)
                            .frame(height: 145)
                            .clipped()
                            .clipShape(RoundedRectangle(cornerRadius: 16, style: .continuous))
                    case .empty:
                        RoundedRectangle(cornerRadius: 16, style: .continuous)
                            .fill(StyleTheme.surfaceElevated)
                            .frame(height: 145)
                            .overlay(ProgressView())
                    case .failure:
                        EmptyView()
                    @unknown default:
                        EmptyView()
                    }
                }
            } else {
                // Clean visual color ribbon when image generation is off
                HStack(spacing: 4) {
                    ForEach(swatches) { swatch in
                        RoundedRectangle(cornerRadius: 8, style: .continuous)
                            .fill(Color(hex: swatch.hex))
                            .frame(height: 44)
                            .overlay(
                                RoundedRectangle(cornerRadius: 8, style: .continuous)
                                    .stroke(Color.primary.opacity(0.08), lineWidth: 0.5)
                            )
                    }
                }
            }

            HStack(alignment: .center) {
                Text(StyleCatalog.translatePosition(plan.position))
                    .font(.caption.weight(.semibold))
                    .foregroundStyle(accentColor)
                    .padding(.horizontal, 10)
                    .padding(.vertical, 5)
                    .background(accentColor.opacity(0.14), in: Capsule())

                Spacer()

                HStack(spacing: 4) {
                    Text("\(plan.scorePercent)")
                        .font(.title3.weight(.bold))
                        .monospacedDigit()
                    Text("% 契合")
                        .font(.caption.weight(.medium))
                        .foregroundStyle(StyleTheme.secondaryText)
                }
                .foregroundStyle(StyleTheme.primaryText)
            }

            Text(plan.name)
                .font(.title2.weight(.bold))
                .foregroundStyle(StyleTheme.primaryText)

            Text(plan.reason)
                .font(.subheadline)
                .foregroundStyle(StyleTheme.secondaryText)
                .lineSpacing(3)
                .fixedSize(horizontal: false, vertical: true)

            Spacer(minLength: 0)

            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: 6) {
                    ForEach(plan.keywords, id: \.self) { keyword in
                        Text("# \(keyword)")
                            .font(.caption.weight(.medium))
                            .foregroundStyle(StyleTheme.primaryText)
                            .padding(.horizontal, 10)
                            .padding(.vertical, 5)
                            .background(StyleTheme.surfaceElevated, in: Capsule())
                    }
                }
            }
        }
        .padding(18)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .background(StyleTheme.surface, in: RoundedRectangle(cornerRadius: StyleTheme.cornerLarge, style: .continuous))
        .overlay(
            RoundedRectangle(cornerRadius: StyleTheme.cornerLarge, style: .continuous)
                .stroke(StyleTheme.separator, lineWidth: 1)
        )
    }

    // MARK: - Synced Color Palette

    private func paletteSection(for plan: StylePlan) -> some View {
        let swatches = StyleCatalog.palette(for: plan.styleId)
        return VStack(alignment: .leading, spacing: 12) {
            HStack {
                Text("推荐色盘")
                    .font(.headline)
                    .foregroundStyle(StyleTheme.primaryText)
                Spacer()
                Text("轻点复制色值")
                    .font(.caption)
                    .foregroundStyle(StyleTheme.tertiaryText)
            }

            HStack(spacing: 10) {
                ForEach(swatches) { swatch in
                    Button {
                        UIPasteboard.general.string = swatch.hex
                        Haptics.tap()
                        viewModel.showToast("已复制 \(swatch.name) \(swatch.hex)")
                    } label: {
                        VStack(spacing: 6) {
                            RoundedRectangle(cornerRadius: 12, style: .continuous)
                                .fill(Color(hex: swatch.hex))
                                .frame(height: 52)
                                .overlay(
                                    RoundedRectangle(cornerRadius: 12, style: .continuous)
                                        .stroke(Color.primary.opacity(0.1), lineWidth: 1)
                                )
                            Text(swatch.name)
                                .font(.caption2.weight(.medium))
                                .foregroundStyle(StyleTheme.primaryText)
                                .lineLimit(1)
                            Text(swatch.hex)
                                .font(.system(size: 9, weight: .regular, design: .monospaced))
                                .foregroundStyle(StyleTheme.tertiaryText)
                        }
                        .frame(maxWidth: .infinity)
                    }
                }
            }
        }
        .padding(.horizontal, 20)
    }

    // MARK: - 4-Component Breakdown Grid

    private func componentsGrid(for plan: StylePlan) -> some View {
        let hairHex = plan.components.hairColor.flatMap { StyleCatalog.hairColorHex[$0] }

        return VStack(alignment: .leading, spacing: 12) {
            Text("造型组件拆解")
                .font(.headline)
                .foregroundStyle(StyleTheme.primaryText)

            LazyVGrid(columns: [GridItem(.flexible(), spacing: 12), GridItem(.flexible(), spacing: 12)], spacing: 12) {
                componentTile(
                    icon: "scissors",
                    title: "发型设计",
                    value: StyleCatalog.translateComponent(plan.components.hairstyle),
                    colorHex: nil
                )
                componentTile(
                    icon: "drop.fill",
                    title: "推荐发色",
                    value: StyleCatalog.translateComponent(plan.components.hairColor),
                    colorHex: hairHex
                )
                componentTile(
                    icon: "eyeglasses",
                    title: "镜框修饰",
                    value: StyleCatalog.translateComponent(plan.components.eyewear),
                    colorHex: nil
                )
                componentTile(
                    icon: "tshirt.fill",
                    title: "核心穿搭",
                    value: StyleCatalog.translateComponent(plan.components.outfit),
                    colorHex: nil
                )
            }
        }
        .padding(.horizontal, 20)
    }

    private func componentTile(icon: String, title: String, value: String, colorHex: String?) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(spacing: 6) {
                Image(systemName: icon)
                    .font(.caption.weight(.semibold))
                    .foregroundStyle(StyleTheme.secondaryText)
                Text(title)
                    .font(.caption.weight(.medium))
                    .foregroundStyle(StyleTheme.secondaryText)
                Spacer()
                if let hex = colorHex {
                    Circle()
                        .fill(Color(hex: hex))
                        .frame(width: 14, height: 14)
                        .overlay(Circle().stroke(Color.primary.opacity(0.15), lineWidth: 0.8))
                }
            }

            Text(value)
                .font(.subheadline.weight(.semibold))
                .foregroundStyle(StyleTheme.primaryText)
                .fixedSize(horizontal: false, vertical: true)
        }
        .padding(14)
        .frame(maxWidth: .infinity, minHeight: 88, alignment: .topLeading)
        .background(StyleTheme.surface, in: RoundedRectangle(cornerRadius: StyleTheme.cornerMedium, style: .continuous))
        .overlay(
            RoundedRectangle(cornerRadius: StyleTheme.cornerMedium, style: .continuous)
                .stroke(StyleTheme.separator, lineWidth: 1)
        )
    }

    // MARK: - Profile Diagnosis Summary

    private var profileSection: some View {
        let profile = result.profile
        let confidenceText: String = {
            if let c = profile.photoQuality.confidence {
                return "\(Int((c * 100).rounded()))%"
            }
            return "—"
        }()

        let items: [(String, String)] = [
            ("脸型轮廓", StyleCatalog.translateFaceShape(profile.face.shape)),
            ("五官量感", StyleCatalog.translateLevel(profile.features.visualWeight)),
            ("面部对比度", StyleCatalog.translateLevel(profile.features.contrast)),
            ("眉眼存在感", StyleCatalog.translateLevel(profile.features.eyePresence)),
            ("发量 / 长度", "\(StyleCatalog.translateLevel(profile.hair.density)) · \(StyleCatalog.translateHairLength(profile.hair.length))"),
            ("识别置信度", confidenceText)
        ]

        return VStack(alignment: .leading, spacing: 12) {
            Text("面部与发质特征")
                .font(.headline)
                .foregroundStyle(StyleTheme.primaryText)

            VStack(spacing: 0) {
                ForEach(Array(items.enumerated()), id: \.offset) { idx, pair in
                    HStack {
                        Text(pair.0)
                            .font(.subheadline)
                            .foregroundStyle(StyleTheme.secondaryText)
                        Spacer()
                        Text(pair.1)
                            .font(.subheadline.weight(.medium))
                            .foregroundStyle(StyleTheme.primaryText)
                    }
                    .padding(.horizontal, 16)
                    .padding(.vertical, 12)

                    if idx < items.count - 1 {
                        Divider().padding(.leading, 16)
                    }
                }
            }
            .background(StyleTheme.surface, in: RoundedRectangle(cornerRadius: StyleTheme.cornerMedium, style: .continuous))
            .overlay(
                RoundedRectangle(cornerRadius: StyleTheme.cornerMedium, style: .continuous)
                    .stroke(StyleTheme.separator, lineWidth: 1)
            )

            if let limitations = profile.limitations, !limitations.isEmpty {
                VStack(alignment: .leading, spacing: 4) {
                    ForEach(limitations, id: \.self) { note in
                        Text("· \(StyleCatalog.translateLimitation(note))")
                            .font(.caption)
                            .foregroundStyle(StyleTheme.tertiaryText)
                    }
                }
                .padding(.top, 2)
            }
        }
        .padding(.horizontal, 20)
    }

    // MARK: - Footer

    private var footerSection: some View {
        VStack(spacing: 12) {
            Button {
                viewModel.returnHome(resetPhoto: true)
            } label: {
                Text("换张照片重新测试")
                    .font(.subheadline.weight(.semibold))
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 14)
                    .foregroundStyle(StyleTheme.actionForeground)
                    .background(StyleTheme.actionBackground, in: Capsule())
            }

            if !result.isDemoResult {
                Button(role: .destructive) {
                    showDeleteConfirm = true
                } label: {
                    Text("删除本次结果与服务端照片")
                        .font(.caption.weight(.medium))
                        .foregroundStyle(.red.opacity(0.85))
                }
                .padding(.top, 4)
            }
        }
        .padding(.horizontal, 20)
        .padding(.top, 4)
    }
}
