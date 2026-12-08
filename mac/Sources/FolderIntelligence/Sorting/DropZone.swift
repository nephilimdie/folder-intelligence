import SwiftUI

/// The slim strip above the files on the tray: drop more files here, or choose them.
struct DropZone: View {
    let choose: () -> Void
    let dropped: ([URL]) -> Void
    @State private var targeted = false

    var body: some View {
        HStack(spacing: 4) {
            Image(systemName: "tray.and.arrow.down").foregroundStyle(Palette.muted)
            Text(String(localized: "Drop a file here, or"))
                .foregroundStyle(Palette.ink)
            Button(String(localized: "choose one…"), action: choose)
                .buttonStyle(TintLink())
        }
        .font(.system(size: 13.5))
        .frame(maxWidth: .infinity)
        .padding(.vertical, 10)
        .padding(.horizontal, 20)
        .background(targeted ? Palette.hover : .clear, in: RoundedRectangle(cornerRadius: 12, style: .continuous))
        .overlay {
            RoundedRectangle(cornerRadius: 12, style: .continuous)
                .strokeBorder(targeted ? Palette.ink : Palette.hairline, style: StrokeStyle(lineWidth: 1, dash: [5, 4]))
        }
        .dropDestination(for: URL.self) { urls, _ in
            let files = urls.filter(\.isFileURL)
            dropped(files)
            return !files.isEmpty
        } isTargeted: { targeted = $0 }
        .animation(.easeOut(duration: 0.15), value: targeted)
    }
}
