import AppKit
import SwiftUI

/// Opens the "Tidy up" window on the proposal or on the history.
final class OrganizeWindowController: NSObject {
    let store: OrganizeStore
    private lazy var window: NSWindow = makeWindow()

    init(store: OrganizeStore) {
        self.store = store
        super.init()
    }

    func show(_ tab: OrganizeStore.Tab, folder: URL? = nil) {
        store.tab = tab
        if let folder { store.choose(folder) }
        store.loadHistory()
        store.loadTalks()
        NSApp.activate(ignoringOtherApps: true)
        if !window.isVisible { window.center() }
        window.makeKeyAndOrderFront(nil)
    }

    private func makeWindow() -> NSWindow {
        let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1000, height: 700),
                              styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView],
                              backing: .buffered, defer: true)
        window.title = String(localized: "Tidy up folders")
        window.titlebarAppearsTransparent = true
        window.isReleasedWhenClosed = false
        window.minSize = NSSize(width: 820, height: 540)
        window.setFrameAutosaveName("TidyUpFolders")
        window.contentView = NSHostingView(rootView: OrganizeView(store: store))
        return window
    }
}
