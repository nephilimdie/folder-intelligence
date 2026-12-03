import AppKit
import SwiftUI

/// Opens the "Photos and people" window on the right tab, optionally with a photo to search.
final class PhotosWindowController: NSObject, NSWindowDelegate {
    let store: PhotosStore
    private let quickLook = QuickLookCoordinator()
    private lazy var window: PhotosWindow = makeWindow()

    init(store: PhotosStore) {
        self.store = store
        super.init()
    }

    func show(_ tab: PhotosStore.Tab, image: URL? = nil) {
        store.tab = tab
        if let image { store.load(image) }
        store.refreshPeople()
        NSApp.activate(ignoringOtherApps: true)
        if !window.isVisible { window.center() }
        window.makeKeyAndOrderFront(nil)
    }

    func preview(_ files: [FileHit], index: Int) {
        guard files.indices.contains(index) else { return }
        quickLook.toggle(urls: files.map(\.url), index: index)
    }

    private func makeWindow() -> PhotosWindow {
        let window = PhotosWindow(contentRect: NSRect(x: 0, y: 0, width: 1040, height: 720),
                                  styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView],
                                  backing: .buffered, defer: true)
        window.title = String(localized: "Photos and people")
        window.titlebarAppearsTransparent = true
        window.isReleasedWhenClosed = false
        window.minSize = NSSize(width: 820, height: 560)
        window.setFrameAutosaveName("PhotosAndPeople")
        window.quickLook = quickLook
        window.delegate = self
        window.contentView = NSHostingView(rootView: PhotosView(store: store, preview: { [weak self] files, index in
            self?.preview(files, index: index)
        }))
        return window
    }
}
