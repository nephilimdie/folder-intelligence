import SwiftUI

/// The menu bar menu: open the sheet, see what the engine is doing, stop it, Settings, Quit.
struct MenuContent: View {
    @ObservedObject var store: SearchStore
    @ObservedObject var preferences: Preferences
    let open: () -> Void

    var body: some View {
        Button(String(localized: "Open Folder Intelligence")) { store.openWindow() }
        Button(String(localized: "Quick Search…"), action: open)
            .keyboardShortcut(preferences.shortcut.keyboardShortcut)
        Divider()
        Button(String(localized: "Search with a Photo…")) { store.openPhotos(.search, nil) }
        Button(String(localized: "People in Photos…")) { store.openPhotos(.people, nil) }
        Button(String(localized: "Put Files Away…")) { store.openSorting() }
        Button(String(localized: "Tidy Up Folders…")) { store.openOrganize(.organize) }
        Button(String(localized: "History of Changes…")) { store.openOrganize(.history) }
        Divider()
        Text(store.statusText)
        if let work = store.background {
            let percent = work.fraction.map { " · " + $0.formatted(.percent.precision(.fractionLength(0))) } ?? ""
            Text([work.label, work.count].compactMap { $0 }.joined(separator: " · ") + percent)
        }
        ForEach(store.runningJobs) { job in
            Button(String(localized: "Stop “\(job.title)”")) { store.cancel(job.id) }
        }
        if case .failed = store.status {
            Button(String(localized: "Restart engine")) { store.restartEngine() }
        }
        Divider()
        SettingsLink { Text(String(localized: "Settings…")) }
            .keyboardShortcut(",")
        Button(String(localized: "Quit Folder Intelligence")) { NSApp.terminate(nil) }
            .keyboardShortcut("q")
    }
}
