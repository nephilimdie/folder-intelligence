import SwiftUI

/// The file you clicked, previewed by the Mac's own Quick Look (PDF pages, photos, documents), with
/// where it is and buttons to open it or show it in the Finder.
struct PreviewPane: View {
    let url: URL
    let close: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            HStack(alignment: .top, spacing: 8) {
                VStack(alignment: .leading, spacing: 2) {
                    Text(url.lastPathComponent)
                        .font(.system(size: 13, weight: .semibold)).foregroundStyle(Palette.ink)
                        .lineLimit(2).truncationMode(.middle)
                    Text(url.deletingLastPathComponent().path.replacingOccurrences(of: NSHomeDirectory(), with: "~"))
                        .font(.system(size: 11.5)).foregroundStyle(Palette.muted)
                        .lineLimit(1).truncationMode(.head)
                }
                Spacer(minLength: 4)
                Button(action: close) { Image(systemName: "xmark").font(.system(size: 11, weight: .semibold)) }
                    .buttonStyle(.plain)
                    .foregroundStyle(Palette.muted)
                    .keyboardShortcut(.cancelAction)
                    .help(String(localized: "Close the preview"))
                    .accessibilityLabel(Text(String(localized: "Close the preview")))
            }
            if FileManager.default.fileExists(atPath: url.path) {
                LoupeView(url: url)
                    .clipShape(RoundedRectangle(cornerRadius: 8, style: .continuous))
                    .overlay { RoundedRectangle(cornerRadius: 8, style: .continuous).strokeBorder(Palette.hairline) }
                HStack(spacing: 14) {
                    Button(String(localized: "Open")) { NSWorkspace.shared.open(url) }
                    Button(String(localized: "Show in Finder")) { NSWorkspace.shared.activateFileViewerSelecting([url]) }
                }
                .buttonStyle(.link)
                .font(.system(size: 12.5))
            } else {
                Text(String(localized: "This file is no longer here."))
                    .font(.system(size: 12.5)).foregroundStyle(Palette.muted)
                Spacer()
            }
        }
        .padding(16)
        .frame(width: 340)
        .frame(maxHeight: .infinity, alignment: .top)
        .overlay(alignment: .leading) { Rectangle().fill(Palette.hairline).frame(width: 1) }
    }
}
