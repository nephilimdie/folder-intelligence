import Foundation

/// User choices kept in UserDefaults (nothing sensitive: the shortcut and the engine path).
final class Preferences: ObservableObject {
    private static let shortcutKey = "shortcut"

    @Published var shortcut: Shortcut {
        didSet { UserDefaults.standard.set(shortcut.rawValue, forKey: Self.shortcutKey) }
    }
    /// False when another app already owns the chosen shortcut.
    @Published var shortcutAvailable = true

    init() {
        let saved = UserDefaults.standard.string(forKey: Self.shortcutKey) ?? ""
        shortcut = Shortcut(rawValue: saved) ?? .controlOptionSpace
    }
}
