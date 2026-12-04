import SwiftUI

/// The tray: drop zone on top, the files with their proposals, the watched folders at the bottom.
struct SortingView: View {
    @ObservedObject var store: SortingStore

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
            DropZone(compact: !store.arrivals.isEmpty, choose: chooseFiles, dropped: store.add)
                .padding(.horizontal, 16)
                .padding(.top, 16)
                .padding(.bottom, 12)
            if !store.arrivals.isEmpty {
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
            } else {
                Spacer(minLength: 0)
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
