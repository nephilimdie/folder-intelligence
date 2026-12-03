import SwiftUI

/// A face without a name yet: its portrait (click to see its photos), how many photos, and
/// "Who is it?" right under it, with your contacts suggested as you type.
struct GroupCard: View {
    @ObservedObject var store: PhotosStore
    let group: FaceGroupItem

    var body: some View {
        VStack(spacing: 8) {
            Button { store.show(group: group) } label: {
                PortraitView(store: store, group: group.id, size: 92)
            }
            .buttonStyle(.plain)
            .help(String(localized: "See the photos"))
            Button { store.show(group: group) } label: {
                Text(String(localized: "\(group.photos) photos"))
                    .font(.system(size: 11.5, design: .monospaced))
                    .underline()
            }
            .buttonStyle(.plain)
            .foregroundStyle(Palette.muted)
            NameField(store: store, group: group)
        }
        .padding(.vertical, 6)
        .overlay(alignment: .topTrailing) {
            Button { store.ignore(group) } label: {
                Image(systemName: "xmark.circle.fill")
                    .font(.system(size: 16))
                    .symbolRenderingMode(.hierarchical)
            }
            .buttonStyle(.plain)
            .foregroundStyle(Palette.muted)
            .help(String(localized: "Hide this face: wrong or not recognisable (you can undo it)."))
            .accessibilityLabel(Text(String(localized: "Hide this face")))
            .padding(.trailing, 14)
        }
    }
}
