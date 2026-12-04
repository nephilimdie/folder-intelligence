import AppKit
import Quartz

/// Feeds the found files to the system Quick Look panel (the loupe on the contact sheet).
final class QuickLookCoordinator: NSObject, QLPreviewPanelDataSource, QLPreviewPanelDelegate {
    var urls: [URL] = []
    var onClose: () -> Void = {}
    /// ↑ ↓ pressed inside the preview: move the selection on the sheet.
    var onMove: (Int) -> Void = { _ in }

    /// Opens the preview on that file; the same file again (space, the eye) closes it.
    func toggle(urls: [URL], index: Int) {
        guard let panel = QLPreviewPanel.shared() else { return }
        if panel.isVisible && self.urls == urls && panel.currentPreviewItemIndex == index {
            panel.orderOut(nil)
            onClose()
            return
        }
        show(urls: urls, index: index)
    }

    func show(urls: [URL], index: Int) {
        guard let panel = QLPreviewPanel.shared() else { return }
        self.urls = urls
        if panel.dataSource == nil {   // a window with no preview controller of its own (the main window)
            panel.dataSource = self
            panel.delegate = self
        }
        if !panel.isVisible { panel.makeKeyAndOrderFront(nil) }
        panel.reloadData()
        panel.currentPreviewItemIndex = index
    }

    func previewPanel(_ panel: QLPreviewPanel!, handle event: NSEvent!) -> Bool {
        guard event.type == .keyDown else { return false }
        switch event.keyCode {
        case 125: onMove(1); return true    // ↓
        case 126: onMove(-1); return true   // ↑
        default: return false
        }
    }

    static var isVisible: Bool {
        QLPreviewPanel.sharedPreviewPanelExists() && QLPreviewPanel.shared().isVisible
    }

    func numberOfPreviewItems(in panel: QLPreviewPanel!) -> Int { urls.count }

    func previewPanel(_ panel: QLPreviewPanel!, previewItemAt index: Int) -> QLPreviewItem! {
        urls[index] as NSURL
    }

    func windowWillClose(_ notification: Notification) {
        onClose()
    }
}
