import SwiftUI

/// A face without a name yet: its portrait, how many photos, and "Who is it?" right under it.
struct GroupCard: View {
    @ObservedObject var store: PhotosStore
    let group: FaceGroupItem

    @State private var name = ""

    var body: some View {
        VStack(spacing: 8) {
            PortraitView(store: store, group: group.id, size: 92)
            Text(String(localized: "\(group.photos) photos"))
                .font(.system(size: 11.5, design: .monospaced))
                .foregroundStyle(Palette.muted)
            TextField(String(localized: "Who is it?"), text: $name)
                .textFieldStyle(.roundedBorder)
                .multilineTextAlignment(.center)
                .frame(width: 140)
                .onSubmit { store.name(group, name) }
        }
        .padding(.vertical, 6)
    }
}
