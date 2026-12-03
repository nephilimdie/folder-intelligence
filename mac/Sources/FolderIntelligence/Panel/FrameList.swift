import SwiftUI

/// The frames of the contact sheet, numbered like a film strip; the list follows the selection.
struct FrameList: View {
    @ObservedObject var store: SearchStore
    let open: (FileHit) -> Void
    let preview: () -> Void
    var minHeight: CGFloat = 0

    private static let rowHeight: CGFloat = 64
    private static let maxHeight: CGFloat = 400

    /// A content hint earns its place only when no other frame says the same thing.
    private func telling(_ hit: FileHit) -> Bool {
        guard let hint = hit.hint else { return false }
        return store.hits.filter { $0.hint == hint }.count == 1
    }

    static func height(rows: Int, minHeight: CGFloat) -> CGFloat {
        max(minHeight, min(CGFloat(rows) * rowHeight + 12, maxHeight))
    }

    var body: some View {
        ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(spacing: 0) {
                    ForEach(Array(store.hits.enumerated()), id: \.element.id) { index, hit in
                        FrameRow(hit: hit, number: index + 1, showsHint: telling(hit),
                                 selected: store.selection == index,
                                 select: { store.selection = index }, open: { open(hit) },
                                 preview: { store.selection = index; preview() },
                                 findPhoto: { store.openPhotos(.search, $0.url) })
                            .frame(height: Self.rowHeight)
                            .id(index)
                    }
                }
                .padding(.horizontal, 12)
                .padding(.vertical, 6)
            }
            .frame(height: Self.height(rows: store.hits.count, minHeight: minHeight))
            .onChange(of: store.selection) { _, selection in
                guard let selection else { return }
                withAnimation(.easeOut(duration: 0.15)) { proxy.scrollTo(selection) }
            }
        }
    }
}
