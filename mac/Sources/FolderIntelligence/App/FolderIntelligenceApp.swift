import SwiftUI

/// The app: one window with every section, a menu in the menu bar, Settings, and the floating quick
/// panel summoned with the global shortcut.
@main
struct FolderIntelligenceApp: App {
    @NSApplicationDelegateAdaptor(AppDelegate.self) private var delegate

    var body: some Scene {
        MenuBarExtra {
            ArrivalMenu(sorting: delegate.main.sorting, openPage: { delegate.main.show(.sorting) })
            MenuContent(store: delegate.store, preferences: delegate.preferences,
                        open: { delegate.panel.show() })
        } label: {
            MenuBarIcon(store: delegate.store, sorting: delegate.main.sorting)
        }
        Window("Folder Intelligence", id: WindowOpener.mainID) {
            delegate.main.view()
        }
        .defaultSize(width: 1240, height: 800)
        .windowToolbarStyle(.unified)
        .commands { AppCommands(main: delegate.main) }
        .defaultLaunchBehavior(.suppressed)
        Settings {
            SettingsView(store: delegate.store, preferences: delegate.preferences)
        }
    }
}
