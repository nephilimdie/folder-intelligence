import SwiftUI

/// The window's sidebar: the sections with their colour tiles and counts, the questions asked in
/// this session, and the background work at the bottom with its exact progress.
struct SidebarView: View {
    @ObservedObject var navigator: Navigator
    @ObservedObject var search: SearchStore
    @ObservedObject var photos: PhotosStore
    @ObservedObject var sorting: SortingStore
    @ObservedObject var organize: OrganizeStore

    var body: some View {
        List(selection: Binding(get: { navigator.section }, set: { if let section = $0 { navigator.section = section } })) {
            Section {
                ForEach(AppSection.allCases) { section in
                    Label { Text(section.title) } icon: { SectionTile(section: section) }
                        .badge(count(section))
                        .tag(section)
                }
            }
            if !search.recent.isEmpty {
                Section(String(localized: "Recent questions")) {
                    ForEach(search.recent, id: \.self) { question in
                        Button { navigator.section = .search; search.ask(question) } label: {
                            Text(question).lineLimit(1).foregroundStyle(Palette.ink)
                        }
                        .buttonStyle(.plain)
                    }
                }
            }
        }
        .listStyle(.sidebar)
        .safeAreaInset(edge: .bottom) { BackgroundStatus(store: search).padding(12) }
        .navigationSplitViewColumnWidth(min: 210, ideal: 232, max: 300)
    }

    private func count(_ section: AppSection) -> Int {
        switch section {
        case .people: photos.people.count
        case .sorting: sorting.waitingCount
        case .talks: organize.talks.count
        default: 0
        }
    }
}
