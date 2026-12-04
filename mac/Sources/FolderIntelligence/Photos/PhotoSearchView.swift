import SwiftUI
import UniformTypeIdentifiers

/// Search with a photo: drop, paste or choose one; drag across it to search only a piece; Search.
struct PhotoSearchView: View {
    @ObservedObject var store: PhotosStore
    let preview: ([FileHit], Int) -> Void

    @State private var dropTargeted = false
    @State private var chosen: URL?

    var body: some View {
        Group {
            if store.reference == nil && store.results.isEmpty && !store.isSearching {
                dropZone.frame(maxWidth: 640, maxHeight: 420).padding(28)   // nothing yet: one place to start
            } else {
                columns
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .onDrop(of: [.fileURL, .image], isTargeted: $dropTargeted, perform: dropped)
        .onPasteCommand(of: [.fileURL, .image]) { providers in _ = dropped(providers) }
    }

    private var columns: some View {
        HStack(spacing: 0) {
            reference
                .frame(width: 380)
                .frame(maxHeight: .infinity)
                .overlay(alignment: .trailing) { Rectangle().fill(Palette.hairline).frame(width: 1) }
            found
                .frame(maxWidth: .infinity, maxHeight: .infinity)
            if let chosen {
                PreviewPane(url: chosen) { self.chosen = nil }
            }
        }
        .onChange(of: store.results) { chosen = nil }
    }

    // MARK: - The photo to search

    @ViewBuilder
    private var reference: some View {
        if let url = store.reference, let image = NSImage(contentsOf: url) {
            VStack(alignment: .leading, spacing: 12) {
                CropCanvas(image: image, crop: $store.crop)
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
                Text(store.crop == nil ? String(localized: "Drag across the photo to search only a piece of it.")
                                       : String(localized: "Searching only the selected piece."))
                    .font(.system(size: 12))
                    .foregroundStyle(Palette.muted)
                HStack {
                    Button(String(localized: "Other photo…"), action: choose)
                    if store.crop != nil {
                        Button(String(localized: "Whole photo")) { store.crop = nil }
                    }
                    Spacer()
                    if store.isSearching {
                        Button(String(localized: "Stop"), action: store.cancelSearch)
                    } else {
                        Button(String(localized: "Search"), action: store.search)
                            .buttonStyle(.borderedProminent)
                            .keyboardShortcut(.defaultAction)
                    }
                }
            }
            .padding(20)
        } else {
            dropZone
        }
    }

    private var dropZone: some View {
        VStack(spacing: 14) {
            Image(systemName: "photo.on.rectangle.angled")
                .font(.system(size: 34, weight: .light))
                .foregroundStyle(Palette.muted)
            Text(String(localized: "Drop a photo here"))
                .font(.system(size: 17, weight: .semibold))
                .foregroundStyle(Palette.ink)
            Text(String(localized: "Or paste one with ⌘V. You will find where it is, its copies and crops, and the photos it was cut from."))
                .font(.system(size: 12.5))
                .foregroundStyle(Palette.muted)
                .multilineTextAlignment(.center)
                .frame(maxWidth: 260)
            Button(String(localized: "Choose a photo…"), action: choose)
                .buttonStyle(.borderedProminent)
                .controlSize(.large)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background {
            RoundedRectangle(cornerRadius: 14, style: .continuous)
                .strokeBorder(dropTargeted ? Palette.ink : Palette.hairline,
                              style: StrokeStyle(lineWidth: dropTargeted ? 2 : 1, dash: [6, 5]))
                .padding(20)
        }
    }

    // MARK: - What was found

    @ViewBuilder
    private var found: some View {
        if store.isSearching {
            VStack {
                WorkProgress(progress: store.progress)
                    .frame(maxWidth: 420)
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
        } else if !store.results.isEmpty {
            VStack(alignment: .leading, spacing: 0) {
                if let message = store.message {
                    Text(message).font(.system(size: 13)).foregroundStyle(Palette.muted)
                        .padding(.horizontal, 20).padding(.top, 16)
                }
                PhotoGrid(files: store.results, preview: preview, findPhoto: { store.load($0.url) },
                          onSelect: { chosen = $0.url })
            }
        } else {
            Text(store.message ?? String(localized: "The photos found will appear here."))
                .font(.system(size: 13))
                .foregroundStyle(Palette.muted)
                .multilineTextAlignment(.center)
                .padding(40)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
        }
    }

    // MARK: - Getting the photo

    private func choose() {
        let panel = NSOpenPanel()
        panel.allowedContentTypes = [.image]
        panel.allowsMultipleSelection = false
        panel.message = String(localized: "Choose the photo to search")
        if panel.runModal() == .OK, let url = panel.url { store.load(url) }
    }

    private func dropped(_ providers: [NSItemProvider]) -> Bool {
        guard let provider = providers.first else { return false }
        if provider.hasItemConformingToTypeIdentifier(UTType.fileURL.identifier) {
            _ = provider.loadObject(ofClass: URL.self) { url, _ in
                guard let url, UTType(filenameExtension: url.pathExtension)?.conforms(to: .image) == true else { return }
                DispatchQueue.main.async { store.load(url) }
            }
        } else if provider.canLoadObject(ofClass: NSImage.self) {
            _ = provider.loadObject(ofClass: NSImage.self) { image, _ in
                guard let image = image as? NSImage else { return }
                DispatchQueue.main.async { store.load(image: image) }
            }
        }
        return true
    }
}
