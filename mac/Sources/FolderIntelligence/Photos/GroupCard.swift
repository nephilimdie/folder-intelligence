import SwiftUI

/// A face without a name yet: its portrait (click to see its photos), how many photos, and "Name…"
/// that opens the name field (your contacts suggested as you type). Hiding the face shows on hover.
struct GroupCard: View {
    @ObservedObject var store: PhotosStore
    let group: FaceGroupItem
    @State private var naming = false
    @State private var hovering = false

    var body: some View {
        VStack(spacing: 6) {
            Button { store.show(group: group) } label: {
                PortraitView(store: store, group: group.id, size: 92)
            }
            .buttonStyle(.plain)
            .help(String(localized: "See the photos"))
            Text(String(localized: "\(group.photos) photos"))
                .font(.system(size: 11.5)).monospacedDigit()
                .foregroundStyle(Palette.muted)
            if naming {
                NameField(store: store, group: group)
            } else {
                Button(String(localized: "Name…")) { naming = true }
                    .buttonStyle(TintLink())
                    .font(.system(size: 12.5, weight: .medium))
                    .accessibilityLabel(Text(String(localized: "Give this face a name")))
            }
        }
        .padding(.vertical, 6)
        .contentShape(Rectangle())
        .onHover { hovering = $0 }
        .overlay(alignment: .topTrailing) {
            if hovering || naming {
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
        .accessibilityAction(named: Text(String(localized: "Hide this face"))) { store.ignore(group) }
    }
}
