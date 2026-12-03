import SwiftUI

/// The menu bar icon: a strip of film, filled while the engine works.
struct MenuBarIcon: View {
    @ObservedObject var store: SearchStore

    var body: some View {
        Image(systemName: store.isWorking ? "film.fill" : "film")
            .accessibilityLabel(Text("Folder Intelligence"))
    }
}
