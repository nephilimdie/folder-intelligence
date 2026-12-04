import SwiftUI

/// A folder of the "After" tree: tick to move everything that arrives here, "new" when it does not
/// exist yet, the AI's purpose; opened, its subfolders and the files with where they come from.
struct DestinationTreeRow: View {
    @ObservedObject var store: OrganizeStore
    let proposal: OrganizeProposal
    let node: DestinationNode
    let depth: Int

    var body: some View {
        TreeDisclosure(depth: depth, expanded: !node.folders.isEmpty && depth < 2) {
            Toggle(isOn: Binding(get: { !node.allSources.isSubset(of: store.excluded) },
                                 set: { _ in store.toggle(sources: node.allSources) })) {
                HStack(spacing: 8) {
                    Image(systemName: "folder.fill").foregroundStyle(Palette.muted)
                    Text(node.name).font(.system(size: 13, weight: .semibold)).foregroundStyle(Palette.ink).lineLimit(1)
                    Text("\(node.count)").font(.system(size: 11.5, design: .monospaced)).foregroundStyle(Palette.muted)
                    if node.new { NewFolderTag() }
                    if let purpose = proposal.purpose(of: node.path), !purpose.isEmpty {
                        Text(purpose).font(.system(size: 11.5)).foregroundStyle(Palette.muted).lineLimit(1)
                    }
                }
            }
            .toggleStyle(.checkbox)
        } content: {
            DestinationTreeContent(store: store, proposal: proposal, node: node, depth: depth + 1)
        }
    }
}

/// What arrives inside a folder of the "After" tree (also the top of the tree itself).
struct DestinationTreeContent: View {
    @ObservedObject var store: OrganizeStore
    let proposal: OrganizeProposal
    let node: DestinationNode
    let depth: Int

    var body: some View {
        ForEach(node.folders) { DestinationTreeRow(store: store, proposal: proposal, node: $0, depth: depth) }
        ForEach(node.files) { move in
            HStack(spacing: 6) {
                Toggle("", isOn: Binding(get: { !store.excluded.contains(move.src) }, set: { _ in store.toggle(move) }))
                    .toggleStyle(.checkbox)
                    .labelsHidden()
                    .accessibilityLabel(Text(move.name))
                FileNameButton(store: store, url: URL(fileURLWithPath: move.src), name: move.name)
                Text(move.from.isEmpty ? String(localized: "from the main folder") : String(localized: "from \(move.from)"))
                    .font(.system(size: 11)).foregroundStyle(Palette.muted).lineLimit(1).truncationMode(.head)
            }
            .padding(.leading, TreeIndent.file(depth - 1))
        }
        if node.more > 0 {
            Text(String(localized: "and \(node.more) more files"))
                .font(.system(size: 12)).foregroundStyle(Palette.muted)
                .padding(.leading, TreeIndent.file(depth - 1))
        }
    }
}
