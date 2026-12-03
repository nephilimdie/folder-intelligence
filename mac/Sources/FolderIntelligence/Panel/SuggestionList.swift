import SwiftUI

/// The empty sheet: a few things worth asking, and what can be dropped on it.
struct SuggestionList: View {
    @ObservedObject var store: SearchStore
    @State private var hovered: String?

    private var examples: [String] {
        [String(localized: "my most recent CV"),
         String(localized: "invoices from this year"),
         String(localized: "voice notes from this week"),
         String(localized: "duplicates in Downloads")]
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 2) {
            ForEach(examples, id: \.self) { example in
                Button { store.ask(example) } label: {
                    HStack(spacing: 12) {
                        Image(systemName: "arrow.turn.down.right")
                            .font(.system(size: 12, weight: .semibold))
                            .foregroundStyle(Palette.frameNumber)
                            .frame(width: 32, alignment: .trailing)
                        Text(example)
                            .font(.system(size: 14))
                            .foregroundStyle(Palette.ink)
                        Spacer()
                    }
                    .padding(.vertical, 8)
                    .padding(.horizontal, 10)
                    .background(hovered == example ? Palette.hover : .clear,
                                in: RoundedRectangle(cornerRadius: 10, style: .continuous))
                    .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .onHover { hovered = $0 ? example : nil }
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
            Text(String(localized: "Drop a photo to find where else it is, or a folder to search inside it."))
                .font(.system(size: 12))
                .foregroundStyle(Palette.muted)
                .padding(.horizontal, 54)
                .padding(.top, 8)
        }
        .padding(.horizontal, 12)
        .padding(.vertical, 10)
    }
}
