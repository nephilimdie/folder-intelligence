import SwiftUI

/// A face without a name yet: its portrait (click to see its photos) and how many photos. Pointing at
/// it shows "Name…", which opens the name field (your contacts suggested as you type), and Hide.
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
                // one link per face, shown on the face you point at: a wall of identical links said nothing
                Button(String(localized: "Name…")) { naming = true }
                    .buttonStyle(TintLink())
                    .font(.system(size: 12.5, weight: .medium))
                    .opacity(hovering ? 1 : 0)
                    .accessibilityHidden(true)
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
        .animation(.easeOut(duration: 0.12), value: hovering)
        .accessibilityAction(named: Text(String(localized: "Give this face a name"))) { naming = true }
        .accessibilityAction(named: Text(String(localized: "Hide this face"))) { store.ignore(group) }
    }
}
