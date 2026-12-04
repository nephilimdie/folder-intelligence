import SwiftUI

/// The menu bar commands of the window: a new search (⌘N), go to the search field (⌘F), the previous
/// and next search (⌘[ ⌘]), and every section (⌘1…⌘7) in the View menu.
struct AppCommands: Commands {
    let main: MainWindowController

    var body: some Commands {
        CommandGroup(replacing: .newItem) {
            Button(String(localized: "New Search")) { main.newSearch() }
                .keyboardShortcut("n")
        }
        CommandMenu(String(localized: "Search")) {
            Button(String(localized: "Go to the Search Field")) { main.focusSearch() }
                .keyboardShortcut("f")
            Divider()
            Button(String(localized: "Previous Search")) { main.search.openAdjacent(1) }
                .keyboardShortcut("[")
            Button(String(localized: "Next Search")) { main.search.openAdjacent(-1) }
                .keyboardShortcut("]")
        }
        CommandGroup(after: .sidebar) {
            Divider()
            ForEach(Array(AppSection.allCases.enumerated()), id: \.element) { index, section in
                Button(section.title) { main.show(section) }
                    .keyboardShortcut(KeyEquivalent(Character("\(index + 1)")), modifiers: .command)
            }
        }
    }
}
