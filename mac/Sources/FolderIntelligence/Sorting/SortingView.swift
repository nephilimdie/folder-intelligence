import SwiftUI

/// The tray: the files with their proposals (a drop strip on top), or an empty page that takes the
/// drop; the watched folders at the bottom.
struct SortingView: View {
    @ObservedObject var store: SortingStore
    @State private var trayTargeted = false

    var body: some View {
        HStack(spacing: 0) {
            tray
            if let url = store.previewed {
                PreviewPane(url: url) { store.previewed = nil }
            }
        }
        .background(Palette.paper)
    }

    private var tray: some View {
        VStack(spacing: 0) {
            if !store.arrivals.isEmpty {
                DropZone(choose: chooseFiles, dropped: store.add)
                    .padding(.horizontal, 16)
                    .padding(.top, 16)
                    .padding(.bottom, 12)
                Rectangle().fill(Palette.hairline).frame(height: 1)
                ScrollView {
                    LazyVStack(spacing: 0) {
                        ForEach(store.arrivals) { arrival in
                            ArrivalCard(arrival: arrival, store: store)
                        }
                    }
                }
                if store.arrivals.contains(where: \.isDone) {
                    HStack {
                        Spacer()
                        Button(String(localized: "Clear Moved Files"), action: store.clearDone)
                            .buttonStyle(TintLink())
                            .font(.system(size: 12))
                    }
                    .padding(.horizontal, 16)
                    .padding(.vertical, 6)
                }
            } else {   // nothing on the tray: the empty page every section uses, and all of it takes the drop
                EmptyPage(title: String(localized: "Nothing to sort"), symbol: "tray.and.arrow.down",
                          message: String(localized: "New files from the watched folders below arrive here. You can also drop one."),
                          action: String(localized: "Choose files…"), perform: chooseFiles, targeted: trayTargeted)
                    .dropDestination(for: URL.self) { urls, _ in
                        let files = urls.filter(\.isFileURL)
                        store.add(files)
                        return !files.isEmpty
                    } isTargeted: { trayTargeted = $0 }
            }
            Rectangle().fill(Palette.hairline).frame(height: 1)
            WatchedFoldersBar(store: store)
        }
        .frame(minWidth: 380, minHeight: 360)
        .background(Palette.paper)
    }

    private func chooseFiles() {
        let panel = NSOpenPanel()
        panel.canChooseFiles = true
        panel.canChooseDirectories = false
        panel.allowsMultipleSelection = true
        panel.prompt = String(localized: "Propose a Place")
        panel.directoryURL = FileManager.default.urls(for: .downloadsDirectory, in: .userDomainMask).first
        guard panel.runModal() == .OK else { return }
        store.add(panel.urls)
    }
}
