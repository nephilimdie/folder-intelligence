import SwiftUI

/// Menu bar app: no Dock icon (LSUIElement), a menu in the menu bar, Settings, and the floating
/// search panel summoned with the global shortcut.
@main
struct FolderIntelligenceApp: App {
    @NSApplicationDelegateAdaptor(AppDelegate.self) private var delegate

    var body: some Scene {
        MenuBarExtra {
            MenuContent(store: delegate.store, preferences: delegate.preferences,
                        open: { delegate.panel.show() })
        } label: {
            MenuBarIcon(store: delegate.store)
        }
        Settings {
            SettingsView(store: delegate.store, preferences: delegate.preferences)
        }
    }
}
