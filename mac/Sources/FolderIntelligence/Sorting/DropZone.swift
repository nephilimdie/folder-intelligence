import SwiftUI

/// Where you drop files to put them away. Large and explained while the tray is empty, a slim
/// strip once files are on it.
struct DropZone: View {
    let compact: Bool
    let choose: () -> Void
    let dropped: ([URL]) -> Void
    @State private var targeted = false

    var body: some View {
        VStack(spacing: compact ? 0 : 10) {
            if !compact {
                Image(systemName: "tray.and.arrow.down")
                    .font(.system(size: 26, weight: .light))
                    .foregroundStyle(Palette.muted)
            }
            HStack(spacing: 4) {
                if compact {
                    Image(systemName: "tray.and.arrow.down").foregroundStyle(Palette.muted)
                }
                Text(String(localized: "Drop a file here, or"))
                    .foregroundStyle(Palette.ink)
                Button(String(localized: "choose one…"), action: choose)
                    .buttonStyle(.link)
            }
            .font(.system(size: 13.5))
            if !compact {
                Text(String(localized: "I propose where to put it, among the folders where you already keep similar files."))
                    .font(.system(size: 12.5))
                    .foregroundStyle(Palette.muted)
                    .multilineTextAlignment(.center)
                    .fixedSize(horizontal: false, vertical: true)
            }
        }
        .frame(maxWidth: .infinity)
        .padding(.vertical, compact ? 10 : 28)
        .padding(.horizontal, 20)
        .background(targeted ? Palette.hover : .clear, in: RoundedRectangle(cornerRadius: 12, style: .continuous))
        .overlay {
            RoundedRectangle(cornerRadius: 12, style: .continuous)
                .strokeBorder(targeted ? Palette.ink : Palette.rim, style: StrokeStyle(lineWidth: 1, dash: [5, 4]))
        }
        .dropDestination(for: URL.self) { urls, _ in
            let files = urls.filter(\.isFileURL)
            dropped(files)
            return !files.isEmpty
        } isTargeted: { targeted = $0 }
        .animation(.easeOut(duration: 0.15), value: targeted)
    }
}
