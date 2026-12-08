import SwiftUI

/// The window: the sidebar on the left, the chosen section's page on the right.
struct MainView: View {
    @ObservedObject var navigator: Navigator
    let search: SearchStore
    let photos: PhotosStore
    let sorting: SortingStore
    let organize: OrganizeStore
    let preview: ([FileHit], Int) -> Void

    var body: some View {
        NavigationSplitView {
            SidebarView(navigator: navigator, search: search, sorting: sorting, organize: organize)
        } detail: {
            page
                .frame(minWidth: 0, maxWidth: .infinity, minHeight: 0, maxHeight: .infinity)
                .navigationTitle(navigator.section.title)
                .toolbar(removing: .title)   // every page draws its own large title
                .toolbarBackgroundVisibility(.hidden, for: .windowToolbar)   // the page reaches the top
        }
        .frame(minWidth: 960, minHeight: 620)
    }

    @ViewBuilder private var page: some View {
        switch navigator.section {
        case .search:
            SearchPage(store: search, preview: preview, findPhoto: { hit in
                photos.load(hit.url)
                navigator.section = .photos
            })
        case .photos:
            SectionPage(section: .photos) { PhotoSearchView(store: photos, preview: preview) }
        case .people:
            SectionPage(section: .people) { PeopleView(store: photos, preview: preview) }
                .onAppear(perform: photos.refreshPeople)
        case .contacts:
            ContactsPage(store: photos.addressBook, photos: photos)
        case .sorting:
            SectionPage(section: .sorting) { SortingView(store: sorting) }
        case .organize:
            SectionPage(section: .organize) {
                VStack(spacing: 0) { OrganizeBanner(store: organize); ProposalView(store: organize) }
            }
        case .talks:
            SectionPage(section: .talks) {
                VStack(spacing: 0) { OrganizeBanner(store: organize); TalksView(store: organize) }
            }
        case .history:
            SectionPage(section: .history) {
                VStack(spacing: 0) { OrganizeBanner(store: organize); HistoryView(store: organize) }
            }
            .onAppear(perform: organize.loadHistory)
        }
    }
}
