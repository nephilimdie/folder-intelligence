import SwiftUI

/// How it would be: each folder with the files it receives. Untick what should stay where it is.
struct AfterColumn: View {
    @ObservedObject var store: OrganizeStore
    let proposal: OrganizeProposal

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(proposal.method == "ai" ? String(localized: "After (AI proposal)") : String(localized: "After"))
                .font(.system(size: 14, weight: .semibold)).foregroundStyle(Palette.ink)
            Text(proposal.moves == 0 ? String(localized: "Already tidy: nothing to move.")
                                     : String(localized: "Untick the files that should stay where they are."))
                .font(.system(size: 12)).foregroundStyle(Palette.muted)
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 6) {
                    ForEach(proposal.after) { destination in
                        DisclosureGroup {
                            ForEach(destination.files) { move in
                                Toggle(isOn: Binding(get: { !store.excluded.contains(move.src) },
                                                     set: { _ in store.toggle(move) })) {
                                    HStack(spacing: 6) {
                                        Text(move.name).font(.system(size: 12.5)).foregroundStyle(Palette.ink).lineLimit(1)
                                            .truncationMode(.middle)
                                        if !move.from.isEmpty {
                                            Text(String(localized: "from \(move.from)"))
                                                .font(.system(size: 11)).foregroundStyle(Palette.muted).lineLimit(1)
                                        }
                                    }
                                }
                                .toggleStyle(.checkbox)
                                .padding(.leading, 6)
                            }
                        } label: {
                            Toggle(isOn: Binding(get: { !Set(destination.files.map(\.src)).isSubset(of: store.excluded) },
                                                 set: { _ in store.toggle(destination) })) {
                                HStack(spacing: 8) {
                                    Image(systemName: "folder.fill").foregroundStyle(Palette.muted)
                                    Text(destination.folder).font(.system(size: 13, weight: .semibold))
                                        .foregroundStyle(Palette.ink)
                                    Text("\(destination.files.count)").font(.system(size: 11.5, design: .monospaced))
                                        .foregroundStyle(Palette.muted)
                                    if let purpose = proposal.purpose(of: destination.folder), !purpose.isEmpty {
                                        Text(purpose).font(.system(size: 11.5)).foregroundStyle(Palette.muted).lineLimit(1)
                                    }
                                }
                            }
                            .toggleStyle(.checkbox)
                        }
                    }
                }
                .padding(.trailing, 8)
            }
        }
        .padding(20)
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}
