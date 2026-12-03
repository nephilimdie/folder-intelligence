import SwiftUI

/// Two things, one window: search with a photo, and the people in your photos.
struct PhotosView: View {
    @ObservedObject var store: PhotosStore
    let preview: ([FileHit], Int) -> Void

    var body: some View {
        VStack(spacing: 0) {
            Picker("", selection: $store.tab) {
                Text(String(localized: "Search with a photo")).tag(PhotosStore.Tab.search)
                Text(String(localized: "People")).tag(PhotosStore.Tab.people)
            }
            .pickerStyle(.segmented)
            .labelsHidden()
            .frame(width: 320)
            .padding(.top, 14)
            .padding(.bottom, 12)
            FilmStrip()
            switch store.tab {
            case .search: PhotoSearchView(store: store, preview: preview)
            case .people: PeopleView(store: store, preview: preview)
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Palette.paper)
    }
}
