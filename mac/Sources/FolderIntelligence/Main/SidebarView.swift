import SwiftUI

/// The window's sidebar: the sections with their colour tiles and counts, and the background work at
/// the bottom with its exact progress.
struct SidebarView: View {
    @ObservedObject var navigator: Navigator
    @ObservedObject var search: SearchStore
    @ObservedObject var photos: PhotosStore
    @ObservedObject var sorting: SortingStore
    @ObservedObject var organize: OrganizeStore

    var body: some View {
        VStack(spacing: 0) {
            List(selection: Binding(get: { navigator.section }, set: { if let section = $0 { navigator.section = section } })) {
                Section {
                    ForEach(AppSection.allCases) { section in
                        Label { Text(section.title) } icon: { SectionTile(section: section) }
                            .badge(count(section))
                            .tag(section)
                    }
                }
            }
            .listStyle(.sidebar)
            // below the list, not over it: the AI note can be several lines tall
            VStack(alignment: .leading, spacing: 10) {
                LocalAIRow(ai: search.localAI)
                BackgroundStatus(store: search)
            }
            .padding(12)
            .animation(.easeOut(duration: 0.2), value: search.localAI.isOff)
        }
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
