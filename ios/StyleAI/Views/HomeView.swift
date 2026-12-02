import PhotosUI
import SwiftUI

struct HomeView: View {
    @EnvironmentObject private var viewModel: StyleAppViewModel

    @State private var photoPickerItem: PhotosPickerItem?
    @State private var showCamera = false

    var body: some View {
        VStack(spacing: 0) {
            topBar

            ScrollView(showsIndicators: false) {
                VStack(spacing: 20) {
                    portraitStage

                    if let error = viewModel.errorMessage {
                        errorBanner(error)
                    }

                    preferencesCard
                }
                .padding(.horizontal, 20)
                .padding(.top, 8)
                .padding(.bottom, 28)
            }

            bottomActionDock
        }
        .background(StyleTheme.canvas.ignoresSafeArea())
        .onChange(of: photoPickerItem) { _, newItem in
            guard let newItem else { return }
            Task {
                if let data = try? await newItem.loadTransferable(type: Data.self),
                   let image = UIImage(data: data) {
                    await MainActor.run {
                        viewModel.selectImage(image)
                        photoPickerItem = nil
                    }
                }
            }
        }
        .fullScreenCover(isPresented: $showCamera) {
            CameraPicker { image in
                viewModel.selectImage(image)
            }
            .ignoresSafeArea()
        }
    }

    // MARK: - Top Bar

    private var topBar: some View {
        HStack(spacing: 12) {
            VStack(alignment: .leading, spacing: 2) {
                Text("StyleAI")
                    .font(.title3.weight(.bold))
                    .tracking(-0.3)
                    .foregroundStyle(StyleTheme.primaryText)
                Text("个人风格诊断")
                    .font(.caption)
                    .foregroundStyle(StyleTheme.secondaryText)
            }

            Spacer()

            Button {
                Haptics.tap()
                viewModel.showHistorySheet = true
            } label: {
                ZStack(alignment: .topTrailing) {
                    Image(systemName: "clock.arrow.circlepath")
                        .font(.system(size: 16, weight: .medium))
                        .foregroundStyle(StyleTheme.primaryText)
                        .frame(width: 40, height: 40)
                        .background(StyleTheme.surface, in: Circle())

                    if !viewModel.history.isEmpty {
                        Text("\(min(viewModel.history.count, 99))")
                            .font(.system(size: 10, weight: .bold))
                            .foregroundStyle(StyleTheme.actionForeground)
                            .padding(.horizontal, 5)
                            .padding(.vertical, 2)
                            .background(StyleTheme.actionBackground, in: Capsule())
                            .offset(x: 4, y: -3)
                    }
                }
            }
            .accessibilityLabel("历史记录")

            Button {
                Haptics.tap()
                viewModel.showSettingsSheet = true
            } label: {
                Image(systemName: "gearshape")
                    .font(.system(size: 16, weight: .medium))
                    .foregroundStyle(StyleTheme.primaryText)
                    .frame(width: 40, height: 40)
                    .background(StyleTheme.surface, in: Circle())
            }
            .accessibilityLabel("设置")
        }
        .padding(.horizontal, 20)
        .padding(.top, 12)
        .padding(.bottom, 10)
    }

    // MARK: - Portrait Capture Stage

    private var portraitStage: some View {
        Group {
            if let image = viewModel.selectedImage {
                ZStack(alignment: .bottom) {
                    Image(uiImage: image)
                        .resizable()
                        .scaledToFill()
                        .frame(maxWidth: .infinity)
                        .frame(height: 350)
                        .clipped()

                    LinearGradient(
                        colors: [.clear, .black.opacity(0.45)],
                        startPoint: .center,
                        endPoint: .bottom
                    )
                    .frame(height: 110)

                    HStack(spacing: 10) {
                        PhotosPicker(selection: $photoPickerItem, matching: .images) {
                            Label("更换照片", systemImage: "photo.on.rectangle")
                                .font(.footnote.weight(.semibold))
                                .foregroundStyle(.white)
                                .padding(.horizontal, 14)
                                .padding(.vertical, 9)
                                .background(.ultraThinMaterial, in: Capsule())
                        }

                        if CameraPicker.isAvailable {
                            Button {
                                Haptics.tap()
                                showCamera = true
                            } label: {
                                Label("重拍", systemImage: "camera")
                                    .font(.footnote.weight(.semibold))
                                    .foregroundStyle(.white)
                                    .padding(.horizontal, 14)
                                    .padding(.vertical, 9)
                                    .background(.ultraThinMaterial, in: Capsule())
                            }
                        }

                        Spacer()

                        Button {
                            viewModel.clearSelectedImage()
                        } label: {
                            Image(systemName: "xmark")
                                .font(.footnote.weight(.bold))
                                .foregroundStyle(.white)
                                .frame(width: 34, height: 34)
                                .background(.ultraThinMaterial, in: Circle())
                        }
                        .accessibilityLabel("移除照片")
                    }
                    .padding(14)
                }
                .clipShape(RoundedRectangle(cornerRadius: StyleTheme.cornerLarge, style: .continuous))
                .overlay(
                    RoundedRectangle(cornerRadius: StyleTheme.cornerLarge, style: .continuous)
                        .stroke(StyleTheme.separator, lineWidth: 1)
                )
            } else {
                VStack(spacing: 18) {
                    ZStack {
                        RoundedRectangle(cornerRadius: 20, style: .continuous)
                            .strokeBorder(
                                StyleTheme.secondaryText.opacity(0.25),
                                style: StrokeStyle(lineWidth: 1.5, dash: [6, 6])
                            )
                            .frame(width: 84, height: 84)

                        Image(systemName: "face.smiling")
                            .font(.system(size: 32, weight: .light))
                            .foregroundStyle(StyleTheme.primaryText)
                    }

                    VStack(spacing: 6) {
                        Text("上传自然正脸照")
                            .font(.headline)
                            .foregroundStyle(StyleTheme.primaryText)
                        Text("光线均匀、五官清晰，AI 将动态组合 4 套专属方案")
                            .font(.footnote)
                            .foregroundStyle(StyleTheme.secondaryText)
                            .multilineTextAlignment(.center)
                            .padding(.horizontal, 16)
                    }

                    HStack(spacing: 12) {
                        if CameraPicker.isAvailable {
                            Button {
                                Haptics.tap()
                                showCamera = true
                            } label: {
                                Label("拍照", systemImage: "camera.fill")
                                    .font(.subheadline.weight(.semibold))
                                    .foregroundStyle(StyleTheme.actionForeground)
                                    .padding(.horizontal, 20)
                                    .padding(.vertical, 11)
                                    .background(StyleTheme.actionBackground, in: Capsule())
                            }
                        }

                        PhotosPicker(selection: $photoPickerItem, matching: .images) {
                            Label("相册选图", systemImage: "photo.fill")
                                .font(.subheadline.weight(.semibold))
                                .foregroundStyle(StyleTheme.primaryText)
                                .padding(.horizontal, 20)
                                .padding(.vertical, 11)
                                .background(StyleTheme.surfaceElevated, in: Capsule())
                                .overlay(
                                    Capsule().stroke(StyleTheme.separator, lineWidth: 1)
                                )
                        }
                    }
                    .padding(.top, 4)
                }
                .frame(maxWidth: .infinity)
                .frame(height: 310)
                .background(StyleTheme.surface, in: RoundedRectangle(cornerRadius: StyleTheme.cornerLarge, style: .continuous))
                .overlay(
                    RoundedRectangle(cornerRadius: StyleTheme.cornerLarge, style: .continuous)
                        .stroke(StyleTheme.separator, lineWidth: 1)
                )
            }
        }
    }

    // MARK: - Preferences Card

    private var preferencesCard: some View {
        VStack(alignment: .leading, spacing: 18) {
            VStack(alignment: .leading, spacing: 10) {
                Text("气质偏好")
                    .font(.subheadline.weight(.semibold))
                    .foregroundStyle(StyleTheme.primaryText)

                LazyVGrid(columns: [GridItem(.flexible(), spacing: 8), GridItem(.flexible(), spacing: 8)], spacing: 8) {
                    ForEach(StyleGoal.allCases) { goal in
                        let isSelected = viewModel.selectedGoal == goal
                        Button {
                            Haptics.tap()
                            withAnimation(.snappy(duration: 0.2)) {
                                viewModel.selectedGoal = goal
                            }
                        } label: {
                            HStack(spacing: 6) {
                                Image(systemName: goal.iconName)
                                    .font(.caption.weight(.medium))
                                Text(goal.rawValue)
                                    .font(.subheadline.weight(.medium))
                            }
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 11)
                            .foregroundStyle(isSelected ? StyleTheme.actionForeground : StyleTheme.primaryText)
                            .background(
                                isSelected ? StyleTheme.actionBackground : StyleTheme.surfaceElevated,
                                in: RoundedRectangle(cornerRadius: StyleTheme.cornerSmall, style: .continuous)
                            )
                            .overlay(
                                RoundedRectangle(cornerRadius: StyleTheme.cornerSmall, style: .continuous)
                                    .stroke(isSelected ? Color.clear : StyleTheme.separator, lineWidth: 1)
                            )
                        }
                    }
                }
            }

            Divider()

            VStack(alignment: .leading, spacing: 10) {
                HStack {
                    Text("改变幅度")
                        .font(.subheadline.weight(.semibold))
                        .foregroundStyle(StyleTheme.primaryText)
                    Spacer()
                    Text(StyleCatalog.strengthLabels[viewModel.strength] ?? "\(viewModel.strength)/5")
                        .font(.caption.weight(.medium))
                        .foregroundStyle(StyleTheme.secondaryText)
                }

                HStack(spacing: 8) {
                    ForEach(1...5, id: \.self) { level in
                        let isSelected = viewModel.strength == level
                        Button {
                            Haptics.tap()
                            withAnimation(.snappy(duration: 0.2)) {
                                viewModel.strength = level
                            }
                        } label: {
                            Text("\(level)")
                                .font(.subheadline.weight(.semibold))
                                .frame(maxWidth: .infinity)
                                .padding(.vertical, 10)
                                .foregroundStyle(isSelected ? StyleTheme.actionForeground : StyleTheme.primaryText)
                                .background(
                                    isSelected ? StyleTheme.actionBackground : StyleTheme.surfaceElevated,
                                    in: RoundedRectangle(cornerRadius: 10, style: .continuous)
                                )
                                .overlay(
                                    RoundedRectangle(cornerRadius: 10, style: .continuous)
                                        .stroke(isSelected ? Color.clear : StyleTheme.separator, lineWidth: 1)
                                )
                        }
                    }
                }

                HStack {
                    Text("日常微调")
                    Spacer()
                    Text("适度焕新")
                    Spacer()
                    Text("先锋探索")
                }
                .font(.caption2)
                .foregroundStyle(StyleTheme.tertiaryText)
            }
        }
        .padding(18)
        .background(StyleTheme.surface, in: RoundedRectangle(cornerRadius: StyleTheme.cornerLarge, style: .continuous))
        .overlay(
            RoundedRectangle(cornerRadius: StyleTheme.cornerLarge, style: .continuous)
                .stroke(StyleTheme.separator, lineWidth: 1)
        )
    }

    // MARK: - Error Banner

    private func errorBanner(_ message: String) -> some View {
        HStack(alignment: .top, spacing: 10) {
            Image(systemName: "exclamationmark.triangle.fill")
                .font(.subheadline)
                .foregroundStyle(.orange)
            Text(message)
                .font(.footnote)
                .foregroundStyle(StyleTheme.primaryText)
                .fixedSize(horizontal: false, vertical: true)
            Spacer(minLength: 0)
        }
        .padding(14)
        .background(Color.orange.opacity(0.12), in: RoundedRectangle(cornerRadius: StyleTheme.cornerSmall, style: .continuous))
    }

    // MARK: - Bottom CTA Dock

    private var bottomActionDock: some View {
        VStack(spacing: 10) {
            if viewModel.selectedImage != nil {
                Button {
                    viewModel.startAnalysis()
                } label: {
                    HStack(spacing: 8) {
                        Text("开始风格分析")
                            .font(.headline)
                        Image(systemName: "arrow.right")
                            .font(.subheadline.weight(.semibold))
                    }
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 16)
                    .foregroundStyle(StyleTheme.actionForeground)
                    .background(StyleTheme.actionBackground, in: Capsule())
                }
            } else {
                PhotosPicker(selection: $photoPickerItem, matching: .images) {
                    HStack(spacing: 8) {
                        Image(systemName: "plus")
                            .font(.subheadline.weight(.bold))
                        Text("选择照片开始测试")
                            .font(.headline)
                    }
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 16)
                    .foregroundStyle(StyleTheme.actionForeground)
                    .background(StyleTheme.actionBackground, in: Capsule())
                }
            }

            HStack {
                Label("照片支持一键删除", systemImage: "lock.fill")
                    .font(.caption2)
                    .foregroundStyle(StyleTheme.tertiaryText)
                Spacer()
                Button {
                    viewModel.openDemoReport()
                } label: {
                    Text("先看示例报告 →")
                        .font(.caption.weight(.medium))
                        .foregroundStyle(StyleTheme.secondaryText)
                }
            }
            .padding(.horizontal, 4)
        }
        .padding(.horizontal, 20)
        .padding(.top, 12)
        .padding(.bottom, 16)
        .background(
            StyleTheme.canvas
                .overlay(alignment: .top) {
                    Divider().opacity(0.5)
                }
        )
    }
}
