import SwiftUI

/// The empty quick panel: your recent searches first (the same ones as in the window, opened there
/// with their refinements), then what you can ask, and the photo and people doors.
struct SuggestionList: View {
    @ObservedObject var store: SearchStore
    @State private var hovered: String?

    /// This session's searches, then the earlier ones, four at most.
    private var recent: [(id: String, title: String, past: ThreadSummary?)] {
        let live = store.threads.map { (id: $0.id, title: $0.title, past: ThreadSummary?.none) }
        let earlier = store.pastThreads.filter { p in !store.threads.contains { $0.id == p.id } }
            .map { (id: $0.id, title: $0.title, past: Optional($0)) }
        return Array((live + earlier).prefix(4))
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 2) {
            ForEach(recent, id: \.id) { item in
                row(item.title, symbol: "clock.arrow.circlepath", key: item.id) {
                    if let past = item.past { store.resume(past) } else { store.open(item.id) }
                    store.openWindow()
                }
            }
            if !recent.isEmpty { Divider().padding(.vertical, 6).padding(.leading, 54) }
            ForEach(SearchExamples.all, id: \.self) { example in
                row(example, symbol: "magnifyingglass", key: example) { store.ask(example) }
            }
            HStack(spacing: 16) {
                Button { store.openPhotos(.search, nil) } label: {
                    Label(String(localized: "Search with a photo"), systemImage: "photo.on.rectangle.angled")
                }
                Button { store.openPhotos(.people, nil) } label: {
                    Label(String(localized: "People"), systemImage: "person.2")
                }
            }
            .buttonStyle(.borderless)
            .font(.system(size: 13))
            .foregroundStyle(Palette.ink)
            .padding(.horizontal, 54)
            .padding(.top, 10)
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 10)
        .onAppear(perform: store.loadPastThreads)
    }

    private func row(_ title: String, symbol: String, key: String, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            HStack(spacing: 12) {
                Image(systemName: symbol)
                    .font(.system(size: 12, weight: .semibold))
                    .foregroundStyle(Palette.faint)
                    .frame(width: 32, alignment: .trailing)
                Text(title)
                    .font(.system(size: 14))
                    .foregroundStyle(Palette.ink)
                    .lineLimit(1)
                Spacer()
            }
            .padding(.vertical, 8)
            .padding(.horizontal, 10)
            .background(hovered == key ? Palette.hover : .clear, in: RoundedRectangle(cornerRadius: 10, style: .continuous))
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .onHover { hovered = $0 ? key : nil }
    }
}
