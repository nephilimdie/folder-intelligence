import AppKit

/// A borderless floating panel that takes clicks without activating the app (the pop-up's buttons
/// work while you keep typing in another app).
final class ToastPanel: NSPanel {
    override var canBecomeKey: Bool { true }
    override var canBecomeMain: Bool { false }
}
