import SwiftUI

/// The pop-up for files that just arrived in a watched folder: each with its preview, the proposed
/// folder and why, and the three answers. Nothing moves without a click.
struct ArrivalToast: View {
    @ObservedObject var store: SortingStore
    @ObservedObject var model: ArrivalToastModel
    let openPage: () -> Void
    let close: () -> Void

    /// The file in the window's preview, on the Put Away page.
    private func preview(_ arrival: Arrival) {
        store.previewed = arrival.current
        openPage()
    }

    private var arrivals: [Arrival] {
        model.ids.compactMap { id in store.arrivals.first { $0.id == id } }
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack(spacing: 8) {
                SectionTile(section: .sorting, size: 20)
                Text(arrivals.count == 1 ? String(localized: "A new file to put away")
                                         : String(localized: "\(arrivals.count) new files to put away"))
                    .font(.system(size: 13, weight: .semibold))
                Spacer()
                Button(action: close) { Image(systemName: "xmark").font(.system(size: 11, weight: .semibold)) }
                    .buttonStyle(.plain)
                    .foregroundStyle(Palette.muted)
                    .help(String(localized: "Close (the files stay in Put Away)"))
                    .accessibilityLabel(Text(String(localized: "Close")))
            }
            .padding(.horizontal, 14)
            .padding(.vertical, 10)
            Divider()
            ForEach(arrivals.prefix(3)) { arrival in
                row(arrival)
                Divider()
            }
            if arrivals.count > 3 {
                Button(String(localized: "And \(arrivals.count - 3) more in Put Away…"), action: openPage)
                    .buttonStyle(TintLink())
                    .font(.system(size: 12))
                    .padding(12)
            }
        }
        .frame(width: 380)
        .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 14, style: .continuous))
        .overlay { RoundedRectangle(cornerRadius: 14, style: .continuous).strokeBorder(Palette.cardEdge) }
        .tint(AppSection.sorting.tint)
    }

    private func row(_ arrival: Arrival) -> some View {
        HStack(alignment: .top, spacing: 12) {
            Button { preview(arrival) } label: {
                ThumbnailView(url: arrival.current, size: CGSize(width: 96, height: 112))
                    .frame(width: 44, height: 52)
            }
            .buttonStyle(.plain)
            .help(String(localized: "Preview"))
            VStack(alignment: .leading, spacing: 5) {
                Text(arrival.url.lastPathComponent)
                    .font(.system(size: 13, weight: .semibold))
                    .lineLimit(1)
                    .truncationMode(.middle)
                if case .moved(let destination, _) = arrival.state {
                    Label(String(localized: "Moved to \(FolderTrail.steps(of: destination.deletingLastPathComponent()).joined(separator: " › "))"),
                          systemImage: "checkmark.circle.fill")
                        .font(.system(size: 12))
                        .foregroundStyle(.tint)
                } else if let best = arrival.choices.first {
                    FolderTrail(url: best.url)
                    if !best.reason.isEmpty {
                        Text(best.reason).font(.system(size: 11.5)).foregroundStyle(Palette.muted).lineLimit(2)
                    }
                    HStack(spacing: 8) {
                        Button(String(localized: "Move Here")) { store.move(arrival, to: best.url) }
                            .buttonStyle(FilledTint())
                        Button(String(localized: "Other…")) { openPage() }
                        Button(String(localized: "Leave")) { store.dismiss(arrival) }
                    }
                    .controlSize(.small)
                    .disabled(arrival.state == .moving)
                    .padding(.top, 2)
                }
            }
        }
        .padding(12)
    }
}
