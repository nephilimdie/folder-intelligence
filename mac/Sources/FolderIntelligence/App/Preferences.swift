import Foundation

/// User choices kept in UserDefaults (nothing sensitive: the shortcut and the engine path).
final class Preferences: ObservableObject {
    private static let shortcutKey = "shortcut"
    private static let dockKey = "showInDock"

    @Published var shortcut: Shortcut {
        didSet { UserDefaults.standard.set(shortcut.rawValue, forKey: Self.shortcutKey) }
    }
    /// The app's icon in the Dock (click: search; right click: photos and people). Off: menu bar only.
    @Published var showInDock: Bool {
        didSet { UserDefaults.standard.set(showInDock, forKey: Self.dockKey) }
    }
    /// False when another app already owns the chosen shortcut.
    @Published var shortcutAvailable = true

    init() {
        let saved = UserDefaults.standard.string(forKey: Self.shortcutKey) ?? ""
        shortcut = Shortcut(rawValue: saved) ?? .controlOptionSpace
        showInDock = UserDefaults.standard.object(forKey: Self.dockKey) as? Bool ?? true
    }
}
