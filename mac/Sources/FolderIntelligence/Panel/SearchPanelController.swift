import AppKit
import Quartz
import SwiftUI

/// Shows the contact sheet over whatever app is in front, like Spotlight: in the upper third of the
/// screen with the pointer, gone when you click elsewhere or press esc.
final class SearchPanelController: NSObject, NSWindowDelegate {
    static let size = NSSize(width: 1176, height: 660)

    private let store: SearchStore
    private let quickLook = QuickLookCoordinator()
    private lazy var panel: SearchPanel = makePanel()

    init(store: SearchStore) {
        self.store = store
        super.init()
        quickLook.onClose = { [weak self] in self?.panel.makeKeyAndOrderFront(nil) }
        quickLook.onMove = { [weak self] step in self?.store.moveSelection(step) }
    }

    var isVisible: Bool { panel.isVisible }

    func toggle() {
        isVisible ? hide() : show()
    }

    func show() {
        position()
        NSApp.activate(ignoringOtherApps: true)
        panel.makeKeyAndOrderFront(nil)
        store.requestFocus()
        store.warm()
    }

    func hide() {
        guard panel.isVisible else { return }
        if QuickLookCoordinator.isVisible { QLPreviewPanel.shared().orderOut(nil) }
        panel.orderOut(nil)
        // give the keyboard back to the app that was in front, unless Settings is open
        let otherWindows = NSApp.windows.contains { $0.isVisible && $0 !== panel && $0.canBecomeMain }
        if !otherWindows { NSApp.hide(nil) }
    }

    func quickLookSelection() {
        guard let index = store.selection, !store.hits.isEmpty else { return }
        quickLook.toggle(urls: store.hits.map(\.url), index: index)
    }

    /// While the preview is open it shows the selected frame.
    func followSelection() {
        guard QuickLookCoordinator.isVisible, let index = store.selection, !store.hits.isEmpty else { return }
        quickLook.show(urls: store.hits.map(\.url), index: index)
    }

    func windowDidResignKey(_ notification: Notification) {
        // decided a moment later: when the preview opens it takes the keyboard just before it shows
        DispatchQueue.main.async { [weak self] in
            guard let self, !self.panel.isKeyWindow else { return }
            if QuickLookCoordinator.isVisible || NSApp.keyWindow is QLPreviewPanel { return }   // the loupe is open
            self.hide()
        }
    }

    private func makePanel() -> SearchPanel {
        let panel = SearchPanel(contentRect: NSRect(origin: .zero, size: Self.size),
                                styleMask: [.borderless, .fullSizeContentView],
                                backing: .buffered, defer: true)
        panel.isOpaque = false
        panel.backgroundColor = .clear
        panel.hasShadow = false   // the sheet draws its own, shaped to its rounded corners
        panel.level = .floating
        panel.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .transient]
        panel.isMovableByWindowBackground = true
        panel.hidesOnDeactivate = false
        panel.isReleasedWhenClosed = false
        panel.quickLook = quickLook
        panel.delegate = self
        let view = SearchView(store: store, hide: { [weak self] in self?.hide() },
                              quickLook: { [weak self] in self?.quickLookSelection() },
                              followSelection: { [weak self] in self?.followSelection() })
        panel.contentView = NSHostingView(rootView: view)
        return panel
    }

    private func position() {
        let mouse = NSEvent.mouseLocation
        let screen = NSScreen.screens.first { NSMouseInRect(mouse, $0.frame, false) } ?? NSScreen.main
        guard let frame = screen?.visibleFrame else { return }
        let top = frame.maxY - frame.height * 0.16
        panel.setFrameOrigin(NSPoint(x: frame.midX - Self.size.width / 2, y: top - Self.size.height))
    }
}
