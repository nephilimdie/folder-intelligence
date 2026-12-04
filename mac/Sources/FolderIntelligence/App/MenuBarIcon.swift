import SwiftUI

/// The menu bar icon: a tray with the number of files waiting to be put away, otherwise the app's
/// folder-and-magnifier (filled while the engine works). Being always on screen, it also hands the "open the window"
/// action to the rest of the app.
struct MenuBarIcon: View {
    @ObservedObject var store: SearchStore
    @ObservedObject var sorting: SortingStore
    @Environment(\.openWindow) private var openWindow

    var body: some View {
        Group {
            if sorting.waitingCount > 0 {
                HStack(spacing: 3) {
                    Image(systemName: "tray.and.arrow.down.fill")
                    Text("\(sorting.waitingCount)").monospacedDigit()
                }
            } else {
                Image(nsImage: MenuBarGlyph.image(working: store.isWorking))
            }
        }
        .accessibilityLabel(Text(sorting.waitingCount > 0
                                 ? String(localized: "Folder Intelligence: \(sorting.waitingCount) files to put away")
                                 : "Folder Intelligence"))
        .onAppear { WindowOpener.shared.register { openWindow(id: WindowOpener.mainID) } }
    }
}
