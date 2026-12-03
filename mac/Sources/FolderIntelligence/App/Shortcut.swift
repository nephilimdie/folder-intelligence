import Carbon
import SwiftUI

/// The global shortcuts offered in Settings (Spotlight keeps ⌘Space).
enum Shortcut: String, CaseIterable, Identifiable {
    case controlOptionSpace, optionSpace, shiftCommandSpace

    var id: String { rawValue }

    var label: String {
        switch self {
        case .controlOptionSpace: return "⌃⌥Space"
        case .optionSpace: return "⌥Space"
        case .shiftCommandSpace: return "⇧⌘Space"
        }
    }

    var keyCode: UInt32 { UInt32(kVK_Space) }

    var carbonModifiers: UInt32 {
        switch self {
        case .controlOptionSpace: return UInt32(controlKey | optionKey)
        case .optionSpace: return UInt32(optionKey)
        case .shiftCommandSpace: return UInt32(shiftKey | cmdKey)
        }
    }

    /// Shown next to "Search Your Files…" in the menu bar menu.
    var keyboardShortcut: KeyboardShortcut {
        switch self {
        case .controlOptionSpace: return KeyboardShortcut(.space, modifiers: [.control, .option])
        case .optionSpace: return KeyboardShortcut(.space, modifiers: [.option])
        case .shiftCommandSpace: return KeyboardShortcut(.space, modifiers: [.shift, .command])
        }
    }
}
