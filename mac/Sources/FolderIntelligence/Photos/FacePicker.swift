import SwiftUI

/// Choose the reference photo of a person among their clearest faces.
struct FacePicker: View {
    @ObservedObject var store: PhotosStore
    let person: PersonItem

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(String(localized: "Choose the reference photo"))
                .font(.system(size: 13, weight: .semibold))
            if store.personFaces.isEmpty {
                ProgressView().frame(maxWidth: .infinity)
            }
            LazyVGrid(columns: Array(repeating: GridItem(.fixed(72), spacing: 10), count: 4), spacing: 10) {
                ForEach(Array(store.personFaces.enumerated()), id: \.element.face) { index, item in
                    Button { store.setPortrait(person, face: item.face) } label: {
                        Image(nsImage: item.image)
                            .resizable()
                            .aspectRatio(contentMode: .fill)
                            .frame(width: 72, height: 72)
                            .clipShape(Circle())
                            .overlay { Circle().strokeBorder(index == 0 ? Palette.ink : Palette.hairline,
                                                             lineWidth: index == 0 ? 2.5 : 1) }
                    }
                    .buttonStyle(.plain)
                    .help(index == 0 ? String(localized: "Current reference photo") : String(localized: "Use this photo"))
                }
            }
        }
        .padding(16)
        .frame(width: 360)
        .onAppear { store.loadFaces(of: person) }
    }
}
