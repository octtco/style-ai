import SwiftUI

struct HistorySheetView: View {
    @EnvironmentObject private var viewModel: StyleAppViewModel
    @Environment(\.dismiss) private var dismiss

    private static let dateFormatter: DateFormatter = {
        let formatter = DateFormatter()
        formatter.dateFormat = "MM-dd HH:mm"
        return formatter
    }()

    var body: some View {
        NavigationStack {
            Group {
                if viewModel.history.isEmpty {
                    ContentUnavailableView(
                        "暂无历史报告",
                        systemImage: "clock.arrow.circlepath",
                        description: Text("完成一次风格分析后，报告会自动保存在这里。")
                    )
                } else {
                    List {
                        ForEach(viewModel.history) { record in
                            Button {
                                viewModel.openHistoryRecord(record)
                            } label: {
                                HStack(spacing: 14) {
                                    thumbnailView(for: record)

                                    VStack(alignment: .leading, spacing: 4) {
                                        Text(record.primaryStyleName)
                                            .font(.headline)
                                            .foregroundStyle(StyleTheme.primaryText)

                                        Text("\(record.goal) · 改变幅度 \(record.strength)/5")
                                            .font(.caption)
                                            .foregroundStyle(StyleTheme.secondaryText)

                                        Text(Self.dateFormatter.string(from: record.savedAt))
                                            .font(.caption2)
                                            .foregroundStyle(StyleTheme.tertiaryText)
                                    }

                                    Spacer()

                                    Image(systemName: "chevron.right")
                                        .font(.caption.weight(.semibold))
                                        .foregroundStyle(StyleTheme.tertiaryText)
                                }
                                .padding(.vertical, 4)
                            }
                        }
                        .onDelete { offsets in
                            for idx in offsets {
                                viewModel.deleteHistoryRecord(viewModel.history[idx])
                            }
                        }
                    }
                    .listStyle(.insetGrouped)
                }
            }
            .navigationTitle("历史报告")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("完成") {
                        dismiss()
                    }
                }
            }
        }
    }

    @ViewBuilder
    private func thumbnailView(for record: HistoryRecord) -> some View {
        if let data = record.thumbnailData, let uiImage = UIImage(data: data) {
            Image(uiImage: uiImage)
                .resizable()
                .scaledToFill()
                .frame(width: 52, height: 64)
                .clipShape(RoundedRectangle(cornerRadius: 10, style: .continuous))
        } else {
            RoundedRectangle(cornerRadius: 10, style: .continuous)
                .fill(StyleTheme.surface)
                .frame(width: 52, height: 64)
                .overlay(
                    Image(systemName: "person.crop.rectangle")
                        .foregroundStyle(StyleTheme.tertiaryText)
                )
        }
    }
}
