import SwiftUI

/// A person's photo, large, with their face circled: to see who the face found is.
/// ← → move through the photos, ↵ opens it, esc closes.
struct FacePreview: View {
    let files: [FileHit]
    @Binding var index: Int?

    var body: some View {
        if let index, files.indices.contains(index) {
            let file = files[index]
            VStack(spacing: 0) {
                HStack(spacing: 12) {
                    Text(file.name)
                        .font(.system(size: 13, weight: .semibold))
                        .foregroundStyle(Palette.ink)
                        .lineLimit(1)
                        .truncationMode(.middle)
                    Text("\(index + 1) / \(files.count)")
                        .font(.system(size: 11.5, design: .monospaced))
                        .foregroundStyle(Palette.muted)
                    Spacer()
                    Button { move(-1) } label: { Image(systemName: "chevron.left") }
                        .keyboardShortcut(.leftArrow, modifiers: [])
                        .disabled(index == 0)
                    Button { move(1) } label: { Image(systemName: "chevron.right") }
                        .keyboardShortcut(.rightArrow, modifiers: [])
                        .disabled(index == files.count - 1)
                    Button(String(localized: "Open")) { FileActions.open(file) }
                        .keyboardShortcut(.defaultAction)
                    Button(String(localized: "Close")) { self.index = nil }
                        .keyboardShortcut(.cancelAction)
                }
                .padding(14)
                photo(file)
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
                    .padding([.horizontal, .bottom], 14)
            }
            .frame(width: 960, height: 700)
            .background(Palette.paper)
        }
    }

    @ViewBuilder
    private func photo(_ file: FileHit) -> some View {
        if let image = NSImage(contentsOf: file.url) {
            Image(nsImage: image)
                .resizable()
                .aspectRatio(contentMode: .fit)
                .overlay { FaceMarks(rects: file.faceRects) }
        } else {
            Text(String(localized: "This photo cannot be shown here.")).foregroundStyle(Palette.muted)
        }
    }

    private func move(_ step: Int) {
        guard let index else { return }
        self.index = min(max(index + step, 0), files.count - 1)
    }
}
