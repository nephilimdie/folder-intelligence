import AppKit
import Quartz

/// The "Photos and people" window; like the search panel, it drives Quick Look for its files.
final class PhotosWindow: NSWindow {
    var quickLook: QuickLookCoordinator?

    override func acceptsPreviewPanelControl(_ panel: QLPreviewPanel!) -> Bool { true }

    override func beginPreviewPanelControl(_ panel: QLPreviewPanel!) {
        panel.dataSource = quickLook
        panel.delegate = quickLook
    }

    override func endPreviewPanelControl(_ panel: QLPreviewPanel!) {
        panel.dataSource = nil
        panel.delegate = nil
    }
}
