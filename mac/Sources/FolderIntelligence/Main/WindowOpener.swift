import SwiftUI

/// SwiftUI's "open the window" action, handed to the AppKit side (menu, Dock, panel, notifications)
/// by a view that is always alive: the menu bar icon. Asked before it arrives (at launch), the window
/// opens as soon as it does.
final class WindowOpener {
    static let shared = WindowOpener()
    static let mainID = "main"

    private var action: (() -> Void)?
    private var pending = false

    func register(_ action: @escaping () -> Void) {
        self.action = action
        if pending {
            pending = false
            action()
        }
    }

    func open() {
        if let action { action() } else { pending = true }
    }
}
