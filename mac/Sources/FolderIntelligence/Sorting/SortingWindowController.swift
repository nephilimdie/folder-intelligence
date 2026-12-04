import AppKit
import SwiftUI

/// The tray as a small floating panel: it stays above your windows so you can drop files from the
/// Finder or the browser onto it, and does not take over the app.
final class SortingWindowController: NSObject {
    let store: SortingStore
    private lazy var window: NSPanel = makeWindow()

    init(store: SortingStore) {
        self.store = store
        super.init()
    }

    var isVisible: Bool { window.isVisible }

    func show(adding files: [URL] = []) {
        store.add(files)
        NSApp.activate(ignoringOtherApps: true)
        if !window.isVisible && !window.setFrameUsingName("SortingTray") { position() }
        window.makeKeyAndOrderFront(nil)
    }

    /// First time: at the right edge of the screen, where a tray sits.
    private func position() {
        guard let screen = NSScreen.main?.visibleFrame else { return window.center() }
        let size = window.frame.size
        window.setFrameOrigin(NSPoint(x: screen.maxX - size.width - 24, y: screen.maxY - size.height - 24))
    }

    private func makeWindow() -> NSPanel {
        let panel = NSPanel(contentRect: NSRect(x: 0, y: 0, width: 420, height: 560),
                            styleMask: [.titled, .closable, .resizable, .utilityWindow, .fullSizeContentView],
                            backing: .buffered, defer: true)
        panel.title = String(localized: "Put Files Away")
        panel.titlebarAppearsTransparent = true
        panel.isFloatingPanel = true
        panel.hidesOnDeactivate = false
        panel.becomesKeyOnlyIfNeeded = true
        panel.isReleasedWhenClosed = false
        panel.collectionBehavior = [.fullScreenAuxiliary]
        panel.minSize = NSSize(width: 380, height: 360)
        panel.setFrameAutosaveName("SortingTray")
        panel.contentView = NSHostingView(rootView: SortingView(store: store))
        return panel
    }
}
